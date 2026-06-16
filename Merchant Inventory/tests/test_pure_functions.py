"""
第 1 类测试：纯函数测试（最简单，不需要数据库）

学习点：
  - 纯函数 = 输入相同，输出一定相同，没有副作用
  - 这类测试最好写、最快、最可靠
  - 永远优先测纯函数

运行方式：
  cd /Users/mac/PythonProject/Merchant\ Inventory
  source .venv/bin/activate
  pytest tests/test_pure_functions.py -v
"""
import pytest
from app.models.inventory import InventoryStatus
from app.services.inventory import _auto_status


# ============================================================
# 测试 _auto_status：根据数量自动判断库存状态
# ============================================================

class TestAutoStatus:
    """测试库存状态自动切换逻辑"""

    def test_quantity_zero_becomes_out_of_stock(self):
        """数量为 0 → 缺货"""
        result = _auto_status(quantity=0, current_status=InventoryStatus.IN_STOCK)
        assert result == InventoryStatus.OUT_OF_STOCK

    def test_quantity_zero_stays_out_of_stock(self):
        """已经是缺货，数量为 0 → 保持缺货"""
        result = _auto_status(quantity=0, current_status=InventoryStatus.OUT_OF_STOCK)
        assert result == InventoryStatus.OUT_OF_STOCK

    def test_was_out_of_stock_now_has_stock(self):
        """之前缺货，现在有货了 → 在库"""
        result = _auto_status(quantity=5, current_status=InventoryStatus.OUT_OF_STOCK)
        assert result == InventoryStatus.IN_STOCK

    def test_normal_stock_stays_in_stock(self):
        """正常有货，保持在库"""
        result = _auto_status(quantity=10, current_status=InventoryStatus.IN_STOCK)
        assert result == InventoryStatus.IN_STOCK

    def test_reserved_stays_reserved(self):
        """预留状态，有货时保持预留"""
        result = _auto_status(quantity=5, current_status=InventoryStatus.RESERVED)
        assert result == InventoryStatus.RESERVED

    def test_reserved_with_zero_becomes_out_of_stock(self):
        """预留状态，数量变 0 → 缺货（0 优先于一切）"""
        result = _auto_status(quantity=0, current_status=InventoryStatus.RESERVED)
        assert result == InventoryStatus.OUT_OF_STOCK
