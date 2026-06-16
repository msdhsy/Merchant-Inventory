from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
import enum


class LogAction(str, enum.Enum):
    CREATE = "创建"
    UPDATE = "更新"
    DELETE = "删除"
    INBOUND = "入库"
    OUTBOUND = "出库"
    TRANSFER_OUT = "调出"
    TRANSFER_IN = "调入"


class InventoryLogOut(BaseModel):
    id: int
    inventory_id: int
    action: str
    quantity_before: Optional[int] = None
    quantity_after: Optional[int] = None
    quantity_change: Optional[int] = None
    price: Optional[float] = None
    note: Optional[str] = None
    create_time: Optional[datetime] = None

    model_config = {"from_attributes": True}


class StockIn(BaseModel):
    inventory_id: int = Field(ge=1, description="库存ID")
    quantity: int = Field(ge=1, description="入库数量")
    note: Optional[str] = Field(default=None, max_length=200, description="入库原因")


class StockOut(BaseModel):
    inventory_id: int = Field(ge=1, description="库存ID")
    quantity: int = Field(ge=1, description="出库数量")
    note: Optional[str] = Field(default=None, max_length=200, description="出库原因")
