"""CRUD 操作"""
from app.crud.business import (
    get_business,
    get_all_business,
    create_business,
    update_business,
    delete_business,
)
from app.crud.inventory import (
    get_inventory,
    get_all_inventory,
    get_inventory_by_business,
    create_inventory,
    update_inventory,
    delete_inventory,
    transfer_inventory,
    # 复杂查询
    query_inventory_with_filters,
    get_inventory_with_business,
    get_inventory_stats_by_business,
    get_low_stock_alerts,
)
from app.crud.inventory_log import (
    create_log,
    get_logs_by_inventory,
    get_all_logs,
)
