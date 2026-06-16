"""认证相关 Schema"""
from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    """登录请求"""
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    password: str = Field(..., min_length=3, max_length=100, description="密码")


class TokenOut(BaseModel):
    """登录成功返回"""
    access_token: str
    token_type: str = "bearer"    # 标准 OAuth2 写法
    username: str


class UserOut(BaseModel):
    """用户信息（不含密码）"""
    id: int
    username: str
    is_active: bool

    model_config = {"from_attributes": True}
