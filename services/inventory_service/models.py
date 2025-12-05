from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class InventoryItemCreate(BaseModel):
    product_id: str
    product_name: str
    description: Optional[str] = None
    quantity: int = 0
    unit_price: float
    category: Optional[str] = None
    supplier: Optional[str] = None
    reorder_level: int = 10


class InventoryItemUpdate(BaseModel):
    product_name: Optional[str] = None
    description: Optional[str] = None
    quantity: Optional[int] = None
    unit_price: Optional[float] = None
    category: Optional[str] = None
    supplier: Optional[str] = None
    reorder_level: Optional[int] = None
    is_active: Optional[bool] = None


class InventoryItemResponse(BaseModel):
    id: int
    product_id: str
    product_name: str
    description: Optional[str] = None
    quantity: int
    unit_price: float
    category: Optional[str] = None
    supplier: Optional[str] = None
    reorder_level: int
    is_active: bool
    last_updated: datetime

    class Config:
        from_attributes = True


class InventorySummary(BaseModel):
    total_items: int
    total_quantity: int
    total_value: float
    low_stock_items: int


