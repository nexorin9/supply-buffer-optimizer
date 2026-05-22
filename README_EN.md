# Supply Buffer Optimizer

## Project Overview

A newsvendor-model-based medical supply safety stock optimization tool, helping hospital head nurses, procurement departments, and equipment departments automatically calculate recommended safety stock levels based on historical consumption data, and generate overstock/out-of-stock alert lists.

## Core Features

- **Newsvendor Model Engine**: Single period → multi-period lead time → multi-category differentiated Cu/Co parameters → confidence intervals + degradation paths
- **Data Parsing**: Dual-channel CSV reading, field validation, Pydantic data models
- **Flexible Configuration**: Service level α configuration, safety stock method selection (z-score/normal-approx/simulation)
- **Rich Output**: Recommended safety stock levels, confidence intervals, historical comparison tables, overstock/out-of-stock alert lists

## Target Roles

- Head Nurses (before monthly inventory)
- Procurement Department (reviewing requisitions)
- Equipment Department (high-value consumables alerts)

## Installation

```bash
pip install -r requirements.txt
```

## Command Line Usage

### calculate subcommand

Calculate recommended safety stock levels:

```bash
python -m src.cli calculate --history-csv data/sample_history.csv --policy-csv data/sample_policy.csv --output-dir output/
```

Output:
- `recommended_stock.csv` - Recommended safety stock levels
- `comparison.csv` - Historical consumption vs recommendations comparison table

### alert subcommand

Generate alert lists:

```bash
python -m src.cli alert --input-csv output/recommended_stock.csv --output-dir output/
```

Output:
- `alert_summary.csv` - Overstock/out-of-stock alert list

### report subcommand

Generate complete analysis report:

```bash
python -m src.cli report --input-recommended-csv output/recommended_stock.csv
```

## Input CSV Format

### history_consumption.csv

| Field | Description |
|-------|-------------|
| department | Department name |
| category | Item category (high_value/low_value/expiry_sensitive/normal) |
| item_code | Item code |
| item_name | Item name |
| monthly_consumption_qty[1-12] | Monthly consumption for the past 12 months |
| supplier_lead_time_days | Supplier lead time (days) |
| unit_cost | Unit cost |
| stockout_cost_factor | Stockout cost factor (relative value) |
| overstock_cost_factor | Overstock cost factor (relative value) |

### policy.csv

| Field | Description |
|-------|-------------|
| service_level_target | Target service level (0.5-0.9999) |
| safety_stock_method | Safety stock method (z-score/normal-approx/simulation) |

## Output File Description

| File | Description |
|------|-------------|
| recommended_stock.csv | Recommended safety stock levels with confidence intervals and alert levels |
| comparison.csv | Historical average consumption vs recommended quantity comparison table |
| alert_summary.csv | Overstock/out-of-stock graded alert list |

## Demo Path

1. Install dependencies: `pip install -r requirements.txt`
2. Run calculation: `python -m src.cli calculate --history-csv data/sample_history.csv --policy-csv data/sample_policy.csv --output-dir output/`
3. Check output: `ls output/` or `cat output/recommended_stock.csv`

## Tech Stack

Python 3.10+ (scipy, numpy, cvxpy, click, reportlab, pydantic)

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
