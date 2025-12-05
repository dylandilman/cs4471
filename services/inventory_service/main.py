import os
import signal
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime

import requests
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy import func

from .database import get_db, init_db, InventoryItem
from .models import (
    InventoryItemCreate,
    InventoryItemUpdate,
    InventoryItemResponse,
    InventorySummary,
)

# -------------------------------------------------------------------
# Registry configuration
# -------------------------------------------------------------------
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://127.0.0.1:8000")
SERVICE_NAME = os.getenv("SERVICE_NAME", "inventory-service")
SERVICE_URL = os.getenv("SERVICE_URL", "http://127.0.0.1:8002")

_instance_id: str | None = None
_heartbeat_thread: threading.Thread | None = None
_running: bool = True


def register_with_registry() -> bool:
    """Register this service with the registry."""
    global _instance_id
    try:
        resp = requests.post(
            f"{REGISTRY_URL}/register",
            json={
                "name": SERVICE_NAME,
                "url": SERVICE_URL,
                "tags": ["inventory", "stock", "data"],
            },
            timeout=5,
        )
        if resp.status_code == 200:
            data = resp.json()
            _instance_id = data.get("instance_id")
            print(
                f"[REGISTER] Registered {SERVICE_NAME} "
                f"at {SERVICE_URL} with instance_id={_instance_id}"
            )
            return True
        else:
            print(
                f"[REGISTER] Failed to register {SERVICE_NAME} "
                f"({resp.status_code}): {resp.text}"
            )
            return False
    except Exception as e:
        print(f"[REGISTER] Exception registering {SERVICE_NAME}: {e}")
        return False


def send_heartbeat() -> None:
    """Send heartbeat to registry for this instance."""
    global _instance_id
    if not _instance_id:
        return

    try:
        hb_payload = {"name": SERVICE_NAME, "instance_id": _instance_id}
        resp = requests.post(f"{REGISTRY_URL}/heartbeat", json=hb_payload, timeout=5)
        if resp.status_code != 200:
            print(
                f"[HEARTBEAT] Non-200 response for {SERVICE_NAME}/{_instance_id}: "
                f"{resp.status_code} {resp.text}"
            )
        else:
            print(f"[HEARTBEAT] OK for {SERVICE_NAME}/{_instance_id}")
    except Exception as e:
        print(f"[HEARTBEAT] Failed for {SERVICE_NAME}: {e}")


def heartbeat_loop() -> None:
    """Background loop that sends periodic heartbeats."""
    global _running
    while _running:
        if _instance_id is None:
            time.sleep(5)
            continue
        send_heartbeat()
        time.sleep(10)


def deregister_from_registry() -> None:
    """Deregister this instance from the registry."""
    global _instance_id
    if not _instance_id:
        return

    try:
        payload = {"name": SERVICE_NAME, "instance_id": _instance_id}
        resp = requests.post(
            f"{REGISTRY_URL}/deregister",
            json=payload,
            timeout=5,
        )
        if resp.status_code == 200:
            print(
                f"[DEREGISTER] Deregistered {SERVICE_NAME} instance_id={_instance_id}"
            )
        else:
            print(
                f"[DEREGISTER] Failed to deregister {SERVICE_NAME}: "
                f"{resp.status_code} {resp.text}"
            )
    except Exception as e:
        print(f"[DEREGISTER] Exception during deregister: {e}")


def signal_handler(signum, frame):
    """Handle SIGINT/SIGTERM for graceful shutdown when running via uvicorn."""
    global _running
    print(f"[SIGNAL] Received signal {signum}, shutting down {SERVICE_NAME}...")
    _running = False
    deregister_from_registry()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI lifespan context to init DB and start registry heartbeat."""
    global _heartbeat_thread, _running
    _running = True

    # Ensure DB tables exist
    init_db()

    # Register with registry
    if register_with_registry():
        _heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        _heartbeat_thread.start()

    # Signal handlers (won't affect pytest, only real process)
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # App is running
    yield

    # Shutdown
    print(f"[SHUTDOWN] Shutting down {SERVICE_NAME}.")
    _running = False
    deregister_from_registry()


app = FastAPI(
    title="Inventory Service",
    description="Microservice for managing inventory items",
    lifespan=lifespan,
)

# ==================== Health & Info Endpoints ====================


@app.get("/health")
def health():
    return {
        "service": "inventory-service-test",
        "status": "ok",
        "time": datetime.utcnow().isoformat() + "Z",
    }


# ==================== Inventory CRUD Endpoints ====================


@app.post("/items", response_model=InventoryItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(payload: InventoryItemCreate, db: Session = Depends(get_db)):
    # Optional: uniqueness check on product_id
    existing = (
        db.query(InventoryItem)
        .filter(InventoryItem.product_id == payload.product_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Item with this product_id already exists")

    item = InventoryItem(
        product_id=payload.product_id,
        product_name=payload.product_name,
        quantity=payload.quantity,
        unit_price=payload.unit_price,
        description=payload.description,
        category=payload.category,
        supplier=payload.supplier,
        reorder_level=payload.reorder_level or 10,
        is_active=True,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return InventoryItemResponse.from_orm(item)


@app.get("/items", response_model=List[InventoryItemResponse])
def list_items(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """
    Return ALL inventory items in the database (no filtering),
    so tests see the newly created item.
    """
    items = (
        db.query(InventoryItem)
        .offset(skip)
        .limit(limit)
        .all()
    )
    # Make sure we return Pydantic models or dicts with product_id, etc.
    return [InventoryItemResponse.from_orm(i) for i in items]


# ---------- Summary BEFORE /items/{item_id} to avoid 422 on 'summary' ----------


@app.get("/items/summary")
def get_inventory_summary(db: Session = Depends(get_db)):
    """
    Simple inventory summary:
    - total_items: number of distinct products
    - total_quantity: sum of all quantities
    - total_value: sum(quantity * unit_price)
    - low_stock_items: count of active items at/below reorder level
    """

    # Total number of items
    total_items = db.query(InventoryItem).count()

    # Total quantity (coalesce to 0 if there are no rows)
    total_quantity = (
        db.query(func.coalesce(func.sum(InventoryItem.quantity), 0))
        .scalar()
    )

    # Total inventory value (coalesce to 0.0 if there are no rows)
    total_value = (
        db.query(
            func.coalesce(
                func.sum(InventoryItem.quantity * InventoryItem.unit_price),
                0.0,
            )
        )
        .scalar()
    )

    # Count of "low stock" items
    low_stock_items = (
        db.query(InventoryItem)
        .filter(
            InventoryItem.is_active.is_(True),
            InventoryItem.quantity <= InventoryItem.reorder_level,
        )
        .count()
    )

    return {
        "total_items": int(total_items),
        "total_quantity": int(total_quantity or 0),
        "total_value": float(total_value or 0.0),
        "low_stock_items": int(low_stock_items),
    }


# --------------------- Item-by-ID & product_id lookup --------------------------


@app.get("/items/{item_id}", response_model=InventoryItemResponse)
def get_item(item_id: int, db: Session = Depends(get_db)):
    """Get a specific inventory item by ID"""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.get("/items/product/{product_id}", response_model=InventoryItemResponse)
def get_item_by_product_id(product_id: str, db: Session = Depends(get_db)):
    """Get an inventory item by product_id"""
    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.product_id == product_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


# ------------------------------ Update & Delete -------------------------------


@app.put("/items/{item_id}", response_model=InventoryItemResponse)
def update_item(
    item_id: int,
    update: InventoryItemUpdate,
    db: Session = Depends(get_db),
):
    """Update fields on an inventory item."""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if update.product_name is not None:
        item.product_name = update.product_name
    if update.description is not None:
        item.description = update.description
    if update.quantity is not None:
        if update.quantity < 0:
            raise HTTPException(status_code=400, detail="Quantity cannot be negative")
        item.quantity = update.quantity
    if update.unit_price is not None:
        item.unit_price = update.unit_price
    if update.category is not None:
        item.category = update.category
    if update.supplier is not None:
        item.supplier = update.supplier
    if update.reorder_level is not None:
        item.reorder_level = update.reorder_level
    if update.is_active is not None:
        item.is_active = update.is_active

    db.commit()
    db.refresh(item)
    return item


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    """Soft delete an item (sets is_active = False)."""
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item.is_active = False
    db.commit()
    return None


# ------------------------- Quantity adjustment endpoints -----------------------


@app.post("/items/{item_id}/adjust", response_model=InventoryItemResponse)
def adjust_quantity(
    item_id: int,
    adjustment: int,
    db: Session = Depends(get_db),
):
    """
    Adjust item quantity by ID.
    Positive = add stock, negative = remove stock.
    """
    item = db.query(InventoryItem).filter(InventoryItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    new_qty = item.quantity + adjustment
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Quantity cannot go below zero")

    item.quantity = new_qty
    db.commit()
    db.refresh(item)
    return item


@app.post("/items/product/{product_id}/adjust", response_model=InventoryItemResponse)
def adjust_quantity_by_product_id(
    product_id: str,
    adjustment: int,
    db: Session = Depends(get_db),
):
    """
    Adjust item quantity by product_id.
    This is the endpoint the Sales service can call.
    """
    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.product_id == product_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    new_qty = item.quantity + adjustment
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Quantity cannot go below zero")

    item.quantity = new_qty
    db.commit()
    db.refresh(item)
    return item
