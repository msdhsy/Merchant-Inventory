"""库存变动日志 Service"""
from sqlalchemy.ext.asyncio import AsyncSession
from app.crud.inventory_log import create_log, get_logs_by_inventory, get_all_logs
from app.schemas.inventory_log import InventoryLogOut
from app.models.inventory_log import LogAction


async def log_inventory_change(
    db: AsyncSession,
    inventory_id: int,
    action: LogAction,
    quantity_before: int | None = None,
    quantity_after: int | None = None,
    quantity_change: int | None = None,
    price: float | None = None,
    note: str | None = None,
) -> InventoryLogOut:
    """记录库存变动日志"""
    log = await create_log(
        db,
        inventory_id=inventory_id,
        action=action,
        quantity_before=quantity_before,
        quantity_after=quantity_after,
        quantity_change=quantity_change,
        price=price,
        note=note,
    )
    return InventoryLogOut.model_validate(log)


async def get_inventory_logs(
    db: AsyncSession,
    inventory_id: int,
    skip: int = 0,
    limit: int = 20,
) -> list[InventoryLogOut]:
    """查询某库存记录的变动历史"""
    logs = await get_logs_by_inventory(db, inventory_id, skip=skip, limit=limit)
    return [InventoryLogOut.model_validate(log) for log in logs]


async def get_all_logs_service(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 50,
) -> list[InventoryLogOut]:
    """查询全局日志"""
    logs = await get_all_logs(db, skip=skip, limit=limit)
    return [InventoryLogOut.model_validate(log) for log in logs]
