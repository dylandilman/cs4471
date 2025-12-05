from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Text,
    Boolean,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone
import os

# Database URL - uses test_inventory.db in tests (overridden by env in tests),
# and inventory.db by default when running the service normally.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./inventory.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class InventoryItem(Base):
    """Inventory item model"""
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(String, unique=True, nullable=False, index=True)
    product_name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    quantity = Column(Integer, nullable=False, default=0)
    unit_price = Column(Float, nullable=False)
    category = Column(String, nullable=True, index=True)
    supplier = Column(String, nullable=True)
    reorder_level = Column(Integer, nullable=False, default=10)
    is_active = Column(Boolean, default=True, nullable=False)
    last_updated = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "description": self.description,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "category": self.category,
            "supplier": self.supplier,
            "reorder_level": self.reorder_level,
            "is_active": self.is_active,
            "last_updated": self.last_updated.isoformat() if self.last_updated else None,
        }


def init_db() -> None:
    """
    Ensure all tables are created for the current engine.

    This is safe to call many times and is critical for tests that
    change DATABASE_URL and/or call drop_all().
    """
    Base.metadata.create_all(bind=engine)


def get_db():
    """
    Dependency used by FastAPI routes.

    We *always* call init_db() here so that even if tests have just
    dropped the schema, the `inventory_items` table will be recreated
    before any queries run.
    """
    init_db()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Also run once on import (useful when running the service normally)
init_db()
