"""库存相关 Pydantic 模型"""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import enum


# ============================================================
# 枚举定义（与 models 保持一致）
# ============================================================

class InventoryStatus(str, enum.Enum):
    """库存状态枚举"""
    IN_STOCK = "在库"
    OUT_OF_STOCK = "缺货"
    RESERVED = "预留"


# ============================================================
# Schemas
# ============================================================

class InventoryOut(BaseModel):
    """库存响应模型"""
    id: int
    business_id: int
    product_name: str
    sku: Optional[str] = None
    quantity: int = Field(ge=0, description="库存数量，不能为负")
    price: Optional[float] = None
    status: InventoryStatus
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class InventoryCreate(BaseModel):
    """创建库存请求"""
    business_id: int
    product_name: str
    sku: Optional[str] = None
    quantity: int = Field(default=0, ge=0)
    price: Optional[float] = None
    status: InventoryStatus = InventoryStatus.IN_STOCK


class InventoryUpdate(BaseModel):
    """更新库存请求（部分更新）"""
    product_name: Optional[str] = None
    sku: Optional[str] = None
    quantity: Optional[int] = Field(default=None, ge=0)
    price: Optional[float] = None
    status: Optional[InventoryStatus] = None


class InventoryTransfer(BaseModel):
    """库存调拨请求：从 source_id 扣 quantity，加到 target_id"""
    source_id: int = Field(ge=1, description="源库存ID")
    target_id: int = Field(ge=1, description="目标库存ID")
    quantity: int = Field(ge=1, description="调拨数量，必须大于0")


# ============================================================
# 复杂查询 schemas
# ============================================================

class InventoryQueryParams(BaseModel):
    """多条件筛选参数"""
    business_id: Optional[int] = Field(default=None, description="按商家ID筛选")
    status: Optional[InventoryStatus] = Field(default=None, description="按状态筛选")
    min_price: Optional[float] = Field(default=None, ge=0, description="最低价格")
    max_price: Optional[float] = Field(default=None, ge=0, description="最高价格")
    min_quantity: Optional[int] = Field(default=None, ge=0, description="最低库存")
    max_quantity: Optional[int] = Field(default=None, ge=0, description="最高库存")
    keyword: Optional[str] = Field(default=None, max_length=100, description="按商品名/SKU模糊搜索")
    sort_by: str = Field(default="id", description="排序字段：id/quantity/price/create_time")
    sort_order: str = Field(default="desc", description="排序方向：asc/desc")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=10, ge=1, le=100, description="每页数量")


class InventoryWithBusiness(BaseModel):
    """库存 + 商家信息的联合响应"""
    id: int
    product_name: str
    sku: Optional[str] = None
    quantity: int
    price: Optional[float] = None
    status: InventoryStatus
    business_name: str
    business_phone: str
    create_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class InventoryStats(BaseModel):
    """单个商家的库存统计"""
    business_id: int
    business_name: str
    total_products: int = Field(description="商品种类数")
    total_quantity: int = Field(description="总库存数量")
    total_value: float = Field(description="总库存价值（quantity * price）")
    out_of_stock_count: int = Field(description="缺货商品数")


class PaginatedResponse[T](BaseModel):
    """分页响应"""
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int

    model_config = {"arbitrary_types_allowed": True}
