from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SaleCreate(BaseModel):
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    customer_id: Optional[str] = None
    notes: Optional[str] = None


class SaleUpdate(BaseModel):
    product_id: Optional[str] = None
    product_name: Optional[str] = None
    quantity: Optional[int] = None
    unit_price: Optional[float] = None
    customer_id: Optional[str] = None
    notes: Optional[str] = None


class SaleResponse(BaseModel):
    id: int
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    total_amount: float
    customer_id: Optional[str] = None
    sale_date: datetime
    notes: Optional[str] = None

    class Config:
        from_attributes = True


class SalesSummary(BaseModel):
    total_sales: int
    total_revenue: float
    average_sale_amount: float


