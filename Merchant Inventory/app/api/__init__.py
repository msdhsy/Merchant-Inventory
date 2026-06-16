"""API 路由注册"""
from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.business import router as business_router
from app.api.inventory import router as inventory_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(business_router)
router.include_router(inventory_router)
