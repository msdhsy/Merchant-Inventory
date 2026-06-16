"""库存变动日志 ORM 模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core import Base
import enum


class LogAction(str, enum.Enum):
    CREATE = "创建"
    UPDATE = "更新"
    DELETE = "删除"
    INBOUND = "入库"
    OUTBOUND = "出库"
    TRANSFER_OUT = "调出"
    TRANSFER_IN = "调入"


class InventoryLog(Base):


    __tablename__ = "inventory_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=False, index=True)
    action = Column(String(20), nullable=False)
    quantity_before = Column(Integer, nullable=True)
    quantity_after = Column(Integer, nullable=True)
    quantity_change = Column(Integer, nullable=True)
    price = Column(Float, nullable=True)
    note = Column(Text, nullable=True)
    create_time = Column(DateTime, server_default=func.now(), index=True)

    inventory = relationship("Inventory", backref="logs")
