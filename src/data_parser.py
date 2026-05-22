"""CSV data parser for supply buffer optimizer."""

import csv
from typing import List, Optional
from pathlib import Path

from src.data_models import ConsumableItem, PolicyConfig


class HistoryParser:
    """历史消耗数据解析器 - 解析 history_consumption.csv"""

    def __init__(self):
        self._required_fields = [
            "department",
            "item_code",
            "item_name",
            "supplier_lead_time_days",
            "unit_cost",
            "stockout_cost_factor",
            "overstock_cost_factor",
        ]
        self._monthly_fields = [f"monthly_consumption_qty_{i}" for i in range(1, 13)]

    def read_history_csv(self, path: str) -> List[ConsumableItem]:
        """读取历史消耗 CSV 文件并转换为 ConsumableItem 列表"""
        items = []
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_idx, row in enumerate(reader):
                normalized = self._normalize_fields(row)
                self._validate_row(normalized, row_idx)
                item = self._parse_item(normalized)
                items.append(item)
        return items

    def _normalize_fields(self, row: dict) -> dict:
        """字段名大小写不敏感、去除空格"""
        normalized = {}
        for key, value in row.items():
            normalized_key = key.strip().lower().replace(" ", "_")
            normalized[normalized_key] = value.strip() if value else value
        return normalized

    def _validate_row(self, row: dict, row_idx: int) -> None:
        """检查必要字段非空、数值字段范围"""
        for field in self._required_fields:
            if field not in row or row[field] is None or row[field] == "":
                raise ValueError(f"Row {row_idx + 2}: 缺少必要字段 '{field}'")

    def _parse_item(self, row: dict) -> ConsumableItem:
        """解析行为 ConsumableItem"""
        # 解析月度消耗量
        monthly_qty = []
        for i in range(1, 13):
            field = f"monthly_consumption_qty_{i}"
            if field in row and row[field]:
                monthly_qty.append(float(row[field]))
            else:
                monthly_qty.append(0.0)

        # 解析可选字段默认值
        category = row.get("category", "normal")
        if category not in ["high_value", "low_value", "expiry_sensitive", "normal"]:
            category = "normal"

        return ConsumableItem(
            department=row["department"],
            category=category,
            item_code=row["item_code"],
            item_name=row["item_name"],
            monthly_consumption_qty=monthly_qty,
            supplier_lead_time_days=float(row["supplier_lead_time_days"]),
            unit_cost=float(row["unit_cost"]),
            stockout_cost_factor=float(row["stockout_cost_factor"]),
            overstock_cost_factor=float(row["overstock_cost_factor"]),
        )


class PolicyParser:
    """策略配置解析器 - 解析 policy.csv"""

    def read_policy_csv(self, path: str) -> PolicyConfig:
        """读取策略配置 CSV 文件"""
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        if not rows:
            # 返回默认配置
            return PolicyConfig(
                service_level_target=0.95,
                safety_stock_method="z-score",
            )

        row = rows[0]
        normalized = self._normalize_fields(row)

        # 填充默认值
        service_level = float(normalized.get("service_level_target", 0.95))
        method = normalized.get("safety_stock_method", "z-score")

        # 校验方法值
        if method not in ["z-score", "normal-approx", "simulation"]:
            method = "z-score"

        return PolicyConfig(
            service_level_target=service_level,
            safety_stock_method=method,
        )

    def _normalize_fields(self, row: dict) -> dict:
        """字段名大小写不敏感、去除空格"""
        normalized = {}
        for key, value in row.items():
            normalized_key = key.strip().lower().replace(" ", "_")
            normalized[normalized_key] = value.strip() if value else value
        return normalized