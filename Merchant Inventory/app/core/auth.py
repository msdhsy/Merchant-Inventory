"""鉴权依赖 — 从请求 Header 提取并验证 JWT"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.core.security import decode_access_token
from app.crud.user import get_user_by_username

# HTTPBearer 自动从 Header 取 "Authorization: Bearer <token>"
security_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
):
    """
    FastAPI 依赖注入：验证 token → 查出用户 → 注入到接口参数。
    
    用法：在需要鉴权的接口加一个参数：
        current_user: User = Depends(get_current_user)
    """
    # 1. 解析 token
    token = credentials.credentials
    username = decode_access_token(token)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token 无效或已过期",
        )

    # 2. 查用户是否存在
    user = await get_user_by_username(db, username)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用",
        )

    return user
