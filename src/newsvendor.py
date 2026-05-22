"""
报童模型核心引擎（Newsvendor Model）
非平凡核心模块：单周期→多周期 lead time→多品类差异化 Cu/Co 参数→置信区间+降级路径
"""

from __future__ import annotations

import math
from typing import Literal, Optional

from .data_models import ConsumableItem, PolicyConfig, StockRecommendation


class NewsvendorEngine:
    """报童模型引擎，支持单周期、多周期 lead time、多品类差异化参数"""

    def __init__(self, policy: PolicyConfig):
        self.policy = policy
        self.service_level = self._compute_service_level()

    def _compute_service_level(self) -> float:
        """计算服务水平（Cu/(Cu+Co)）或使用配置的 service_level_target"""
        # 默认 0.95 服务水平
        return getattr(self.policy, 'service_level_target', 0.95)

    def compute(self, item: ConsumableItem, category_overrides: Optional[dict] = None) -> StockRecommendation:
        """
        计算单个品规的推荐库存量

        Args:
            item: 消耗品规数据
            category_overrides: 品类参数覆盖（如 {'Cu': 10, 'Co': 2}）

        Returns:
            StockRecommendation: 推荐结果含置信区间和告警级别
        """
        history = item.monthly_consumption_qty
        n_months = len([x for x in history if x and x > 0])

        # 数据不足降级
        if n_months < 6:
            mu, sigma = self._compute_mean_sigma(history)
            recommended = mu * 1.25
            confidence_low = recommended * 0.85
            confidence_high = recommended * 1.15
            degradation_note = "low_data_volume"
            return self._build_recommendation(
                item, recommended, confidence_low, confidence_high,
                degradation_note=degradation_note
            )

        mu, sigma = self._compute_mean_sigma(history)

        # 获取 Cu/Co
        Cu = item.stockout_cost_factor
        Co = item.overstock_cost_factor

        if category_overrides:
            Cu_mult = category_overrides.get('Cu_mult', 1)
            Co_mult = category_overrides.get('Co_mult', 1)
            Cu = item.stockout_cost_factor * Cu_mult
            Co = item.overstock_cost_factor * Co_mult
            lead_time_extra = category_overrides.get('lead_time_extra', 0)
        else:
            lead_time_extra = 0

        # 降级：Cu 和 Co 均为 0
        if Cu == 0 and Co == 0:
            degradation_note = "invalid_cost_factors"
            # 使用默认 service_level
            lead_time_periods = self._get_lead_time_periods(item.supplier_lead_time_days)
            recommended = mu + 1.96 * sigma * math.sqrt(lead_time_periods)
            confidence_low = mu * 0.9
            confidence_high = mu * 1.1
            return self._build_recommendation(
                item, recommended, confidence_low, confidence_high,
                degradation_note=degradation_note
            )

        # 计算服务率
        service_level = Cu / (Cu + Co) if (Cu + Co) > 0 else self.service_level

        # 多周期 lead time 计算
        result = self._compute_multi_period(
            mu, sigma, service_level, item.supplier_lead_time_days, lead_time_extra
        )

        return self._build_recommendation(
            item, result['recommended'], result['confidence_low'], result['confidence_high'],
            degradation_note=None
        )

    def _compute_multi_period(
        self,
        mu: float,
        sigma: float,
        service_level: float,
        lead_time_days: int,
        lead_time_extra: float = 0
    ) -> dict:
        """
        多周期 lead time 支持

        Args:
            mu: 需求均值
            sigma: 需求标准差
            service_level: 目标服务水平（Cu/(Cu+Co)）
            lead_time_days: 供应商交付周期（天）
            lead_time_extra: 额外 lead time 周期（如 expiry_sensitive 品类）

        Returns:
            dict: 含 recommended, confidence_low, confidence_high
        """
        # 计算 lead time 周期
        lead_time_periods = self._get_lead_time_periods(lead_time_days)

        # 如果有 expiry_sensitive 品类额外 lead time
        if lead_time_extra > 0:
            lead_time_periods += lead_time_extra

        # 有效标准差（含 lead time）：σ_effective = σ × sqrt(lead_time_periods + 1)
        sigma_effective = sigma * math.sqrt(lead_time_periods + 1) if lead_time_periods >= 0 else sigma

        # z-score 对应服务率
        z_score = self._normal_inverse(service_level)

        # 安全库存：SS = z × σ_effective
        # 注意：σ_effective 已包含 lead_time 放大因子 sqrt(lead_time_periods + 1)
        safety_stock = z_score * sigma_effective

        # 推荐量 = 需求均值 + 安全库存
        recommended = mu + safety_stock

        # 置信区间
        confidence_low = recommended - 1.96 * sigma_effective
        confidence_high = recommended + 1.96 * sigma_effective

        return {
            'recommended': recommended,
            'confidence_low': confidence_low,
            'confidence_high': confidence_high
        }

    def compute_all(self, items: list[ConsumableItem]) -> list[StockRecommendation]:
        """计算所有品规的推荐库存量"""
        results = []
        for item in items:
            category_overrides = self._get_category_overrides(item.category)
            result = self.compute(item, category_overrides)
            results.append(result)
        return results

    def _compute_mean_sigma(self, history: list) -> tuple[float, float]:
        """计算均值和标准差（忽略 None 和 0）"""
        values = [x for x in history if x and x > 0]
        if not values:
            return 0.0, 0.0

        n = len(values)
        mu = sum(values) / n

        if n < 2:
            sigma = 0.0
        else:
            variance = sum((x - mu) ** 2 for x in values) / (n - 1)
            sigma = math.sqrt(variance) if variance > 0 else 0.0

        return mu, sigma

    def _get_lead_time_periods(self, lead_time_days: int) -> float:
        """将供应商交付周期转换为月数（30天=1个月）"""
        if lead_time_days <= 0:
            return 0.0
        return lead_time_days / 30.0

    def _get_category_overrides(self, category: str) -> Optional[dict]:
        """根据品类获取参数覆盖（倍数）"""
        if category == 'high_value':
            return {'Cu_mult': 10, 'Co_mult': 2}
        elif category == 'expiry_sensitive':
            return {'lead_time_extra': 0.5}
        return None

    def _normal_inverse(self, p: float) -> float:
        """标准正态分布逆函数（近似）"""
        # 使用近似公式计算 z-score
        if p <= 0:
            return -3.0
        if p >= 1:
            return 3.0

        # 使用 scipy.stats.norm.ppf 如果可用
        try:
            import scipy.stats as stats
            return stats.norm.ppf(p)
        except Exception:
            # 无 scipy 时的近似（使用 logit 变换 + 牛顿迭代）
            return self._approx_norm_ppf(p)

    def _approx_norm_ppf(self, p: float) -> float:
        """近似标准正态分布逆函数 - 使用查找表 + 线性插值"""
        # 常见服务率对应的 z-score（来自标准正态分布表）
        # 服务率 0.5 -> z=0.00, 0.75->0.67, 0.80->0.84, 0.85->1.04, 0.90->1.28, 0.95->1.65, 0.99->2.33
        z_table = {
            0.50: 0.000, 0.55: 0.125, 0.60: 0.253, 0.65: 0.385,
            0.70: 0.524, 0.75: 0.674, 0.80: 0.842, 0.85: 1.036,
            0.90: 1.282, 0.91: 1.341, 0.92: 1.405, 0.93: 1.476,
            0.94: 1.555, 0.95: 1.645, 0.96: 1.751, 0.97: 1.881,
            0.98: 2.054, 0.99: 2.326, 1.00: 3.000
        }

        if p <= 0:
            return -3.0
        if p >= 1:
            return 3.0

        # 精确匹配
        if p in z_table:
            return z_table[p]

        # 线性插值
        keys = sorted(z_table.keys())
        for i, key in enumerate(keys):
            if p < key:
                if i == 0:
                    return z_table[keys[0]]
                prev_key = keys[i-1]
                next_key = key
                # 线性插值
                ratio = (p - prev_key) / (next_key - prev_key)
                return z_table[prev_key] + ratio * (z_table[next_key] - z_table[prev_key])

        return z_table[max(keys)]

    def _build_recommendation(
        self,
        item: ConsumableItem,
        recommended: float,
        confidence_low: float,
        confidence_high: float,
        degradation_note: Optional[str] = None
    ) -> StockRecommendation:
        """构建推荐结果"""
        # 判断告警级别（基于推荐量与均值的比较，这里用简化逻辑）
        mu = sum(item.monthly_consumption_qty) / len([x for x in item.monthly_consumption_qty if x and x > 0]) if item.monthly_consumption_qty else 0

        if recommended > mu * 1.2:
            alert_level = 'overstock'
        elif recommended < mu * 0.8:
            alert_level = 'understock'
        else:
            alert_level = 'normal'

        low_confidence = degradation_note is not None

        return StockRecommendation(
            item_code=item.item_code,
            item_name=item.item_name,
            recommended_qty=round(recommended, 2),
            confidence_low=round(max(0, confidence_low), 2),
            confidence_high=round(confidence_high, 2),
            alert_level=alert_level,
            degradation_note=degradation_note,
            low_confidence=low_confidence
        )