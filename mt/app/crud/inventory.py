"""库存 CRUD"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Inventory
from app.schemas import InventoryCreate, InventoryUpdate


async def get_inventory(db: AsyncSession, inventory_id: int):
    """根据 ID 获取库存记录"""
    result = await db.execute(select(Inventory).where(Inventory.id == inventory_id))
    return result.scalar_one_or_none()


async def get_all_inventory(db: AsyncSession, skip: int = 0, limit: int = 100):
    """获取所有库存记录"""
    result = await db.execute(select(Inventory).offset(skip).limit(limit))
    return result.scalars().all()


async def get_inventory_by_business(db: AsyncSession, business_id: int):
    """根据商家 ID 获取库存列表"""
    result = await db.execute(select(Inventory).where(Inventory.business_id == business_id))
    return result.scalars().all()


async def create_inventory(db: AsyncSession, inventory_in: InventoryCreate):
    """创建库存记录"""
    db_inventory = Inventory(**inventory_in.model_dump())
    db.add(db_inventory)
    await db.flush()
    await db.refresh(db_inventory)
    return db_inventory


async def update_inventory(db: AsyncSession, db_inventory: Inventory, inventory_in: InventoryUpdate):
    """部分更新库存"""
    update_data = inventory_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_inventory, field, value)
    await db.flush()
    await db.refresh(db_inventory)
    return db_inventory


async def delete_inventory(db: AsyncSession, db_inventory: Inventory):
    """删除库存记录"""
    await db.delete(db_inventory)
    await db.flush()
