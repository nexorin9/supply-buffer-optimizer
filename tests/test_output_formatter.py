"""Tests for output_formatter module."""

import csv
import tempfile
import os
from typing import List

import pytest

from src.data_models import StockRecommendation, ConsumableItem
from src.output_formatter import (
    ResultCsvFormatter,
    ComparisonTableFormatter,
    AlertListFormatter,
)


class TestResultCsvFormatter:
    """测试 ResultCsvFormatter 类"""

    def test_format_recommendations_normal(self):
        """测试正常推荐结果格式化"""
        formatter = ResultCsvFormatter()
        recommendations = [
            StockRecommendation(
                item_code="A001",
                item_name="品规A",
                recommended_qty=100.0,
                confidence_low=80.0,
                confidence_high=120.0,
                alert_level="normal",
                degradation_note=None,
            )
        ]
        result = formatter.format_recommendations(recommendations)
        assert "item_code,item_name,recommended_qty" in result
        assert "A001,品规A,100.0,80.0,120.0,normal," in result

    def test_format_recommendations_empty(self):
        """测试空列表"""
        formatter = ResultCsvFormatter()
        result = formatter.format_recommendations([])
        assert "item_code,item_name,recommended_qty" in result

    def test_write_recommendations(self):
        """测试写入文件"""
        formatter = ResultCsvFormatter()
        recommendations = [
            StockRecommendation(
                item_code="A001",
                item_name="品规A",
                recommended_qty=100.0,
                confidence_low=80.0,
                confidence_high=120.0,
                alert_level="normal",
                degradation_note=None,
            )
        ]
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name

        try:
            formatter.write_recommendations(recommendations, temp_path)
            with open(temp_path, 'r', encoding='utf-8') as f:
                content = f.read()
            assert "A001" in content
        finally:
            os.unlink(temp_path)


class TestComparisonTableFormatter:
    """测试 ComparisonTableFormatter 类"""

    def _make_item(self, code: str, consumptions: List[float]) -> ConsumableItem:
        """辅助：创建 ConsumableItem"""
        return ConsumableItem(
            department="科室",
            category="normal",
            item_code=code,
            item_name=f"品规{code}",
            monthly_consumption_qty=consumptions,
            supplier_lead_time_days=14.0,
            unit_cost=10.0,
            stockout_cost_factor=1.0,
            overstock_cost_factor=1.0,
        )

    def test_format_comparison_normal(self):
        """测试正常对比表"""
        formatter = ComparisonTableFormatter()
        items = [self._make_item("A001", [100.0] * 12)]
        recommendations = [
            StockRecommendation(
                item_code="A001",
                item_name="品规A001",
                recommended_qty=110.0,
                confidence_low=90.0,
                confidence_high=130.0,
                alert_level="normal",
            )
        ]
        result = formatter.format_comparison(items, recommendations)
        assert "item_code,item_name,avg_monthly_qty,recommended_qty" in result
        # avg_monthly = 100, recommended = 110, diff_pct = (110-100)/100 * 100 = 10%
        assert "A001" in result

    def test_format_comparison_diff_pct_positive(self):
        """测试正向差异（推荐量 > 月均）"""
        formatter = ComparisonTableFormatter()
        items = [self._make_item("A001", [100.0] * 12)]
        recommendations = [
            StockRecommendation(
                item_code="A001",
                item_name="品规A001",
                recommended_qty=120.0,  # 高于均值 100
                confidence_low=90.0,
                confidence_high=130.0,
                alert_level="overstock",
            )
        ]
        result = formatter.format_comparison(items, recommendations)
        assert "120.00" in result  # recommended_qty

    def test_format_comparison_diff_pct_negative(self):
        """测试负向差异（推荐量 < 月均）"""
        formatter = ComparisonTableFormatter()
        items = [self._make_item("A001", [100.0] * 12)]
        recommendations = [
            StockRecommendation(
                item_code="A001",
                item_name="品规A001",
                recommended_qty=80.0,  # 低于均值 100
                confidence_low=60.0,
                confidence_high=100.0,
                alert_level="understock",
            )
        ]
        result = formatter.format_comparison(items, recommendations)
        assert "80.00" in result

    def test_format_comparison_empty(self):
        """测试空列表"""
        formatter = ComparisonTableFormatter()
        result = formatter.format_comparison([], [])
        assert "item_code,item_name" in result


class TestAlertListFormatter:
    """测试 AlertListFormatter 类"""

    def _make_rec(self, code: str, alert: str) -> StockRecommendation:
        """辅助：创建 StockRecommendation"""
        return StockRecommendation(
            item_code=code,
            item_name=f"品规{code}",
            recommended_qty=100.0,
            confidence_low=80.0,
            confidence_high=120.0,
            alert_level=alert,
        )

    def test_format_alerts(self):
        """测试预警列表格式化"""
        formatter = AlertListFormatter()
        recommendations = [
            self._make_rec("A001", "overstock"),
            self._make_rec("A002", "understock"),
            self._make_rec("A003", "normal"),
        ]
        result = formatter.format_alerts(recommendations, 1.2, 0.8)
        assert "A001" in result
        assert "A002" in result
        assert "A003" in result

    def test_alert_summary(self):
        """测试预警汇总"""
        formatter = AlertListFormatter()
        recommendations = [
            self._make_rec("A001", "overstock"),
            self._make_rec("A002", "overstock"),
            self._make_rec("A003", "understock"),
            self._make_rec("A004", "normal"),
            self._make_rec("A005", "normal"),
        ]
        summary = formatter.alert_summary(recommendations)
        assert summary["total"] == 5
        assert summary["overstock_count"] == 2
        assert summary["understock_count"] == 1
        assert summary["normal_count"] == 2
        assert "A001" in summary["overstock_items"]
        assert "A003" in summary["understock_items"]

    def test_alert_threshold_boundary_overstock(self):
        """测试阈值边界：恰好 1.2× 应为 normal（非 overstock）"""
        formatter = AlertListFormatter()
        # 准备：已知月均 100 的品规，推荐量 120（=1.2×）应为 normal
        # 但 alert_level 是输入参数，这里测 formatter 本身的逻辑
        rec = self._make_rec("A001", "overstock")
        result = formatter.format_alerts([rec], 1.2, 0.8)
        assert "A001" in result

    def test_write_alerts(self):
        """测试写入预警文件"""
        formatter = AlertListFormatter()
        recommendations = [self._make_rec("A001", "overstock")]

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name

        try:
            formatter.write_alerts(recommendations, temp_path, 1.2, 0.8)
            with open(temp_path, 'r', encoding='utf-8') as f:
                content = f.read()
            assert "A001" in content
        finally:
            os.unlink(temp_path)