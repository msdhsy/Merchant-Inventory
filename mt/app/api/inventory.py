"""库存路由"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.schemas import Response, InventoryOut, InventoryCreate, InventoryUpdate
from app.crud import (
    get_inventory,
    get_all_inventory,
    get_inventory_by_business,
    create_inventory,
    update_inventory,
    delete_inventory,
)

router = APIRouter(prefix="/api/v1/inventory", tags=["库存管理"])


@router.get("", response_model=Response[list[InventoryOut]], summary="获取全部库存")
async def list_inventory(db: AsyncSession = Depends(get_db)):
    items = await get_all_inventory(db)
    return Response.ok(data=items)


@router.get("/{inventory_id}", response_model=Response[InventoryOut], summary="获取单个库存记录")
async def get_single_inventory(inventory_id: int, db: AsyncSession = Depends(get_db)):
    item = await get_inventory(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id {inventory_id} 不存在")
    return Response.ok(data=item)


@router.get("/business/{business_id}", response_model=Response[list[InventoryOut]], summary="获取某商家的所有库存")
async def list_business_inventory(business_id: int, db: AsyncSession = Depends(get_db)):
    items = await get_inventory_by_business(db, business_id)
    return Response.ok(data=items)


@router.post("", response_model=Response[InventoryOut], status_code=201, summary="添加库存记录")
async def create_new_inventory(inventory_in: InventoryCreate, db: AsyncSession = Depends(get_db)):
    new_item = await create_inventory(db, inventory_in)
    return Response.created(new_item)


@router.put("/{inventory_id}", response_model=Response[InventoryOut], summary="更新库存记录")
async def update_existing_inventory(inventory_id: int, inventory_in: InventoryUpdate, db: AsyncSession = Depends(get_db)):
    item = await get_inventory(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id {inventory_id} 不存在")
    updated = await update_inventory(db, item, inventory_in)
    return Response.ok(updated)


@router.delete("/{inventory_id}", response_model=Response[None], summary="删除库存记录")
async def delete_existing_inventory(inventory_id: int, db: AsyncSession = Depends(get_db)):
    item = await get_inventory(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id {inventory_id} 不存在")
    await delete_inventory(db, item)
    return Response(code=200, message="删除成功", data=None)
