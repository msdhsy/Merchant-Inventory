from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import Business
from app.schemas import BusinessCreate, BusinessUpdate


async def get_business(db: AsyncSession, business_id: int):
    result = await db.execute(select(Business).where(Business.id == business_id))
    return result.scalar_one_or_none()


async def get_all_business(db: AsyncSession, skip: int = 0, limit: int = 100):
    result = await db.execute(select(Business).offset(skip).limit(limit))
    return result.scalars().all()


async def create_business(db: AsyncSession, business_in: BusinessCreate):
    db_business = Business(**business_in.model_dump())
    db.add(db_business)
    await db.flush()
    await db.refresh(db_business)
    return db_business


async def update_business(db: AsyncSession, db_business: Business, business_in: BusinessUpdate):
    update_data = business_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_business, field, value)
    await db.flush()
    await db.refresh(db_business)
    return db_business


async def delete_business(db: AsyncSession, db_business: Business):
    await db.delete(db_business)
    await db.flush()
