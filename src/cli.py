"""CLI module - Click-based terminal interface for supply buffer optimizer."""

import os
import sys
from pathlib import Path

import click

from src.data_parser import HistoryParser, PolicyParser
from src.newsvendor import NewsvendorEngine
from src.output_formatter import (
    ResultCsvFormatter,
    ComparisonTableFormatter,
    AlertListFormatter,
)


@click.group()
@click.option(
    "--history-csv",
    type=click.Path(exists=True),
    help="历史消耗 CSV 文件路径",
)
@click.option(
    "--policy-csv",
    type=click.Path(exists=True),
    help="策略配置 CSV 文件路径",
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, writable=True),
    default=".",
    help="输出目录路径",
)
@click.pass_context
def cli(ctx, history_csv, policy_csv, output_dir):
    """医疗物资安全库存优化器 CLI - 基于报童模型计算最优安全库存量"""
    ctx.ensure_object(dict)
    ctx.obj["history_csv"] = history_csv
    ctx.obj["policy_csv"] = policy_csv
    ctx.obj["output_dir"] = output_dir or "."


@cli.command("calculate")
@click.pass_context
def calculate(ctx):
    """读取历史消耗数据，计算推荐安全库存量"""
    history_csv = ctx.obj.get("history_csv")
    policy_csv = ctx.obj.get("policy_csv")
    output_dir = ctx.obj.get("output_dir", ".")

    if not history_csv:
        click.echo("错误：需要 --history-csv 参数", err=True)
        sys.exit(1)
    if not policy_csv:
        click.echo("错误：需要 --policy-csv 参数", err=True)
        sys.exit(1)

    # 解析数据
    history_parser = HistoryParser()
    policy_parser = PolicyParser()

    try:
        items = history_parser.read_history_csv(history_csv)
        policy_config = policy_parser.read_policy_csv(policy_csv)
    except Exception as e:
        click.echo(f"错误：读取数据失败 - {e}", err=True)
        sys.exit(1)

    # 计算推荐
    engine = NewsvendorEngine(policy_config)
    recommendations = engine.compute_all(items)

    # 写入推荐结果 CSV
    result_formatter = ResultCsvFormatter()
    output_path = Path(output_dir) / "recommended_stock.csv"
    result_formatter.write_recommendations(recommendations, str(output_path))
    click.echo(f"推荐结果已写入：{output_path}")

    # 生成对比表
    comparison_formatter = ComparisonTableFormatter()
    comparison_path = Path(output_dir) / "comparison.csv"
    comparison_formatter.write_comparison(items, recommendations, str(comparison_path))
    click.echo(f"对比表已写入：{comparison_path}")


@cli.command("alert")
@click.option(
    "--input-csv",
    type=click.Path(exists=True),
    required=True,
    help="推荐结果 CSV 文件路径",
)
@click.option(
    "--overstock-threshold",
    type=float,
    default=1.2,
    help="超储阈值（推荐量 × 此值）",
)
@click.option(
    "--understock-threshold",
    type=float,
    default=0.8,
    help="缺货阈值（推荐量 × 此值）",
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, writable=True),
    default=".",
    help="输出目录路径",
)
def alert(input_csv, overstock_threshold, understock_threshold, output_dir):
    """基于推荐结果生成预警列表"""
    # 读取推荐结果
    recommendations = []
    with open(input_csv, "r", encoding="utf-8") as f:
        reader = __import__("csv").DictReader(f)
        for row in reader:
            from src.data_models import StockRecommendation

            rec = StockRecommendation(
                item_code=row["item_code"],
                item_name=row["item_name"],
                recommended_qty=float(row["recommended_qty"]),
                confidence_low=float(row["confidence_low"]),
                confidence_high=float(row["confidence_high"]),
                alert_level=row["alert_level"],
                degradation_note=row.get("degradation_note") or None,
            )
            recommendations.append(rec)

    # 生成预警
    alert_formatter = AlertListFormatter()
    summary = alert_formatter.alert_summary(recommendations)

    # 写入预警列表
    output_path = Path(output_dir) / "alert_summary.csv"
    alert_formatter.write_alerts(
        recommendations, str(output_path), overstock_threshold, understock_threshold
    )

    click.echo(f"预警列表已写入：{output_path}")
    click.echo(f"汇总：总品规数={summary['total']}, 超储={summary['overstock_count']}, 缺货={summary['understock_count']}, 正常={summary['normal_count']}")


@cli.command("report")
@click.option(
    "--input-recommended-csv",
    type=click.Path(exists=True),
    required=True,
    help="推荐结果 CSV 文件路径",
)
@click.pass_context
def report(ctx, input_recommended_csv):
    """生成完整分析报告"""
    # 读取推荐结果
    recommendations = []
    with open(input_recommended_csv, "r", encoding="utf-8") as f:
        reader = __import__("csv").DictReader(f)
        for row in reader:
            from src.data_models import StockRecommendation

            rec = StockRecommendation(
                item_code=row["item_code"],
                item_name=row["item_name"],
                recommended_qty=float(row["recommended_qty"]),
                confidence_low=float(row["confidence_low"]),
                confidence_high=float(row["confidence_high"]),
                alert_level=row["alert_level"],
                degradation_note=row.get("degradation_note") or None,
            )
            recommendations.append(rec)

    # 生成报告
    alert_formatter = AlertListFormatter()
    summary = alert_formatter.alert_summary(recommendations)

    # 降级统计
    degradation_count = sum(1 for r in recommendations if r.degradation_note)

    # 最高风险品规
    overstock_items = [r for r in recommendations if r.alert_level == "overstock"]
    understock_items = [r for r in recommendations if r.alert_level == "understock"]

    click.echo("=" * 50)
    click.echo("医疗物资安全库存分析报告")
    click.echo("=" * 50)
    click.echo(f"总品规数：{summary['total']}")
    click.echo(f"超储品规数：{summary['overstock_count']}")
    click.echo(f"缺货品规数：{summary['understock_count']}")
    click.echo(f"正常品规数：{summary['normal_count']}")
    click.echo(f"降级品规数（数据不足/参数异常）：{degradation_count}")

    if overstock_items:
        click.echo("\n超储物料品规：")
        for item in overstock_items[:5]:
            click.echo(f"  - {item.item_code} ({item.item_name}): 推荐 {item.recommended_qty:.0f}")

    if understock_items:
        click.echo("\n缺货物料品规：")
        for item in understock_items[:5]:
            click.echo(f"  - {item.item_code} ({item.item_name}): 推荐 {item.recommended_qty:.0f}")

    click.echo("=" * 50)


if __name__ == "__main__":
    cli(obj={})