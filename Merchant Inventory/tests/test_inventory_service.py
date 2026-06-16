"""
第 3 类测试：Service 层 Mock 测试（最核心，面试最爱问）

学习点：
  - Mock = 用假对象替代真实依赖（数据库、外部API）
  - 测试 service 层的业务逻辑，不依赖真实数据库
  - AsyncMock = 异步版本的 Mock，用于 await 的函数
  - MagicMock = 创建模拟对象，可以自定义属性

运行方式：
  pytest tests/test_inventory_service.py -v

为什么用 Mock：
  1. 不需要启动数据库 → 测试更快
  2. 不受数据状态影响 → 测试更稳定
  3. 只测业务逻辑 → 出了问题一定是代码的 bug
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from types import SimpleNamespace

from fastapi import HTTPException

from app.services.inventory import (
    stock_in_service,
    stock_out_service,
    transfer_inventory_service,
    create_inventory_service,
    delete_inventory_service,
)
from app.schemas.inventory_log import StockIn, StockOut
from app.models.inventory import InventoryStatus


# ============================================================
# 辅助函数：快速创建模拟对象
# ============================================================

def make_inventory(id=1, quantity=100, status=InventoryStatus.IN_STOCK, price=9.99, product_name="测试商品"):
    """创建一个模拟库存对象"""
    return SimpleNamespace(
        id=id,
        quantity=quantity,
        status=status,
        price=price,
        product_name=product_name,
    )


def make_db():
    """创建一个模拟数据库 session"""
    db = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    return db


# ============================================================
# 入库测试
# ============================================================

class TestStockIn:
    """测试入库业务逻辑"""

    @pytest.mark.asyncio
    async def test_stock_in_normal(self):
        """正常入库：数量增加"""
        db = make_db()
        item = make_inventory(quantity=50)

        # 模拟 get_inventory 返回 item
        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=item):
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                stock_in = StockIn(inventory_id=1, quantity=30, note="测试入库")
                result = await stock_in_service(db, stock_in)

        assert result.quantity == 80  # 50 + 30

    @pytest.mark.asyncio
    async def test_stock_in_from_zero_becomes_in_stock(self):
        """从缺货变有货：状态自动切为在库"""
        db = make_db()
        item = make_inventory(quantity=0, status=InventoryStatus.OUT_OF_STOCK)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=item):
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                stock_in = StockIn(inventory_id=1, quantity=10)
                result = await stock_in_service(db, stock_in)

        assert result.quantity == 10
        assert result.status == InventoryStatus.IN_STOCK

    @pytest.mark.asyncio
    async def test_stock_in_not_found_raises_404(self):
        """库存不存在 → 404"""
        db = make_db()

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=None):
            stock_in = StockIn(inventory_id=999, quantity=10)
            with pytest.raises(HTTPException) as exc_info:
                await stock_in_service(db, stock_in)

        assert exc_info.value.status_code == 404


# ============================================================
# 出库测试
# ============================================================

class TestStockOut:
    """测试出库业务逻辑"""

    @pytest.mark.asyncio
    async def test_stock_out_normal(self):
        """正常出库：数量减少"""
        db = make_db()
        item = make_inventory(quantity=50)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=item):
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                stock_out = StockOut(inventory_id=1, quantity=20, note="测试出库")
                result = await stock_out_service(db, stock_out)

        assert result.quantity == 30  # 50 - 20

    @pytest.mark.asyncio
    async def test_stock_out_all_becomes_out_of_stock(self):
        """全部出库：状态自动切为缺货"""
        db = make_db()
        item = make_inventory(quantity=50)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=item):
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                stock_out = StockOut(inventory_id=1, quantity=50)
                result = await stock_out_service(db, stock_out)

        assert result.quantity == 0
        assert result.status == InventoryStatus.OUT_OF_STOCK

    @pytest.mark.asyncio
    async def test_stock_out_insufficient_raises_400(self):
        """库存不足 → 400"""
        db = make_db()
        item = make_inventory(quantity=10)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=item):
            stock_out = StockOut(inventory_id=1, quantity=20)
            with pytest.raises(HTTPException) as exc_info:
                await stock_out_service(db, stock_out)

        assert exc_info.value.status_code == 400
        assert "库存不足" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_stock_out_not_found_raises_404(self):
        """库存不存在 → 404"""
        db = make_db()

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=None):
            stock_out = StockOut(inventory_id=999, quantity=10)
            with pytest.raises(HTTPException) as exc_info:
                await stock_out_service(db, stock_out)

        assert exc_info.value.status_code == 404


# ============================================================
# 调拨测试
# ============================================================

class TestTransfer:
    """测试库存调拨业务逻辑"""

    @pytest.mark.asyncio
    async def test_transfer_normal(self):
        """正常调拨：源减少，目标增加"""
        db = make_db()
        source = make_inventory(id=1, quantity=100)
        target = make_inventory(id=2, quantity=50)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock) as mock_get:
            # 第一次调用返回 source，第二次返回 target
            mock_get.side_effect = [source, target]
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                result = await transfer_inventory_service(db, source_id=1, target_id=2, quantity=30)

        assert result["source"].quantity == 70   # 100 - 30
        assert result["target"].quantity == 80   # 50 + 30

    @pytest.mark.asyncio
    async def test_transfer_source_to_zero(self):
        """源调空 → 源自动变缺货"""
        db = make_db()
        source = make_inventory(id=1, quantity=50)
        target = make_inventory(id=2, quantity=10)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = [source, target]
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                result = await transfer_inventory_service(db, source_id=1, target_id=2, quantity=50)

        assert result["source"].quantity == 0
        assert result["source"].status == InventoryStatus.OUT_OF_STOCK

    @pytest.mark.asyncio
    async def test_transfer_same_id_raises_400(self):
        """源和目标相同 → 400"""
        db = make_db()

        with pytest.raises(HTTPException) as exc_info:
            await transfer_inventory_service(db, source_id=1, target_id=1, quantity=10)

        assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_transfer_insufficient_raises_400(self):
        """源库存不足 → 400"""
        db = make_db()
        source = make_inventory(id=1, quantity=10)
        target = make_inventory(id=2, quantity=50)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = [source, target]
            with pytest.raises(HTTPException) as exc_info:
                await transfer_inventory_service(db, source_id=1, target_id=2, quantity=20)

        assert exc_info.value.status_code == 400
        assert "源库存不足" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_transfer_target_was_out_of_stock(self):
        """目标之前缺货，调入后自动变在库"""
        db = make_db()
        source = make_inventory(id=1, quantity=100)
        target = make_inventory(id=2, quantity=0, status=InventoryStatus.OUT_OF_STOCK)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock) as mock_get:
            mock_get.side_effect = [source, target]
            with patch("app.services.inventory.create_log", new_callable=AsyncMock):
                result = await transfer_inventory_service(db, source_id=1, target_id=2, quantity=10)

        assert result["target"].quantity == 10
        assert result["target"].status == InventoryStatus.IN_STOCK


# ============================================================
# 删除测试
# ============================================================

class TestDelete:
    """测试删除业务逻辑"""

    @pytest.mark.asyncio
    async def test_delete_normal(self):
        """正常删除：记录日志 + 执行删除"""
        db = make_db()
        item = make_inventory(quantity=20)

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=item):
            with patch("app.services.inventory.create_log", new_callable=AsyncMock) as mock_log:
                with patch("app.services.inventory.delete_inventory", new_callable=AsyncMock):
                    await delete_inventory_service(db, inventory_id=1)

        # 验证日志被调用（action=DELETE）
        mock_log.assert_called_once()
        call_kwargs = mock_log.call_args.kwargs
        assert call_kwargs["action"].value == "删除"

    @pytest.mark.asyncio
    async def test_delete_not_found_raises_404(self):
        """删除不存在的库存 → 404"""
        db = make_db()

        with patch("app.services.inventory.get_inventory", new_callable=AsyncMock, return_value=None):
            with pytest.raises(HTTPException) as exc_info:
                await delete_inventory_service(db, inventory_id=999)

        assert exc_info.value.status_code == 404
