import os
import signal
import sys
import threading
import time
from contextlib import asynccontextmanager

import requests
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .database import get_db, init_db, Sale
from .models import SaleCreate, SaleUpdate, SaleResponse, SalesSummary

# Registry configuration
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8000")
SERVICE_NAME = os.getenv("SERVICE_NAME", "sales-service")
SERVICE_URL = os.getenv("SERVICE_URL", "http://127.0.0.1:8001")

# Store instance_id for heartbeat/deregister
_instance_id = None
_heartbeat_thread = None
_running = True


def register_with_registry():
    """Register this service with the registry"""
    global _instance_id
    try:
        response = requests.post(
            f"{REGISTRY_URL}/register",
            json={
                "name": SERVICE_NAME,
                "url": SERVICE_URL,
                "tags": ["sales", "revenue", "data"],
            },
            timeout=5,
        )
        if response.status_code == 200:
            data = response.json()
            _instance_id = data.get("instance_id")
            print(f"[REGISTER] Successfully registered {SERVICE_NAME} with instance_id: {_instance_id}")
            return True
        else:
            print(f"[REGISTER] Failed with status {response.status_code}: {response.text}")
            return False
    except Exception as e:
        print(f"[REGISTER] Failed to register: {e}")
        return False


def send_heartbeat():
    """Send heartbeat to registry"""
    global _instance_id
    if not _instance_id:
        return
    
    try:
        response = requests.post(
            f"{REGISTRY_URL}/heartbeat",
            json={
                "name": SERVICE_NAME,
                "instance_id": _instance_id,
            },
            timeout=3,
        )
        if response.status_code == 200:
            print(f"[HEARTBEAT] Heartbeat sent successfully")
        else:
            print(f"[HEARTBEAT] Failed with status {response.status_code}")
    except Exception as e:
        print(f"[HEARTBEAT] Failed: {e}")


def heartbeat_loop():
    """Background thread to send periodic heartbeats"""
    global _running
    while _running:
        send_heartbeat()
        time.sleep(10)  # Send heartbeat every 10 seconds


def deregister_from_registry():
    """Deregister this service from the registry"""
    global _instance_id
    if not _instance_id:
        return
    
    try:
        response = requests.post(
            f"{REGISTRY_URL}/deregister",
            json={
                "name": SERVICE_NAME,
                "instance_id": _instance_id,
            },
            timeout=3,
        )
        if response.status_code == 200:
            print(f"[DEREGISTER] Successfully deregistered {SERVICE_NAME}")
        else:
            print(f"[DEREGISTER] Failed with status {response.status_code}")
    except Exception as e:
        print(f"[DEREGISTER] Failed: {e}")


def signal_handler(sig, frame):
    """Handle shutdown signals"""
    global _running
    print("\n[SHUTDOWN] Received shutdown signal, deregistering...")
    _running = False
    deregister_from_registry()
    sys.exit(0)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage service lifecycle"""
    # Startup
    print(f"[STARTUP] Initializing {SERVICE_NAME}...")
    init_db()
    
    # Register with registry
    if register_with_registry():
        global _heartbeat_thread
        _heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        _heartbeat_thread.start()
    
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    yield
    
    # Shutdown
    print(f"[SHUTDOWN] Shutting down {SERVICE_NAME}...")
    global _running
    _running = False
    deregister_from_registry()


app = FastAPI(
    title="Sales Service",
    description="Microservice for managing sales transactions",
    lifespan=lifespan,
)


# ==================== Health & Info Endpoints ====================

@app.get("/health")
def health():
    """Health check endpoint"""
    return {
        "service": SERVICE_NAME,
        "status": "ok",
        "instance_id": _instance_id,
    }


# ==================== Service Discovery ====================

def discover_service(service_name: str):
    """Discover a service URL from the registry"""
    try:
        response = requests.get(
            f"{REGISTRY_URL}/services?name={service_name}",
            timeout=3,
        )
        if response.status_code == 200:
            data = response.json()
            services = data.get("services", [])
            if services:
                # Return the first available service URL
                service_url = services[0].get("url", "").rstrip("/")
                return service_url
        return None
    except Exception as e:
        print(f"[DISCOVERY] Failed to discover {service_name}: {e}")
        return None


def update_inventory_quantity(product_id: str, quantity_to_reduce: int):
    """Update inventory quantity by calling inventory service"""
    inventory_url = discover_service("inventory-service")
    if not inventory_url:
        raise HTTPException(
            status_code=503,
            detail="Inventory service is not available. Cannot process sale."
        )
    
    try:
        response = requests.post(
            f"{inventory_url}/items/product/{product_id}/adjust",
            params={"adjustment": -quantity_to_reduce},
            timeout=5,
        )
        
        if response.status_code == 200:
            print(f"[INVENTORY] Successfully reduced inventory for {product_id} by {quantity_to_reduce}")
            return True
        elif response.status_code == 404:
            raise HTTPException(
                status_code=400,
                detail=f"Product '{product_id}' not found in inventory"
            )
        elif response.status_code == 400:
            error_detail = response.json().get("detail", "Insufficient inventory")
            raise HTTPException(
                status_code=400,
                detail=error_detail
            )
        else:
            raise HTTPException(
                status_code=502,
                detail=f"Inventory service returned error: {response.status_code}"
            )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[INVENTORY] Failed to update inventory: {e}")
        raise HTTPException(
            status_code=502,
            detail=f"Failed to communicate with inventory service: {str(e)}"
        )


# ==================== Sales CRUD Endpoints ====================

@app.post("/sales", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
def create_sale(sale: SaleCreate, db: Session = Depends(get_db)):
    """
    Create a new sale and automatically update inventory.
    
    This will:
    1. Check if product exists in inventory
    2. Verify sufficient quantity is available
    3. Create the sale record
    4. Reduce inventory quantity
    """
    # First, update inventory (this will validate product exists and quantity is sufficient)
    update_inventory_quantity(sale.product_id, sale.quantity)
    
    # If inventory update succeeded, create the sale
    total_amount = sale.quantity * sale.unit_price
    
    db_sale = Sale(
        product_id=sale.product_id,
        product_name=sale.product_name,
        quantity=sale.quantity,
        unit_price=sale.unit_price,
        total_amount=total_amount,
        customer_id=sale.customer_id,
        notes=sale.notes,
    )
    
    db.add(db_sale)
    db.commit()
    db.refresh(db_sale)
    
    return db_sale


@app.get("/sales", response_model=list[SaleResponse])
def list_sales(
    skip: int = 0,
    limit: int = 100,
    customer_id: str = None,
    product_id: str = None,
    db: Session = Depends(get_db),
):
    """List all sales with optional filtering"""
    query = db.query(Sale)
    
    if customer_id:
        query = query.filter(Sale.customer_id == customer_id)
    if product_id:
        query = query.filter(Sale.product_id == product_id)
    
    sales = query.order_by(Sale.sale_date.desc()).offset(skip).limit(limit).all()
    return sales

# ==================== Analytics Endpoints ====================

@app.get("/sales/summary", response_model=SalesSummary)
def get_sales_summary(db: Session = Depends(get_db)):
    """Get sales summary statistics"""
    total_sales = db.query(Sale).count()
    
    if total_sales == 0:
        return SalesSummary(
            total_sales=0,
            total_revenue=0.0,
            average_sale_amount=0.0,
        )
    
    from sqlalchemy import func
    result = db.query(func.sum(Sale.total_amount)).scalar() or 0.0
    total_revenue = float(result)
    average_sale_amount = total_revenue / total_sales
    
    return SalesSummary(
        total_sales=total_sales,
        total_revenue=total_revenue,
        average_sale_amount=average_sale_amount,
    )
# ===========================================================================

@app.get("/sales/{sale_id}", response_model=SaleResponse)
def get_sale(sale_id: int, db: Session = Depends(get_db)):
    """Get a specific sale by ID"""
    sale = db.query(Sale).filter(Sale.id == sale_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")
    return sale


@app.put("/sales/{sale_id}", response_model=SaleResponse)
def update_sale(sale_id: int, sale_update: SaleUpdate, db: Session = Depends(get_db)):
    """
    Update a sale and adjust inventory if quantity changed.
    
    If quantity is updated, inventory will be adjusted accordingly.
    """
    sale = db.query(Sale).filter(Sale.id == sale_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")
    
    update_data = sale_update.model_dump(exclude_unset=True)
    
    # If quantity changed, adjust inventory
    if "quantity" in update_data:
        quantity_diff = update_data["quantity"] - sale.quantity
        if quantity_diff != 0:
            # If increasing quantity, reduce inventory
            # If decreasing quantity, restore inventory
            try:
                update_inventory_quantity(sale.product_id, -quantity_diff)
            except HTTPException as e:
                # If inventory adjustment fails, don't update the sale
                raise HTTPException(
                    status_code=e.status_code,
                    detail=f"Cannot update sale: {e.detail}"
                )
    
    # Recalculate total_amount if quantity or unit_price changed
    if "quantity" in update_data or "unit_price" in update_data:
        quantity = update_data.get("quantity", sale.quantity)
        unit_price = update_data.get("unit_price", sale.unit_price)
        update_data["total_amount"] = quantity * unit_price
    
    for key, value in update_data.items():
        setattr(sale, key, value)
    
    db.commit()
    db.refresh(sale)
    return sale


@app.delete("/sales/{sale_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sale(sale_id: int, db: Session = Depends(get_db)):
    """
    Delete a sale and restore inventory quantity.
    
    When a sale is deleted, the inventory quantity is restored.
    """
    sale = db.query(Sale).filter(Sale.id == sale_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")
    
    # Restore inventory quantity
    try:
        update_inventory_quantity(sale.product_id, -sale.quantity)  # Negative to add back
    except HTTPException as e:
        # If inventory service fails, we still delete the sale but log the error
        print(f"[WARNING] Failed to restore inventory for sale {sale_id}: {e.detail}")
    except Exception as e:
        print(f"[WARNING] Failed to restore inventory for sale {sale_id}: {e}")
    
    db.delete(sale)
    db.commit()
    return None
