"""库存 ORM 模型 + 关联关系"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, CheckConstraint, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core import Base
import enum


class InventoryStatus(str, enum.Enum):

    IN_STOCK = "在库"
    OUT_OF_STOCK = "缺货"
    RESERVED = "预留"

class Inventory(Base):


    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    business_id = Column(Integer, ForeignKey("business.id"), nullable=False, index=True)
    product_name = Column(String(100), nullable=False)
    sku = Column(String(50), unique=True, nullable=True)
    quantity = Column(Integer, default=0, nullable=False)
    price = Column(Float, nullable=True)
    status = Column(SAEnum(InventoryStatus, native_enum=False), default=InventoryStatus.IN_STOCK, nullable=False)
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        CheckConstraint("quantity >= 0", name="quantity_non_negative"),
    )

    business = relationship("Business", back_populates="inventories")
