"""Tests for Pydantic data models."""

import pytest
from pydantic import ValidationError
from src.data_models import ConsumableItem, PolicyConfig, StockRecommendation


class TestConsumableItem:
    """测试 ConsumableItem 模型"""

    def test_valid_item(self):
        """测试有效数据创建模型"""
        item = ConsumableItem(
            department="手术室",
            category="high_value",
            item_code="SUT001",
            item_name="可吸收缝线",
            monthly_consumption_qty=[100, 110, 95, 105, 120, 115, 108, 112, 118, 105, 98, 102],
            supplier_lead_time_days=14,
            unit_cost=25.5,
            stockout_cost_factor=5.0,
            overstock_cost_factor=2.0,
        )
        assert item.department == "手术室"
        assert item.category == "high_value"

    def test_negative_consumption_rejected(self):
        """测试负消耗量被拒绝"""
        with pytest.raises(ValidationError) as exc_info:
            ConsumableItem(
                department="手术室",
                category="normal",
                item_code="SUT001",
                item_name="可吸收缝线",
                monthly_consumption_qty=[100, -10, 95, 105, 120, 115, 108, 112, 118, 105, 98, 102],
                supplier_lead_time_days=14,
                unit_cost=25.5,
                stockout_cost_factor=5.0,
                overstock_cost_factor=2.0,
            )
        assert "月度消耗量不能为负" in str(exc_info.value)

    def test_invalid_unit_cost_rejected(self):
        """测试非正单位成本被拒绝"""
        with pytest.raises(ValidationError):
            ConsumableItem(
                department="手术室",
                category="normal",
                item_code="SUT001",
                item_name="可吸收缝线",
                monthly_consumption_qty=[100, 110, 95, 105, 120, 115, 108, 112, 118, 105, 98, 102],
                supplier_lead_time_days=14,
                unit_cost=-5,
                stockout_cost_factor=5.0,
                overstock_cost_factor=2.0,
            )

    def test_cost_factor_out_of_range_rejected(self):
        """测试成本因子超出范围被拒绝"""
        with pytest.raises(ValidationError):
            ConsumableItem(
                department="手术室",
                category="normal",
                item_code="SUT001",
                item_name="可吸收缝线",
                monthly_consumption_qty=[100, 110, 95, 105, 120, 115, 108, 112, 118, 105, 98, 102],
                supplier_lead_time_days=14,
                unit_cost=25.5,
                stockout_cost_factor=15,  # 超出 [0.1, 10] 范围
                overstock_cost_factor=2.0,
            )


class TestPolicyConfig:
    """测试 PolicyConfig 模型"""

    def test_valid_policy(self):
        """测试有效配置"""
        policy = PolicyConfig(
            service_level_target=0.95,
            safety_stock_method="z-score",
        )
        assert policy.service_level_target == 0.95
        assert policy.safety_stock_method == "z-score"

    def test_invalid_service_level_too_low(self):
        """测试服务水平过低被拒绝"""
        with pytest.raises(ValidationError):
            PolicyConfig(service_level_target=0.3)  # 低于 0.5

    def test_invalid_service_level_too_high(self):
        """测试服务水平过高被拒绝"""
        with pytest.raises(ValidationError):
            PolicyConfig(service_level_target=1.0)  # 高于 0.9999

    def test_invalid_method_rejected(self):
        """测试无效方法被拒绝"""
        with pytest.raises(ValidationError):
            PolicyConfig(
                service_level_target=0.95,
                safety_stock_method="invalid_method",
            )


class TestStockRecommendation:
    """测试 StockRecommendation 模型"""

    def test_valid_recommendation(self):
        """测试有效推荐"""
        rec = StockRecommendation(
            item_code="SUT001",
            item_name="可吸收缝线",
            recommended_qty=100,
            confidence_low=80,
            confidence_high=120,
            alert_level="normal",
        )
        assert rec.recommended_qty == 100

    def test_confidence_low_greater_than_high_rejected(self):
        """测试置信区间下限大于上限被拒绝"""
        with pytest.raises(ValidationError):
            StockRecommendation(
                item_code="SUT001",
                item_name="可吸收缝线",
                recommended_qty=100,
                confidence_low=150,
                confidence_high=120,
                alert_level="normal",
            )