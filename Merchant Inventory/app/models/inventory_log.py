"""库存变动日志 ORM 模型"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core import Base
import enum


class LogAction(str, enum.Enum):
    """日志操作类型"""
    CREATE = "创建"
    UPDATE = "更新"
    DELETE = "删除"
    INBOUND = "入库"
    OUTBOUND = "出库"
    TRANSFER_OUT = "调出"
    TRANSFER_IN = "调入"


class InventoryLog(Base):
    """库存变动日志表

    记录每一次库存数量的变化：谁、什么操作、变了多少。
    核心价值：出问题时可以追溯，月底可以对账。
    """

    __tablename__ = "inventory_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=False, index=True)
    action = Column(String(20), nullable=False)  # LogAction 枚举值
    quantity_before = Column(Integer, nullable=True)  # 变动前数量
    quantity_after = Column(Integer, nullable=True)   # 变动后数量
    quantity_change = Column(Integer, nullable=True)  # 变动值（+入库，-出库）
    price = Column(Float, nullable=True)              # 操作时单价（可选）
    note = Column(Text, nullable=True)                # 备注/操作原因
    create_time = Column(DateTime, server_default=func.now(), index=True)

    # 关联关系
    inventory = relationship("Inventory", backref="logs")
