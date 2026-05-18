"""商家 CRUD"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Business
from app.schemas import BusinessCreate, BusinessUpdate


async def get_business(db: AsyncSession, business_id: int):
    """根据 ID 获取单个商家"""
    result = await db.execute(select(Business).where(Business.id == business_id))
    return result.scalar_one_or_none()


async def get_all_business(db: AsyncSession, skip: int = 0, limit: int = 100):
    """获取所有商家列表"""
    result = await db.execute(select(Business).offset(skip).limit(limit))
    return result.scalars().all()


async def create_business(db: AsyncSession, business_in: BusinessCreate):
    """创建新商家"""
    db_business = Business(**business_in.model_dump())
    db.add(db_business)
    await db.flush()
    await db.refresh(db_business)
    return db_business


async def update_business(db: AsyncSession, db_business: Business, business_in: BusinessUpdate):
    """部分更新商家信息"""
    update_data = business_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_business, field, value)
    await db.flush()
    await db.refresh(db_business)
    return db_business


async def delete_business(db: AsyncSession, db_business: Business):
    """删除商家"""
    await db.delete(db_business)
    await db.flush()
