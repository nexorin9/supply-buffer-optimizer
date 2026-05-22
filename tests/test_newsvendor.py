"""报童模型核心引擎测试"""

import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.newsvendor import NewsvendorEngine
from src.data_models import ConsumableItem, PolicyConfig


def test_single_period_basic():
    """测试：已知均值μ=100, σ=20, Cu=5, Co=5 → optimal_order ≈ 100（服务率 50%）"""
    policy = PolicyConfig(service_level_target=0.5, safety_stock_method='z-score')
    engine = NewsvendorEngine(policy)

    # 12个月历史数据
    history = [95, 105, 98, 102, 100, 97, 103, 99, 101, 104, 96, 98]

    item = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST001',
        item_name='测试耗材',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    result = engine.compute(item)

    # Cu=Co=5 → service_level=0.5 → 最优解 ≈ 均值
    # 均值 ≈ 100，误差 ±5% → [95, 105]
    assert 95 <= result.recommended_qty <= 105, f"Expected ~100, got {result.recommended_qty}"


def test_lead_time_effect():
    """测试：lead_time=14天 → lead_time_periods=0.5（月），验证安全库存放大效应"""
    policy = PolicyConfig(service_level_target=0.95, safety_stock_method='z-score')
    engine = NewsvendorEngine(policy)

    # 使用有方差的实际数据 (μ=100, σ≈10)
    history = [90, 95, 100, 105, 110, 98, 102, 97, 103, 99, 101, 95]
    item_no_lt = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_NO_LT',
        item_name='无交付周期',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    item_with_lt = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_WITH_LT',
        item_name='有交付周期',
        monthly_consumption_qty=history,
        supplier_lead_time_days=14,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    result_no_lt = engine.compute(item_no_lt)
    result_with_lt = engine.compute(item_with_lt)

    # 有 lead time 的品规置信区间应该更宽（sigma_effective 更大）
    no_lt_width = result_no_lt.confidence_high - result_no_lt.confidence_low
    with_lt_width = result_with_lt.confidence_high - result_with_lt.confidence_low
    assert with_lt_width > no_lt_width, \
        f"With lead time should have wider confidence interval: no_lt_width={no_lt_width}, with_lt_width={with_lt_width}"


def test_lead_time_30days():
    """测试：lead_time=0 vs lead_time=30天，验证 σ_effective 差异"""
    policy = PolicyConfig(service_level_target=0.95, safety_stock_method='z-score')
    engine = NewsvendorEngine(policy)

    # 使用有方差的实际数据
    history = [90, 95, 100, 105, 110, 98, 102, 97, 103, 99, 101, 95]
    item_no_lt = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_NO_LT',
        item_name='无交付周期',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    item_30d_lt = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_30D_LT',
        item_name='30天交付周期',
        monthly_consumption_qty=history,
        supplier_lead_time_days=30,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    result_no_lt = engine.compute(item_no_lt)
    result_30d = engine.compute(item_30d_lt)

    # 30天 = 1个月，lead_time_periods = 1
    # σ_eff = σ × sqrt(2) ≈ 1.41σ → 置信区间更宽
    no_lt_width = result_no_lt.confidence_high - result_no_lt.confidence_low
    d30_width = result_30d.confidence_high - result_30d.confidence_low
    assert d30_width > no_lt_width, \
        f"30-day lead time should have wider confidence interval: no_lt_width={no_lt_width}, 30d_width={d30_width}"


def test_low_data_volume_degradation():
    """测试：数据不足（<6个月）时返回降级估算（均值×1.25）并标注 low_confidence=True"""
    policy = PolicyConfig(service_level_target=0.95, safety_stock_method='z-score')
    engine = NewsvendorEngine(policy)

    # 仅 3 个月数据
    history = [100, 110, 95, 0, 0, 0, 0, 0, 0, 0, 0, 0]

    item = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_LOW_DATA',
        item_name='低数据量品规',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    result = engine.compute(item)

    # 3 个月数据，降级：均值 × 1.25
    # 均值 ≈ (100 + 110 + 95) / 3 ≈ 101.67
    # 推荐量 ≈ 101.67 × 1.25 ≈ 127
    expected = (100 + 110 + 95) / 3 * 1.25

    assert result.degradation_note == "low_data_volume", \
        f"Expected degradation='low_data_volume', got '{result.degradation_note}'"
    assert abs(result.recommended_qty - expected) / expected < 0.1, \
        f"Expected ~{expected}, got {result.recommended_qty}"


def test_category_high_value():
    """测试：high_value 耗材 vs normal 耗材，推荐量差异合理性"""
    policy = PolicyConfig(service_level_target=0.95, safety_stock_method='z-score')
    engine = NewsvendorEngine(policy)

    # 使用有方差的实际数据
    history = [90, 95, 100, 105, 110, 98, 102, 97, 103, 99, 101, 95]

    # normal 品规：Cu=5, Co=5 → 服务率=0.5 → z≈0
    item_standard = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_STD',
        item_name='标准品规',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=10.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    # high_value：Cu_mult=10 → Cu=50, Co_mult=2 → Co=10 → 服务率=0.833 → z>0
    item_high_value = ConsumableItem(
        department='test_dept',
        category='high_value',
        item_code='TEST_HV',
        item_name='高值品规',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=100.0,
        stockout_cost_factor=5.0,
        overstock_cost_factor=5.0
    )

    result_std = engine.compute_all([item_standard])[0]
    result_hv = engine.compute_all([item_high_value])[0]

    # high_value 服务率更高 → 安全库存更高 → 推荐量更高
    assert result_hv.recommended_qty > result_std.recommended_qty, \
        f"High value should have higher recommended qty: std={result_std.recommended_qty}, hv={result_hv.recommended_qty}"


def test_invalid_cost_factors_degradation():
    """测试：品类覆盖后 Cu=Co=0 时降级到 service_level=0.95 默认"""
    policy = PolicyConfig(service_level_target=0.95, safety_stock_method='z-score')
    engine = NewsvendorEngine(policy)

    history = [100] * 12

    item = ConsumableItem(
        department='test_dept',
        category='normal',
        item_code='TEST_ZERO_COST',
        item_name='零成本因子品规',
        monthly_consumption_qty=history,
        supplier_lead_time_days=0,
        unit_cost=10.0,
        stockout_cost_factor=0.1,
        overstock_cost_factor=0.1
    )

    # 传入覆盖参数把 Cu/Co 乘以 0
    result = engine.compute(item, category_overrides={'Cu_mult': 0, 'Co_mult': 0})

    assert result.degradation_note == "invalid_cost_factors", \
        f"Expected degradation='invalid_cost_factors', got '{result.degradation_note}'"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])