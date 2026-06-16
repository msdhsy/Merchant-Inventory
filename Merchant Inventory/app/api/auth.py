import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.core.security import verify_password, create_access_token
from app.core.auth import get_current_user
from app.crud.user import get_user_by_username, create_user
from app.schemas.auth import LoginIn, TokenOut, UserOut
from app.models.user import User

logger = logging.getLogger("app")
router = APIRouter(prefix="/api/v1/auth", tags=["认证"])


@router.post("/login", response_model=TokenOut, summary="登录")
async def login(form: LoginIn, db: AsyncSession = Depends(get_db)):

    user = await get_user_by_username(db, form.username)
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    token = create_access_token(subject=user.username)
    logger.info(f"用户登录: {user.username}")
    return TokenOut(access_token=token, username=user.username)


@router.post("/register", response_model=UserOut, status_code=201, summary="注册")
async def register(form: LoginIn, db: AsyncSession = Depends(get_db)):

    existing = await get_user_by_username(db, form.username)
    if existing:
        raise HTTPException(status_code=409, detail="用户名已存在")

    user = await create_user(db, form.username, form.password)
    logger.info(f"用户注册: {user.username}")
    return user


@router.get("/me", response_model=UserOut, summary="当前用户信息")
async def me(current_user: User = Depends(get_current_user)):
    return current_user
