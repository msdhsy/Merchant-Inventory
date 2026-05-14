"""库存相关 Pydantic 模型"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class InventoryOut(BaseModel):
    """库存响应模型"""
    id: int
    business_id: int
    product_name: str
    sku: Optional[str] = None
    quantity: int
    price: Optional[float] = None
    status: str
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class InventoryCreate(BaseModel):
    """创建库存请求"""
    business_id: int
    product_name: str
    sku: Optional[str] = None
    quantity: int = 0
    price: Optional[float] = None


class InventoryUpdate(BaseModel):
    """更新库存请求（部分更新）"""
    product_name: Optional[str] = None
    sku: Optional[str] = None
    quantity: Optional[int] = None
    price: Optional[float] = None
    status: Optional[str] = None
