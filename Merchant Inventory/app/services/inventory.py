"""库存业务逻辑层（Service Layer）"""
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


# ============================================================
# 库存基础业务
# ============================================================

async def create_inventory_service(db: AsyncSession, inventory_in: InventoryCreate) -> dict:
    """创建库存 — 自动记录日志"""
    new_item = await create_inventory(db, inventory_in)

    # 记录创建日志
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
    """更新库存 — 自动记录变动日志"""
    item = await get_inventory(db, inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id={inventory_id} 不存在")

    old_quantity = item.quantity
    updated = await update_inventory(db, item, inventory_in)

    # 如果数量变化了，记录日志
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

    # 自动更新状态
    updated.status = _auto_status(updated.quantity, updated.status)

    return updated


async def delete_inventory_service(db: AsyncSession, inventory_id: int) -> None:
    """删除库存 — 自动记录日志"""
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


# ============================================================
# 入库/出库（核心业务）
# ============================================================

async def stock_in_service(db: AsyncSession, stock_in: StockIn) -> dict:
    """
    入库操作：增加库存
    
    业务流程：
    1. 验证库存存在
    2. 增加数量
    3. 如果从 0 变有货，自动改为"在库"
    4. 记录入库日志
    """
    item = await get_inventory(db, stock_in.inventory_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"库存记录 id={stock_in.inventory_id} 不存在")

    old_quantity = item.quantity
    item.quantity += stock_in.quantity

    # 自动更新状态：有货了就不再是"缺货"
    if item.quantity > 0 and item.status.value == "缺货":
        item.status = item.status.__class__.IN_STOCK

    await db.flush()
    await db.refresh(item)

    # 记录入库日志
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
    """
    出库操作：减少库存
    
    业务流程：
    1. 验证库存存在
    2. 验证库存充足
    3. 减少数量
    4. 如果变为 0，自动标记"缺货"
    5. 记录出库日志
    """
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

    # 自动更新状态：没货了就变"缺货"
    if item.quantity == 0:
        item.status = item.status.__class__.OUT_OF_STOCK

    await db.flush()
    await db.refresh(item)

    # 记录出库日志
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


# ============================================================
# 库存调拨（增强版：自动记录日志）
# ============================================================

async def transfer_inventory_service(
    db: AsyncSession,
    source_id: int,
    target_id: int,
    quantity: int,
) -> dict:
    """库存调拨 — 业务规则 + 日志记录"""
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

    # 执行调拨
    source.quantity -= quantity
    target.quantity += quantity

    # 自动更新状态
    if source.quantity == 0:
        source.status = source.status.__class__.OUT_OF_STOCK
    if target.quantity > 0 and target.status.value == "缺货":
        target.status = target.status.__class__.IN_STOCK

    await db.flush()

    # 记录调拨日志（调出 + 调入各一条）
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


# ============================================================
# 复杂查询
# ============================================================

async def query_inventory_service(db: AsyncSession, params: InventoryQueryParams) -> tuple:
    """多条件筛选 + 分页"""
    return await query_inventory_with_filters(db, params)


async def get_inventory_with_business_service(db: AsyncSession, skip: int, limit: int) -> list:
    """库存 + 商家信息"""
    return await get_inventory_with_business(db, skip=skip, limit=limit)


async def get_inventory_stats_service(db: AsyncSession) -> list:
    """各商家库存统计"""
    return await get_inventory_stats_by_business(db)


async def get_low_stock_alerts_service(db: AsyncSession, threshold: int = 10) -> list:
    """低库存预警"""
    return await get_low_stock_alerts(db, threshold=threshold)


# ============================================================
# 工具函数
# ============================================================

def _auto_status(quantity: int, current_status) -> str:
    """
    根据数量自动判断库存状态
    
    规则：
    - quantity == 0 → 缺货
    - quantity > 0 且当前是缺货 → 改为在库
    - 其他 → 保持当前状态
    """
    from app.models.inventory import InventoryStatus

    if quantity == 0:
        return InventoryStatus.OUT_OF_STOCK
    elif current_status == InventoryStatus.OUT_OF_STOCK:
        return InventoryStatus.IN_STOCK
    return current_status
