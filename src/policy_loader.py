"""配置加载模块 - policy.csv 读取并转换为 PolicyConfig"""

import csv
from pathlib import Path
from typing import Optional

from src.data_models import PolicyConfig


class PolicyLoader:
    """策略配置加载器 - 读取 policy.csv 并验证"""

    def __init__(self, default_service_level: float = 0.95, default_method: str = "z-score"):
        self.default_service_level = default_service_level
        self.default_method = default_method

    def load_policy(self, path: str) -> PolicyConfig:
        """读取 CSV 并返回 PolicyConfig，自动填充默认值"""
        csv_path = Path(path)
        if not csv_path.exists():
            # 返回默认配置
            return PolicyConfig(
                service_level_target=self.default_service_level,
                safety_stock_method=self.default_method,
            )

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        if not rows:
            return PolicyConfig(
                service_level_target=self.default_service_level,
                safety_stock_method=self.default_method,
            )

        row = self._normalize_fields(rows[0])

        # 解析并填充默认值
        service_level = self._parse_service_level(row.get("service_level_target"))
        method = self._parse_method(row.get("safety_stock_method"))

        # 验证后在创建模型，确保错误信息统一
        if not (0.5 <= service_level <= 0.9999):
            raise ValueError(
                f"service_level_target 必须在 [0.5, 0.9999] 范围内，当前值: {service_level}"
            )
        if method not in ["z-score", "normal-approx", "simulation"]:
            raise ValueError(
                f"safety_stock_method 必须是 'z-score', 'normal-approx' 或 'simulation'，当前值: {method}"
            )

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

    def _parse_service_level(self, value: Optional[str]) -> float:
        """解析服务水平，默认 0.95"""
        if value is None or value == "":
            return self.default_service_level
        try:
            return float(value)
        except ValueError:
            return self.default_service_level

    def _parse_method(self, value: Optional[str]) -> str:
        """解析安全库存方法，默认 z-score；无效值原样返回由上层验证"""
        if value is None or value == "":
            return self.default_method
        value = value.strip().lower()
        if value in ["z-score", "normal-approx", "simulation"]:
            return value
        # 无效值原样返回，由 load_policy 的验证逻辑捕获
        return value

    def validate_policy(self, config: PolicyConfig) -> None:
        """验证配置合法性：service_level ∈ [0.5, 0.9999]，method ∈ 允许值"""
        if not (0.5 <= config.service_level_target <= 0.9999):
            raise ValueError(
                f"service_level_target 必须在 [0.5, 0.9999] 范围内，当前值: {config.service_level_target}"
            )
        if config.safety_stock_method not in ["z-score", "normal-approx", "simulation"]:
            raise ValueError(
                f"safety_stock_method 必须是 'z-score', 'normal-approx' 或 'simulation'，当前值: {config.safety_stock_method}"
            )