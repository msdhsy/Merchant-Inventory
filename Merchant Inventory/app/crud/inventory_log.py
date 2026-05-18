"""库存变动日志 CRUD"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.inventory_log import InventoryLog, LogAction
from app.models.inventory import Inventory
from app.schemas.inventory_log import InventoryLogOut


async def create_log(
    db: AsyncSession,
    inventory_id: int,
    action: LogAction,
    quantity_before: int | None = None,
    quantity_after: int | None = None,
    quantity_change: int | None = None,
    price: float | None = None,
    note: str | None = None,
) -> InventoryLog:
    """记录一条库存变动日志"""
    log = InventoryLog(
        inventory_id=inventory_id,
        action=action.value if isinstance(action, LogAction) else action,
        quantity_before=quantity_before,
        quantity_after=quantity_after,
        quantity_change=quantity_change,
        price=price,
        note=note,
    )
    db.add(log)
    await db.flush()
    return log


async def get_logs_by_inventory(
    db: AsyncSession,
    inventory_id: int,
    skip: int = 0,
    limit: int = 20,
) -> list[InventoryLog]:
    """查询某条库存记录的变动历史"""
    result = await db.execute(
        select(InventoryLog)
        .where(InventoryLog.inventory_id == inventory_id)
        .order_by(InventoryLog.create_time.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


async def get_all_logs(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 50,
) -> list[InventoryLog]:
    """查询所有日志（全局变动记录）"""
    result = await db.execute(
        select(InventoryLog)
        .order_by(InventoryLog.create_time.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()
