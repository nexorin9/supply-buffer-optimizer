# 物资安全库存优化器 (Supply Buffer Optimizer)

## 项目简介

基于报童模型的医疗物资安全库存优化工具，帮助医院护士长、采购科、设备科根据历史消耗数据自动计算推荐安全库存量，并生成超储/缺货预警列表。

## 核心功能

- **报童模型引擎**：单周期→多周期 lead time→多品类差异化 Cu/Co 参数→置信区间+降级路径
- **数据解析**：CSV 双通道读取、字段校验、Pydantic 数据模型
- **配置灵活**：支持服务水平α配置、安全库存方法（z-score/normal-approx/simulation）选择
- **输出丰富**：推荐安全库存量、置信区间、历史对比表、超储/缺货预警列表

## 目标岗位

- 护士长（每月盘点前）
- 物资采购科（审核申请）
- 设备科（高值耗材预警）

## 安装

```bash
pip install -r requirements.txt
```

## 命令行用法

### calculate 子命令

计算推荐安全库存量：

```bash
python -m src.cli calculate --history-csv data/sample_history.csv --policy-csv data/sample_policy.csv --output-dir output/
```

输出：
- `recommended_stock.csv` - 推荐安全库存量
- `comparison.csv` - 历史消耗 vs 建议对比表

### alert 子命令

生成预警列表：

```bash
python -m src.cli alert --input-csv output/recommended_stock.csv --output-dir output/
```

输出：
- `alert_summary.csv` - 超储/缺货预警列表

### report 子命令

生成完整分析报告：

```bash
python -m src.cli report --input-recommended-csv output/recommended_stock.csv
```

## 输入 CSV 格式

### history_consumption.csv

| 字段 | 说明 |
|------|------|
| department | 科室名称 |
| category | 品规类别（high_value/low_value/expiry_sensitive/normal） |
| item_code | 品规编码 |
| item_name | 品规名称 |
| monthly_consumption_qty[1-12] | 过去12个月的月度消耗量 |
| supplier_lead_time_days | 供应商交付周期（天） |
| unit_cost | 单位成本 |
| stockout_cost_factor | 缺货成本因子（相对值） |
| overstock_cost_factor | 过剩成本因子（相对值） |

### policy.csv

| 字段 | 说明 |
|------|------|
| service_level_target | 目标服务水平（0.5-0.9999） |
| safety_stock_method | 安全库存方法（z-score/normal-approx/simulation） |

## 输出文件说明

| 文件 | 说明 |
|------|------|
| recommended_stock.csv | 推荐安全库存量，含置信区间和预警等级 |
| comparison.csv | 历史平均消耗量 vs 推荐量对比表 |
| alert_summary.csv | 超储/缺货分级预警列表 |

## 演示路径

1. 安装依赖：`pip install -r requirements.txt`
2. 运行计算：`python -m src.cli calculate --history-csv data/sample_history.csv --policy-csv data/sample_policy.csv --output-dir output/`
3. 检查输出：`ls output/` 或 `cat output/recommended_stock.csv`

## 技术栈

Python 3.10+ (scipy, numpy, cvxpy, click, reportlab, pydantic)

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |