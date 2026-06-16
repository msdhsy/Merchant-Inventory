"""商家路由"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.schemas import Response, BusinessOut, BusinessCreate, BusinessUpdate
from app.crud import (
    get_business,
    get_all_business,
    create_business,
    update_business,
    delete_business,
)

logger = logging.getLogger("app")

router = APIRouter(prefix="/api/v1/business", tags=["商家管理"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=Response[list[BusinessOut]], summary="获取全部商家")
async def list_businesses(db: AsyncSession = Depends(get_db)):
    businesses = await get_all_business(db)
    logger.info(f"查询商家列表，共 {len(businesses)} 条")
    return Response.ok(data=businesses)


@router.get("/{business_id}", response_model=Response[BusinessOut], summary="获取单个商家")
async def get_single_business(business_id: int, db: AsyncSession = Depends(get_db)):
    business = await get_business(db, business_id)
    if not business:
        logger.warning(f"查询商家失败: id={business_id} 不存在")
        raise HTTPException(status_code=404, detail=f"商家id {business_id} 不存在")
    return Response.ok(data=business)


@router.post("", response_model=Response[BusinessOut], status_code=201, summary="添加商家")
async def create_new_business(business_in: BusinessCreate, db: AsyncSession = Depends(get_db)):
    new_business = await create_business(db, business_in)
    logger.info(f"创建商家成功: {business_in.name} (id={new_business.id})")
    return Response.created(new_business)


@router.put("/{business_id}", response_model=Response[BusinessOut], summary="更新商家")
async def update_existing_business(business_id: int, business_in: BusinessUpdate, db: AsyncSession = Depends(get_db)):
    business = await get_business(db, business_id)
    if not business:
        logger.warning(f"更新商家失败: id={business_id} 不存在")
        raise HTTPException(status_code=404, detail=f"商家id {business_id} 不存在")
    updated = await update_business(db, business, business_in)
    logger.info(f"更新商家成功: id={business_id}")
    return Response.ok(updated)


@router.delete("/{business_id}", response_model=Response[None], summary="删除商家")
async def delete_existing_business(business_id: int, db: AsyncSession = Depends(get_db)):
    business = await get_business(db, business_id)
    if not business:
        logger.warning(f"删除商家失败: id={business_id} 不存在")
        raise HTTPException(status_code=404, detail=f"商家id {business_id} 不存在")
    await delete_business(db, business)
    logger.info(f"删除商家成功: id={business_id}")
    return Response(code=200, message="删除成功", data=None)
