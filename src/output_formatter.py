"""输出格式化模块 - 生成 CSV、对比表、预警列表"""

import csv
from pathlib import Path
from typing import List, Dict, Any

from src.data_models import ConsumableItem, StockRecommendation


class ResultCsvFormatter:
    """推荐结果 CSV 格式化器"""

    def format_recommendations(self, recommendations: List[StockRecommendation]) -> str:
        """将推荐结果列表转换为 CSV 字符串"""
        if not recommendations:
            return "item_code,item_name,recommended_qty,confidence_low,confidence_high,alert_level,degradation_note\n"

        lines = ["item_code,item_name,recommended_qty,confidence_low,confidence_high,alert_level,degradation_note"]
        for rec in recommendations:
            lines.append(
                f"{rec.item_code},{rec.item_name},{rec.recommended_qty},"
                f"{rec.confidence_low},{rec.confidence_high},{rec.alert_level},"
                f"{rec.degradation_note or ''}"
            )
        return "\n".join(lines) + "\n"

    def write_recommendations(self, recommendations: List[StockRecommendation], path: str) -> None:
        """将推荐结果写入文件"""
        content = self.format_recommendations(recommendations)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)


class ComparisonTableFormatter:
    """历史消耗 vs 建议安全库存对比表格式化器"""

    def format_comparison(
        self, items: List[ConsumableItem], recommendations: List[StockRecommendation]
    ) -> str:
        """生成对比 CSV 字符串"""
        # 建立推荐 lookup
        rec_map = {rec.item_code: rec for rec in recommendations}

        if not items:
            return "item_code,item_name,avg_monthly_qty,recommended_qty,diff_pct,alert_level\n"

        lines = ["item_code,item_name,avg_monthly_qty,recommended_qty,diff_pct,alert_level"]
        for item in items:
            rec = rec_map.get(item.item_code)
            if rec is None:
                continue

            # 计算月均消耗
            avg_monthly = sum(item.monthly_consumption_qty) / len(item.monthly_consumption_qty)

            # 计算差异百分比
            if avg_monthly > 0:
                diff_pct = (rec.recommended_qty - avg_monthly) / avg_monthly * 100
            else:
                diff_pct = 0.0

            lines.append(
                f"{item.item_code},{item.item_name},{avg_monthly:.2f},"
                f"{rec.recommended_qty:.2f},{diff_pct:.2f},{rec.alert_level}"
            )
        return "\n".join(lines) + "\n"

    def write_comparison(
        self, items: List[ConsumableItem], recommendations: List[StockRecommendation], path: str
    ) -> None:
        """写入对比文件"""
        content = self.format_comparison(items, recommendations)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)


class AlertListFormatter:
    """超储/缺货预警列表格式化器"""

    def format_alerts(
        self,
        recommendations: List[StockRecommendation],
        overstock_threshold: float = 1.2,
        understock_threshold: float = 0.8,
    ) -> str:
        """生成预警列表 CSV"""
        lines = ["item_code,item_name,alert_level,threshold_used,recommended_qty"]

        for rec in recommendations:
            if rec.alert_level == "overstock":
                threshold_used = f">{overstock_threshold}×"
            elif rec.alert_level == "understock":
                threshold_used = f"<{understock_threshold}×"
            else:
                threshold_used = f"[{understock_threshold}, {overstock_threshold}]×"

            lines.append(
                f"{rec.item_code},{rec.item_name},{rec.alert_level},"
                f"{threshold_used},{rec.recommended_qty:.2f}"
            )

        return "\n".join(lines) + "\n"

    def alert_summary(self, recommendations: List[StockRecommendation]) -> Dict[str, Any]:
        """返回预警汇总统计"""
        overstock = [r for r in recommendations if r.alert_level == "overstock"]
        understock = [r for r in recommendations if r.alert_level == "understock"]
        normal = [r for r in recommendations if r.alert_level == "normal"]

        return {
            "total": len(recommendations),
            "overstock_count": len(overstock),
            "understock_count": len(understock),
            "normal_count": len(normal),
            "overstock_items": [r.item_code for r in overstock],
            "understock_items": [r.item_code for r in understock],
        }

    def write_alerts(
        self,
        recommendations: List[StockRecommendation],
        path: str,
        overstock_threshold: float = 1.2,
        understock_threshold: float = 0.8,
    ) -> None:
        """写入预警列表文件"""
        content = self.format_alerts(recommendations, overstock_threshold, understock_threshold)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)