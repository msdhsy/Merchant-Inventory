"""库存 CRUD + 复杂查询"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func as sa_func, and_
from sqlalchemy.orm import selectinload
from app.models import Inventory, Business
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


async def transfer_inventory(db: AsyncSession, source_id: int, target_id: int, quantity: int) -> dict:
    """
    库存调拨 — 纯数据库操作（业务规则由 service 层处理）
    
    注意：此函数不校验库存是否充足、源目标是否相同。
    这些规则应在 service 层判断后，再调用此函数执行。
    """
    source = await get_inventory(db, source_id)
    target = await get_inventory(db, target_id)

    source.quantity -= quantity
    target.quantity += quantity
    await db.flush()

    return {"source": source, "target": target}


# ============================================================
# 复杂查询（第 9 项）
# ============================================================

async def query_inventory_with_filters(
    db: AsyncSession,
    params: InventoryQueryParams,
) -> tuple[list[Inventory], int]:
    """
    多条件筛选 + 分页 + 排序
    
    返回: (当前页数据列表, 总记录数)
    
    核心技术点：
    1. 动态构建 WHERE 条件（只加非 None 的过滤条件）
    2. count 查询和 data 查询分离（先 count 再 limit/offset）
    3. 支持多字段排序
    """
    # 1. 构建基础查询
    query = select(Inventory)
    count_query = select(sa_func.count(Inventory.id))
    conditions = []

    # 2. 动态添加过滤条件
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
        # 模糊搜索：商品名或 SKU 包含关键字
        keyword = f"%{params.keyword}%"
        conditions.append(
            (Inventory.product_name.like(keyword)) | (Inventory.sku.like(keyword))
        )

    # 3. 应用条件
    if conditions:
        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

    # 4. 排序
    sort_field = getattr(Inventory, params.sort_by, Inventory.id)
    if params.sort_order == "desc":
        query = query.order_by(sort_field.desc())
    else:
        query = query.order_by(sort_field.asc())

    # 5. 先查总数
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # 6. 再查分页数据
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
    """
    关联查询：库存 + 商家信息（JOIN）
    
    核心技术点：
    1. selectinload 预加载关联数据（避免 N+1 查询）
    2. 手动构建联合响应模型
    """
    query = (
        select(Inventory)
        .options(selectinload(Inventory.business))  # 预加载 business 关系
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(query)
    inventories = result.scalars().all()

    # 手动组装联合响应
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
    """
    聚合统计：每个商家的库存汇总
    
    核心技术点：
    1. GROUP BY + 聚合函数（COUNT, SUM, CASE WHEN）
    2. JOIN 两张表
    3. COALESCE 处理 NULL 值
    """
    query = (
        select(
            Business.id.label("business_id"),
            Business.name.label("business_name"),
            sa_func.count(Inventory.id).label("total_products"),
            sa_func.coalesce(sa_func.sum(Inventory.quantity), 0).label("total_quantity"),
            sa_func.coalesce(sa_func.sum(Inventory.quantity * Inventory.price), 0).label("total_value"),
            sa_func.coalesce(
                sa_func.sum(
                    sa_func.case((Inventory.status == "缺货", 1), else_=0)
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
    """
    低库存预警：查询库存数量低于阈值的商品
    
    核心技术点：
    1. 简单但实用：WHERE quantity < threshold
    2. 按数量升序排列（最紧急的排在前面）
    """
    query = (
        select(Inventory)
        .where(Inventory.quantity < threshold)
        .order_by(Inventory.quantity.asc())
    )
    result = await db.execute(query)
    return result.scalars().all()
