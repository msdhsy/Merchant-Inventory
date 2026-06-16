from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from app.crud import (
    get_inventory,
    create_inventory,
    update_inventory,
    delete_inventory,
    query_inventory_with_filters,
    get_inventory_with_business,
    get_inventory_stats_by_business,
    get_low_stock_alerts,
)
from app.crud.inventory_log import create_log
from app.models.inventory_log import LogAction
from app.schemas import InventoryCreate, InventoryUpdate, InventoryQueryParams
from app.schemas.inventory_log import StockIn, StockOut


async def create_inventory_service(db: AsyncSession, inventory_in: InventoryCreate) -> dict:
    new_item = await create_inventory(db, inventory_in)

    await create_log(
        db,
        inventory_id=new_item.id,
        action=LogAction.CREATE,
        quantity_before=0,
        quantity_after=new_item.quantity,
        quantity_change=new_item.quantity,
        price=new_item.price,
        note=f"创建库存: {new_item.product_name}",
    )

    return new_item


async def update_inventory_service(
    db: AsyncSession,
    inventory_id: int,
    inventory_in: InventoryUpdate,
) -> dict:
    item = await get_inventory(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id={inventory_id} 不存在")

    old_quantity = item.quantity
    updated = await update_inventory(db, item, inventory_in)

    if inventory_in.quantity is not None and inventory_in.quantity != old_quantity:
        change = inventory_in.quantity - old_quantity
        await create_log(
            db,
            inventory_id=inventory_id,
            action=LogAction.UPDATE,
            quantity_before=old_quantity,
            quantity_after=inventory_in.quantity,
            quantity_change=change,
            price=updated.price,
            note=f"手动更新数量: {old_quantity} → {inventory_in.quantity}",
        )

    updated.status = _auto_status(updated.quantity, updated.status)

    return updated


async def delete_inventory_service(db: AsyncSession, inventory_id: int) -> None:
    item = await get_inventory(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id={inventory_id} 不存在")

    await create_log(
        db,
        inventory_id=inventory_id,
        action=LogAction.DELETE,
        quantity_before=item.quantity,
        quantity_after=0,
        quantity_change=-item.quantity,
        note=f"删除库存: {item.product_name}",
    )

    await delete_inventory(db, item)



async def stock_in_service(db: AsyncSession, stock_in: StockIn) -> dict:

    item = await get_inventory(db, stock_in.inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id={stock_in.inventory_id} 不存在")

    old_quantity = item.quantity
    item.quantity += stock_in.quantity

    if item.quantity > 0 and item.status.value == "缺货":
        item.status = item.status.__class__.IN_STOCK

    await db.flush()
    await db.refresh(item)

    await create_log(
        db,
        inventory_id=stock_in.inventory_id,
        action=LogAction.INBOUND,
        quantity_before=old_quantity,
        quantity_after=item.quantity,
        quantity_change=stock_in.quantity,
        price=item.price,
        note=stock_in.note or f"入库 {stock_in.quantity} 件",
    )

    return item


async def stock_out_service(db: AsyncSession, stock_out: StockOut) -> dict:

    item = await get_inventory(db, stock_out.inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id={stock_out.inventory_id} 不存在")

    if item.quantity < stock_out.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"库存不足: 当前 {item.quantity}，需要 {stock_out.quantity}",
        )

    old_quantity = item.quantity
    item.quantity -= stock_out.quantity

    if item.quantity == 0:
        item.status = item.status.__class__.OUT_OF_STOCK

    await db.flush()
    await db.refresh(item)

    await create_log(
        db,
        inventory_id=stock_out.inventory_id,
        action=LogAction.OUTBOUND,
        quantity_before=old_quantity,
        quantity_after=item.quantity,
        quantity_change=-stock_out.quantity,
        price=item.price,
        note=stock_out.note or f"出库 {stock_out.quantity} 件",
    )

    return item



async def transfer_inventory_service(
    db: AsyncSession,
    source_id: int,
    target_id: int,
    quantity: int,
) -> dict:
    if source_id == target_id:
        raise HTTPException(status_code=400, detail="源和目标不能相同")

    source = await get_inventory(db, source_id)
    if not source:
        raise HTTPException(status_code=404, detail=f"源库存 id={source_id} 不存在")

    target = await get_inventory(db, target_id)
    if not target:
        raise HTTPException(status_code=404, detail=f"目标库存 id={target_id} 不存在")

    if source.quantity < quantity:
        raise HTTPException(
            status_code=400,
            detail=f"源库存不足: 当前 {source.quantity}，需要 {quantity}",
        )

    source.quantity -= quantity
    target.quantity += quantity


    if source.quantity == 0:
        source.status = source.status.__class__.OUT_OF_STOCK
    if target.quantity > 0 and target.status.value == "缺货":
        target.status = target.status.__class__.IN_STOCK

    await db.flush()

    await create_log(
        db,
        inventory_id=source_id,
        action=LogAction.TRANSFER_OUT,
        quantity_before=source.quantity + quantity,
        quantity_after=source.quantity,
        quantity_change=-quantity,
        note=f"调拨到 id={target_id}",
    )
    await create_log(
        db,
        inventory_id=target_id,
        action=LogAction.TRANSFER_IN,
        quantity_before=target.quantity - quantity,
        quantity_after=target.quantity,
        quantity_change=quantity,
        note=f"从 id={source_id} 调入",
    )

    return {"source": source, "target": target}




async def query_inventory_service(db: AsyncSession, params: InventoryQueryParams) -> tuple:
    return await query_inventory_with_filters(db, params)


async def get_inventory_with_business_service(db: AsyncSession, skip: int, limit: int) -> list:
    return await get_inventory_with_business(db, skip=skip, limit=limit)


async def get_inventory_stats_service(db: AsyncSession) -> list:
    return await get_inventory_stats_by_business(db)


async def get_low_stock_alerts_service(db: AsyncSession, threshold: int = 10) -> list:
    return await get_low_stock_alerts(db, threshold=threshold)


# ============================================================
# 工具函数
# ============================================================

def _auto_status(quantity: int, current_status) -> str:

    from app.models.inventory import InventoryStatus

    if quantity == 0:
        return InventoryStatus.OUT_OF_STOCK
    elif current_status == InventoryStatus.OUT_OF_STOCK:
        return InventoryStatus.IN_STOCK
    return current_status
