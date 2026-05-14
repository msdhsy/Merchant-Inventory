"""ORM 模型"""
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

# 从 core.config 导入 Base
from app.core import Base


class Business(Base):
    """商家表"""

    __tablename__ = "business"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    address = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=False, index=True)
    email = Column(String(100), nullable=False, index=True)
    status = Column(String(20), default="正常")
    create_time = Column(DateTime, server_default=func.now(), index=True)
    update_time = Column(DateTime, server_default=func.now(), onupdate=func.now())

class Items(Base):
    """型号物品表"""
    __tablename__ = "items"
    Items_id = Column(Integer, primary_key=True, autoincrement=True)
    Items_name = Column(String(100), nullable=False)

