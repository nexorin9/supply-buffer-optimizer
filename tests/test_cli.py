"""Tests for CLI module."""

import csv
import tempfile
import os
from pathlib import Path

import pytest
from click.testing import CliRunner

from src.cli import cli, calculate, alert, report


class TestCli:
    """测试 CLI 主入口和子命令"""

    def test_cli_help(self):
        """测试 CLI 帮助信息"""
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "医疗物资安全库存优化器" in result.output

    def test_calculate_command_help(self):
        """测试 calculate 子命令帮助"""
        runner = CliRunner()
        result = runner.invoke(cli, ["calculate", "--help"])
        assert result.exit_code == 0

    def test_alert_command_help(self):
        """测试 alert 子命令帮助"""
        runner = CliRunner()
        result = runner.invoke(cli, ["alert", "--help"])
        assert result.exit_code == 0
        assert "--input-csv" in result.output

    def test_report_command_help(self):
        """测试 report 子命令帮助"""
        runner = CliRunner()
        result = runner.invoke(cli, ["report", "--help"])
        assert result.exit_code == 0
        assert "--input-recommended-csv" in result.output


class TestCalculate:
    """测试 calculate 子命令"""

    def _create_sample_csvs(self):
        """创建样例 CSV 文件"""
        # 历史消耗 CSV
        history_content = """department,category,item_code,item_name,monthly_consumption_qty_1,monthly_consumption_qty_2,monthly_consumption_qty_3,monthly_consumption_qty_4,monthly_consumption_qty_5,monthly_consumption_qty_6,monthly_consumption_qty_7,monthly_consumption_qty_8,monthly_consumption_qty_9,monthly_consumption_qty_10,monthly_consumption_qty_11,monthly_consumption_qty_12,supplier_lead_time_days,unit_cost,stockout_cost_factor,overstock_cost_factor
内科,normal,A001,品规A001,100,100,100,100,100,100,100,100,100,100,100,100,14,10,1,1
外科,high_value,A002,品规A002,50,50,50,50,50,50,50,50,50,50,50,50,21,100,1,1
儿科,expiry_sensitive,A003,品规A003,80,80,80,80,80,80,80,80,80,80,80,80,7,5,1,1"""

        # 策略配置 CSV
        policy_content = """service_level_target,safety_stock_method
0.95,z-score"""

        history_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8')
        policy_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8')

        history_file.write(history_content)
        history_file.flush()
        history_path = history_file.name

        policy_file.write(policy_content)
        policy_file.flush()
        policy_path = policy_file.name

        return history_path, policy_path

    def test_calculate_basic(self):
        """测试 calculate 基本功能"""
        runner = CliRunner()
        history_path, policy_path = self._create_sample_csvs()
        output_dir = tempfile.mkdtemp()

        try:
            result = runner.invoke(
                cli,
                [
                    "--history-csv", history_path,
                    "--policy-csv", policy_path,
                    "--output-dir", output_dir,
                    "calculate"
                ]
            )
            assert result.exit_code == 0, result.output

            # 验证输出文件
            recommended_path = Path(output_dir) / "recommended_stock.csv"
            assert recommended_path.exists(), f"文件不存在: {recommended_path}"

            comparison_path = Path(output_dir) / "comparison.csv"
            assert comparison_path.exists(), f"文件不存在: {comparison_path}"
        finally:
            os.unlink(history_path)
            os.unlink(policy_path)

    def test_calculate_missing_history(self):
        """测试缺少历史数据文件"""
        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "--history-csv", "/nonexistent/history.csv",
                "--policy-csv", "/nonexistent/policy.csv",
                "calculate"
            ]
        )
        assert result.exit_code != 0


class TestAlert:
    """测试 alert 子命令"""

    def _create_recommended_csv(self):
        """创建推荐结果 CSV"""
        content = """item_code,item_name,recommended_qty,confidence_low,confidence_high,alert_level,degradation_note
A001,品规A001,100.0,80.0,120.0,normal,
A002,品规A002,150.0,100.0,200.0,overstock,
A003,品规A003,30.0,20.0,40.0,understock,"""

        f = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8')
        f.write(content)
        f.flush()
        return f.name

    def test_alert_basic(self):
        """测试 alert 基本功能"""
        runner = CliRunner()
        csv_path = self._create_recommended_csv()
        output_dir = tempfile.mkdtemp()

        try:
            result = runner.invoke(
                cli,
                [
                    "alert",
                    "--input-csv", csv_path,
                    "--output-dir", output_dir
                ]
            )
            assert result.exit_code == 0, result.output
            assert "超储=1" in result.output or "overstock_count" in result.output.lower()

            alert_path = Path(output_dir) / "alert_summary.csv"
            assert alert_path.exists()
        finally:
            os.unlink(csv_path)

    def test_alert_missing_input(self):
        """测试缺少输入文件"""
        runner = CliRunner()
        result = runner.invoke(cli, ["alert"])
        assert result.exit_code != 0


class TestReport:
    """测试 report 子命令"""

    def _create_recommended_csv(self):
        """创建推荐结果 CSV"""
        content = """item_code,item_name,recommended_qty,confidence_low,confidence_high,alert_level,degradation_note
A001,品规A001,100.0,80.0,120.0,normal,
A002,品规A002,150.0,100.0,200.0,overstock,
A003,品规A003,30.0,20.0,40.0,understock,"""

        f = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8')
        f.write(content)
        f.flush()
        return f.name

    def test_report_basic(self):
        """测试 report 基本功能"""
        runner = CliRunner()
        csv_path = self._create_recommended_csv()

        try:
            result = runner.invoke(
                cli,
                ["report", "--input-recommended-csv", csv_path]
            )
            assert result.exit_code == 0, result.output
            assert "总品规数" in result.output
            assert "超储品规数" in result.output
        finally:
            os.unlink(csv_path)

    def test_report_missing_input(self):
        """测试缺少输入文件"""
        runner = CliRunner()
        result = runner.invoke(cli, ["report"])
        assert result.exit_code != 0