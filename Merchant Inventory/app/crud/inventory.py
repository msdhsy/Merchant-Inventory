"""库存 CRUD + 复杂查询"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func as sa_func, and_, case
from sqlalchemy.orm import selectinload
from app.models import Inventory, Business
from app.models.inventory import InventoryStatus
from app.schemas import InventoryCreate, InventoryUpdate, InventoryQueryParams, InventoryWithBusiness, InventoryStats


async def get_inventory(db: AsyncSession, inventory_id: int):
    """根据 ID 获取库存记录"""
    result = await db.execute(select(Inventory).where(Inventory.id == inventory_id))
    return result.scalar_one_or_none()


async def get_all_inventory(db: AsyncSession, skip: int = 0, limit: int = 10):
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
    update_data = inventory_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_inventory, field, value)
    await db.flush()
    await db.refresh(db_inventory)
    return db_inventory


async def delete_inventory(db: AsyncSession, db_inventory: Inventory):
    await db.delete(db_inventory)
    await db.flush()


async def transfer_inventory(db: AsyncSession, source_id: int, target_id: int, quantity: int) -> dict:

    source = await get_inventory(db, source_id)
    target = await get_inventory(db, target_id)

    source.quantity -= quantity
    target.quantity += quantity
    await db.flush()

    return {"source": source, "target": target}


async def query_inventory_with_filters(
    db: AsyncSession,
    params: InventoryQueryParams,
) -> tuple[list[Inventory], int]:

    query = select(Inventory)
    count_query = select(sa_func.count(Inventory.id))
    conditions = []

    if params.business_id is not None:
        conditions.append(Inventory.business_id == params.business_id)

    if params.status is not None:
        conditions.append(Inventory.status == params.status)

    if params.min_price is not None:
        conditions.append(Inventory.price >= params.min_price)

    if params.max_price is not None:
        conditions.append(Inventory.price <= params.max_price)

    if params.min_quantity is not None:
        conditions.append(Inventory.quantity >= params.min_quantity)

    if params.max_quantity is not None:
        conditions.append(Inventory.quantity <= params.max_quantity)

    if params.keyword:
        keyword = f"%{params.keyword}%"
        conditions.append(
            (Inventory.product_name.like(keyword)) | (Inventory.sku.like(keyword))
        )

    if conditions:
        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

    sort_field = getattr(Inventory, params.sort_by, Inventory.id)
    if params.sort_order == "desc":
        query = query.order_by(sort_field.desc())
    else:
        query = query.order_by(sort_field.asc())

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    offset = (params.page - 1) * params.page_size
    query = query.offset(offset).limit(params.page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return items, total


async def get_inventory_with_business(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 10,
) -> list[InventoryWithBusiness]:

    query = (
        select(Inventory)
        .options(selectinload(Inventory.business))  # 预加载 business 关系
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    inventories = result.scalars().all()

    return [
        InventoryWithBusiness(
            id=inv.id,
            product_name=inv.product_name,
            sku=inv.sku,
            quantity=inv.quantity,
            price=inv.price,
            status=inv.status,
            business_name=inv.business.name if inv.business else "未知",
            business_phone=inv.business.phone if inv.business else "未知",
            create_time=inv.create_time,
        )
        for inv in inventories
    ]


async def get_inventory_stats_by_business(
    db: AsyncSession,
) -> list[InventoryStats]:

    query = (
        select(
            Business.id.label("business_id"),
            Business.name.label("business_name"),
            sa_func.count(Inventory.id).label("total_products"),
            sa_func.coalesce(sa_func.sum(Inventory.quantity), 0).label("total_quantity"),
            sa_func.coalesce(sa_func.sum(Inventory.quantity * Inventory.price), 0).label("total_value"),
            sa_func.coalesce(
                sa_func.sum(
                    case((Inventory.status == InventoryStatus.OUT_OF_STOCK, 1), else_=0)
                ), 0
            ).label("out_of_stock_count"),
        )
        .join(Inventory, Inventory.business_id == Business.id, isouter=True)
        .group_by(Business.id, Business.name)
    )
    result = await db.execute(query)
    rows = result.all()

    return [
        InventoryStats(
            business_id=row.business_id,
            business_name=row.business_name,
            total_products=row.total_products,
            total_quantity=row.total_quantity,
            total_value=float(row.total_value),
            out_of_stock_count=row.out_of_stock_count,
        )
        for row in rows
    ]


async def get_low_stock_alerts(
    db: AsyncSession,
    threshold: int = 10,
) -> list[Inventory]:

    query = (
        select(Inventory)
        .where(Inventory.quantity < threshold)
        .order_by(Inventory.quantity.asc())
    )
    result = await db.execute(query)
    return result.scalars().all()
