"""Tests for CSV data parser."""

import csv
import tempfile
import os
import pytest
from src.data_parser import HistoryParser, PolicyParser
from src.data_models import ConsumableItem, PolicyConfig


class TestHistoryParser:
    """测试 HistoryParser 类"""

    def test_normal_parsing(self):
        """测试正常解析"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "department", "category", "item_code", "item_name",
                "monthly_consumption_qty_1", "monthly_consumption_qty_2",
                "monthly_consumption_qty_3", "monthly_consumption_qty_4",
                "monthly_consumption_qty_5", "monthly_consumption_qty_6",
                "monthly_consumption_qty_7", "monthly_consumption_qty_8",
                "monthly_consumption_qty_9", "monthly_consumption_qty_10",
                "monthly_consumption_qty_11", "monthly_consumption_qty_12",
                "supplier_lead_time_days", "unit_cost", "stockout_cost_factor", "overstock_cost_factor"
            ])
            writer.writerow([
                "手术室", "high_value", "SUT001", "可吸收缝线",
                "100", "110", "95", "105", "120", "115", "108", "112", "118", "105", "98", "102",
                "14", "25.5", "5.0", "2.0"
            ])
            f.flush()
            temp_path = f.name

        try:
            parser = HistoryParser()
            items = parser.read_history_csv(temp_path)
            assert len(items) == 1
            assert items[0].item_code == "SUT001"
            assert items[0].department == "手术室"
            assert items[0].category == "high_value"
            assert items[0].monthly_consumption_qty[0] == 100.0
            assert items[0].supplier_lead_time_days == 14.0
            assert items[0].unit_cost == 25.5
        finally:
            os.unlink(temp_path)

    def test_case_insensitive_field_names(self):
        """测试字段名大小写不敏感"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Department", "Category", "ITEM_CODE", "Item_Name",
                "Monthly_Consumption_Qty_1", "Monthly_Consumption_Qty_2",
                "Monthly_Consumption_Qty_3", "Monthly_Consumption_Qty_4",
                "Monthly_Consumption_Qty_5", "Monthly_Consumption_Qty_6",
                "Monthly_Consumption_Qty_7", "Monthly_Consumption_Qty_8",
                "Monthly_Consumption_Qty_9", "Monthly_Consumption_Qty_10",
                "Monthly_Consumption_Qty_11", "Monthly_Consumption_Qty_12",
                "Supplier_Lead_Time_Days", "Unit_Cost", "Stockout_Cost_Factor", "Overstock_Cost_Factor"
            ])
            writer.writerow([
                "手术室", "normal", "SUT002", "纱布",
                "200", "210", "195", "205", "220", "215", "208", "212", "218", "205", "198", "202",
                "7", "5.0", "3.0", "1.5"
            ])
            f.flush()
            temp_path = f.name

        try:
            parser = HistoryParser()
            items = parser.read_history_csv(temp_path)
            assert len(items) == 1
            assert items[0].item_code == "SUT002"
        finally:
            os.unlink(temp_path)

    def test_missing_optional_field_uses_default(self):
        """测试缺失可选字段时使用默认值"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "department", "category", "item_code", "item_name",
                "monthly_consumption_qty_1", "monthly_consumption_qty_2",
                "monthly_consumption_qty_3", "monthly_consumption_qty_4",
                "monthly_consumption_qty_5", "monthly_consumption_qty_6",
                "monthly_consumption_qty_7", "monthly_consumption_qty_8",
                "monthly_consumption_qty_9", "monthly_consumption_qty_10",
                "monthly_consumption_qty_11", "monthly_consumption_qty_12",
                "supplier_lead_time_days", "unit_cost", "stockout_cost_factor", "overstock_cost_factor"
            ])
            # 故意不提供 category
            writer.writerow([
                "手术室", "", "SUT003", "棉签",
                "50", "55", "45", "52", "60", "58", "48", "56", "62", "54", "46", "50",
                "3", "0.5", "2.0", "1.0"
            ])
            f.flush()
            temp_path = f.name

        try:
            parser = HistoryParser()
            items = parser.read_history_csv(temp_path)
            assert len(items) == 1
            assert items[0].category == "normal"  # 默认值
        finally:
            os.unlink(temp_path)

    def test_missing_required_field_raises(self):
        """测试缺失必要字段时抛出异常"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "item_code", "item_name",  # 缺少 department（必要字段）
                "monthly_consumption_qty_1", "monthly_consumption_qty_2",
                "monthly_consumption_qty_3", "monthly_consumption_qty_4",
                "monthly_consumption_qty_5", "monthly_consumption_qty_6",
                "monthly_consumption_qty_7", "monthly_consumption_qty_8",
                "monthly_consumption_qty_9", "monthly_consumption_qty_10",
                "monthly_consumption_qty_11", "monthly_consumption_qty_12",
                "supplier_lead_time_days", "unit_cost", "stockout_cost_factor", "overstock_cost_factor"
            ])
            writer.writerow([
                "SUT004", "棉球",  # 无 department
                "30", "35", "28", "33", "40", "38", "26", "36", "42", "34", "28", "32",
                "2", "0.3", "2.0", "1.0"
            ])
            f.flush()
            temp_path = f.name

        try:
            parser = HistoryParser()
            with pytest.raises(ValueError) as exc_info:
                parser.read_history_csv(temp_path)
            assert "缺少必要字段" in str(exc_info.value)
        finally:
            os.unlink(temp_path)


class TestPolicyParser:
    """测试 PolicyParser 类"""

    def test_normal_loading(self):
        """测试正常加载"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target", "safety_stock_method"])
            writer.writerow(["0.95", "normal-approx"])
            f.flush()
            temp_path = f.name

        try:
            parser = PolicyParser()
            policy = parser.read_policy_csv(temp_path)
            assert policy.service_level_target == 0.95
            assert policy.safety_stock_method == "normal-approx"
        finally:
            os.unlink(temp_path)

    def test_missing_field_uses_default(self):
        """测试缺失字段时使用默认值"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target"])  # 缺少 method
            writer.writerow(["0.90"])
            f.flush()
            temp_path = f.name

        try:
            parser = PolicyParser()
            policy = parser.read_policy_csv(temp_path)
            assert policy.service_level_target == 0.90
            assert policy.safety_stock_method == "z-score"  # 默认值
        finally:
            os.unlink(temp_path)

    def test_invalid_method_uses_default(self):
        """测试无效方法时使用默认值"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target", "safety_stock_method"])
            writer.writerow(["0.92", "invalid_method"])
            f.flush()
            temp_path = f.name

        try:
            parser = PolicyParser()
            policy = parser.read_policy_csv(temp_path)
            assert policy.service_level_target == 0.92
            assert policy.safety_stock_method == "z-score"  # 默认值
        finally:
            os.unlink(temp_path)

    def test_empty_file_returns_default(self):
        """测试空文件返回默认配置"""
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".csv", encoding="utf-8") as f:
            pass  # 写入空文件
            f.flush()
            temp_path = f.name

        try:
            parser = PolicyParser()
            policy = parser.read_policy_csv(temp_path)
            assert policy.service_level_target == 0.95
            assert policy.safety_stock_method == "z-score"
        finally:
            os.unlink(temp_path)