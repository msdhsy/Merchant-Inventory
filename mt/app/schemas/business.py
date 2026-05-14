"""商家相关 Pydantic 模型"""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class Response[T](BaseModel):
    """统一响应格式"""
    code: int = 200
    message: str = "success"
    data: T | None = None

    @classmethod
    def ok(cls, data: T | None = None) -> "Response[T]":
        return cls(code=200, message="success", data=data)

    @classmethod
    def created(cls, data: T) -> "Response[T]":
        return cls(code=201, message="created", data=data)


class BusinessOut(BaseModel):
    """商家响应模型"""
    id: int
    name: str
    address: str
    phone: str
    email: str
    status: str
    create_time: datetime | None = None
    update_time: datetime | None = None

    model_config = {"from_attributes": True}


class BusinessCreate(BaseModel):
    """创建商家请求模型"""
    name: str
    address: str
    phone: str
    email: str


class BusinessUpdate(BaseModel):
    """更新商家请求模型（部分更新）"""
    name: str | None = None
    address: str | None = None
    phone: str | None = None
    email: str | None = None
    status: str | None = None
