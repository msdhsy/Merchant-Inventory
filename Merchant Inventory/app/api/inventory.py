"""库存路由"""
import logging
import math
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import get_db
from app.schemas import (
    Response, InventoryOut, InventoryCreate, InventoryUpdate, InventoryTransfer,
    InventoryQueryParams, InventoryWithBusiness, InventoryStats,
)
from app.schemas.inventory_log import StockIn, StockOut, InventoryLogOut
from app.crud import get_inventory, get_all_inventory, get_inventory_by_business
from app.services.inventory import (
    create_inventory_service,
    update_inventory_service,
    delete_inventory_service,
    transfer_inventory_service,
    query_inventory_service,
    get_inventory_with_business_service,
    get_inventory_stats_service,
    get_low_stock_alerts_service,
    stock_in_service,
    stock_out_service,
)
from app.services.inventory_log import get_inventory_logs, get_all_logs_service

logger = logging.getLogger("app")
router = APIRouter(prefix="/api/v1/inventory", tags=["库存管理"])


# ============================================================
# 基础 CRUD（通过 service 层）
# ============================================================

@router.get("", response_model=Response[list[InventoryOut]], summary="获取全部库存")
async def list_inventory(db: AsyncSession = Depends(get_db)):
    items = await get_all_inventory(db)
    logger.info(f"查询库存列表，共 {len(items)} 条")
    return Response.ok(data=items)


@router.get("/{inventory_id}", response_model=Response[InventoryOut], summary="获取单个库存记录")
async def get_single_inventory(inventory_id: int, db: AsyncSession = Depends(get_db)):
    item = await get_inventory(db, inventory_id)
    if not item:
        logger.warning(f"查询库存失败: id={inventory_id} 不存在")
        raise HTTPException(status_code=404, detail=f"库存记录 id {inventory_id} 不存在")
    return Response.ok(data=item)


@router.get("/business/{business_id}", response_model=Response[list[InventoryOut]], summary="获取某商家的所有库存")
async def list_business_inventory(business_id: int, db: AsyncSession = Depends(get_db)):
    items = await get_inventory_by_business(db, business_id)
    logger.info(f"查询商家库存: business_id={business_id}, 共 {len(items)} 条")
    return Response.ok(data=items)


@router.post("", response_model=Response[InventoryOut], status_code=201, summary="添加库存记录")
async def create_new_inventory(inventory_in: InventoryCreate, db: AsyncSession = Depends(get_db)):
    new_item = await create_inventory_service(db, inventory_in)
    logger.info(f"创建库存成功: business_id={inventory_in.business_id}, id={new_item.id}")
    return Response.created(new_item)


@router.put("/{inventory_id}", response_model=Response[InventoryOut], summary="更新库存记录")
async def update_existing_inventory(inventory_id: int, inventory_in: InventoryUpdate, db: AsyncSession = Depends(get_db)):
    updated = await update_inventory_service(db, inventory_id, inventory_in)
    logger.info(f"更新库存成功: id={inventory_id}")
    return Response.ok(updated)


@router.delete("/{inventory_id}", response_model=Response[None], summary="删除库存记录")
async def delete_existing_inventory(inventory_id: int, db: AsyncSession = Depends(get_db)):
    await delete_inventory_service(db, inventory_id)
    logger.info(f"删除库存成功: id={inventory_id}")
    return Response(code=200, message="删除成功", data=None)


@router.post("/transfer", response_model=Response[None], summary="库存调拨（事务操作）")
async def transfer_stock(transfer: InventoryTransfer, db: AsyncSession = Depends(get_db)):
    await transfer_inventory_service(db, transfer.source_id, transfer.target_id, transfer.quantity)
    logger.info(f"库存调拨: {transfer.source_id} -> {transfer.target_id}, 数量={transfer.quantity}")
    return Response(code=200, message="调拨成功", data=None)


# ============================================================
# 入库/出库（第 4 项新增）
# ============================================================

@router.post("/stock-in", response_model=Response[InventoryOut], summary="入库操作")
async def stock_in(stock_in: StockIn, db: AsyncSession = Depends(get_db)):
    """
    入库：增加指定库存的数量。
    自动更新状态（缺货 → 在库），自动记录日志。
    """
    item = await stock_in_service(db, stock_in)
    logger.info(f"入库: inventory_id={stock_in.inventory_id}, +{stock_in.quantity}")
    return Response.ok(data=item)


@router.post("/stock-out", response_model=Response[InventoryOut], summary="出库操作")
async def stock_out(stock_out: StockOut, db: AsyncSession = Depends(get_db)):
    """
    出库：减少指定库存的数量。
    库存不足会拒绝，数量归零自动标记"缺货"，自动记录日志。
    """
    item = await stock_out_service(db, stock_out)
    logger.info(f"出库: inventory_id={stock_out.inventory_id}, -{stock_out.quantity}")
    return Response.ok(data=item)


# ============================================================
# 库存变动日志（第 4 项新增）
# ============================================================

@router.get("/{inventory_id}/logs", response_model=Response[list[InventoryLogOut]], summary="查询库存变动日志")
async def get_logs(
    inventory_id: int,
    skip: int = Query(default=0, ge=0, description="偏移量"),
    limit: int = Query(default=20, ge=1, le=100, description="返回条数"),
    db: AsyncSession = Depends(get_db),
):
    """查询指定库存的所有变动记录"""
    logs = await get_inventory_logs(db, inventory_id, skip=skip, limit=limit)
    return Response.ok(data=logs)


@router.get("/logs", response_model=Response[list[InventoryLogOut]], summary="全局变动日志")
async def get_all_logs_endpoint(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """查询所有库存的变动记录（全局审计）"""
    logs = await get_all_logs_service(db, skip=skip, limit=limit)
    logger.info(f"查询全局日志: {len(logs)} 条")
    return Response.ok(data=logs)


# ============================================================
# 复杂查询（第 9 项）
# ============================================================

@router.get("/query", response_model=Response[dict], summary="多条件筛选 + 分页 + 排序")
async def filtered_inventory(
    business_id: int | None = Query(default=None, description="按商家ID筛选"),
    status: str | None = Query(default=None, description="按状态筛选：在库/缺货/预留"),
    min_price: float | None = Query(default=None, ge=0, description="最低价格"),
    max_price: float | None = Query(default=None, ge=0, description="最高价格"),
    min_quantity: int | None = Query(default=None, ge=0, description="最低库存"),
    max_quantity: int | None = Query(default=None, ge=0, description="最高库存"),
    keyword: str | None = Query(default=None, max_length=100, description="按商品名/SKU模糊搜索"),
    sort_by: str = Query(default="id", description="排序字段"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$", description="排序方向"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    from app.schemas.inventory import InventoryStatus

    status_enum = None
    if status:
        try:
            status_enum = InventoryStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"无效的状态值: {status}")

    params = InventoryQueryParams(
        business_id=business_id,
        status=status_enum,
        min_price=min_price,
        max_price=max_price,
        min_quantity=min_quantity,
        max_quantity=max_quantity,
        keyword=keyword,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )

    items, total = await query_inventory_service(db, params)
    total_pages = math.ceil(total / page_size) if total > 0 else 0

    logger.info(f"复杂查询: {total}条结果, 第{page}页")
    return Response.ok(data={
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    })


@router.get("/with-business", response_model=Response[list[InventoryWithBusiness]], summary="库存 + 商家信息（JOIN查询）")
async def inventory_with_business_info(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    items = await get_inventory_with_business_service(db, skip=skip, limit=limit)
    logger.info(f"关联查询库存+商家: 共 {len(items)} 条")
    return Response.ok(data=items)


@router.get("/stats", response_model=Response[list[InventoryStats]], summary="各商家库存统计（聚合查询）")
async def inventory_statistics(db: AsyncSession = Depends(get_db)):
    stats = await get_inventory_stats_service(db)
    logger.info(f"库存统计: {len(stats)} 个商家")
    return Response.ok(data=stats)


@router.get("/low-stock-alert", response_model=Response[list[InventoryOut]], summary="低库存预警")
async def low_stock_alert(
    threshold: int = Query(default=10, ge=1, description="库存阈值"),
    db: AsyncSession = Depends(get_db),
):
    items = await get_low_stock_alerts_service(db, threshold=threshold)
    logger.info(f"低库存预警: {len(items)} 条低于阈值 {threshold}")
    return Response.ok(data=items)
