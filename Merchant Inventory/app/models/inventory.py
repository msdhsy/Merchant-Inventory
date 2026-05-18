"""库存 ORM 模型 + 关联关系"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, CheckConstraint, Enum as SAEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core import Base
import enum
# 创建枚举数据类型

# ============================================================
# 枚举定义
# ============================================================

class InventoryStatus(str, enum.Enum):
    """库存状态枚举"""
    IN_STOCK = "在库"
    OUT_OF_STOCK = "缺货"
    RESERVED = "预留"
# 必须大写

# ============================================================
# 库存表
# ============================================================

class Inventory(Base):
    """库存表"""

    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    business_id = Column(Integer, ForeignKey("business.id"), nullable=False, index=True)
    product_name = Column(String(100), nullable=False)
    sku = Column(String(50), unique=True, nullable=True)
    quantity = Column(Integer, default=0, nullable=False)
    price = Column(Float, nullable=True)
    status = Column(SAEnum(InventoryStatus), default=InventoryStatus.IN_STOCK, nullable=False)
    # 初始化枚举类
    create_time = Column(DateTime, server_default=func.now())
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 约束：库存不能为负数
    __table_args__ = (
        # 表配置约束
        CheckConstraint("quantity >= 0", name="quantity_non_negative"),
        #检查约束类
    )

    # 关联关系：库存属于一个商家
    business = relationship("Business", back_populates="inventories")
