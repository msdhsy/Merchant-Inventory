"""库存 ORM 模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from app.core import Base


class Inventory(Base):
    """库存表"""

    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    business_id = Column(Integer, nullable=False, index=True)
    product_name = Column(String(100), nullable=False)
    sku = Column(String(50), unique=True, nullable=True)
    quantity = Column(Integer, default=0, nullable=False)
    price = Column(Float, nullable=True)
    status = Column(String(20), default="在库")
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())
