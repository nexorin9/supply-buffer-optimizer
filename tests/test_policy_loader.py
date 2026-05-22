"""Tests for policy_loader module."""

import csv
import tempfile
import os
from pathlib import Path

import pytest

from src.policy_loader import PolicyLoader
from src.data_models import PolicyConfig


class TestPolicyLoader:
    """测试 PolicyLoader 类"""

    def test_load_policy_normal(self):
        """测试正常加载策略配置"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target", "safety_stock_method"])
            writer.writerow(["0.95", "z-score"])
            temp_path = f.name

        try:
            loader = PolicyLoader()
            config = loader.load_policy(temp_path)
            assert config.service_level_target == 0.95
            assert config.safety_stock_method == "z-score"
        finally:
            os.unlink(temp_path)

    def test_load_policy_missing_file(self):
        """测试文件不存在时返回默认配置"""
        loader = PolicyLoader()
        config = loader.load_policy("/nonexistent/path/policy.csv")
        assert config.service_level_target == 0.95
        assert config.safety_stock_method == "z-score"

    def test_load_policy_empty_file(self):
        """测试空文件返回默认配置"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name

        try:
            loader = PolicyLoader()
            config = loader.load_policy(temp_path)
            assert config.service_level_target == 0.95
            assert config.safety_stock_method == "z-score"
        finally:
            os.unlink(temp_path)

    def test_load_policy_custom_defaults(self):
        """测试自定义默认值"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            temp_path = f.name

        try:
            loader = PolicyLoader(default_service_level=0.90, default_method="normal-approx")
            config = loader.load_policy(temp_path)
            assert config.service_level_target == 0.90
            assert config.safety_stock_method == "normal-approx"
        finally:
            os.unlink(temp_path)

    def test_load_policy_case_insensitive(self):
        """测试字段名大小写不敏感"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["Service_Level_Target", "Safety_Stock_Method"])
            writer.writerow(["0.98", "normal-approx"])
            temp_path = f.name

        try:
            loader = PolicyLoader()
            config = loader.load_policy(temp_path)
            assert config.service_level_target == 0.98
            assert config.safety_stock_method == "normal-approx"
        finally:
            os.unlink(temp_path)

    def test_validate_policy_valid(self):
        """测试合法配置校验"""
        loader = PolicyLoader()
        config = PolicyConfig(service_level_target=0.95, safety_stock_method="z-score")
        # 不应抛出异常
        loader.validate_policy(config)

    def test_validate_policy_invalid_service_level_low(self):
        """测试服务水平过低校验 - 通过原始字典绕过 Pydantic 构造"""
        loader = PolicyLoader()
        # 通过 load_policy 测试无效值
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target", "safety_stock_method"])
            writer.writerow(["0.3", "z-score"])  # 无效：低于 0.5
            temp_path = f.name
        try:
            with pytest.raises(ValueError, match="service_level_target 必须在"):
                loader.load_policy(temp_path)
        finally:
            os.unlink(temp_path)

    def test_validate_policy_invalid_service_level_high(self):
        """测试服务水平过高校验"""
        loader = PolicyLoader()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target", "safety_stock_method"])
            writer.writerow(["1.0", "z-score"])  # 无效：高于 0.9999
            temp_path = f.name
        try:
            with pytest.raises(ValueError, match="service_level_target 必须在"):
                loader.load_policy(temp_path)
        finally:
            os.unlink(temp_path)

    def test_validate_policy_invalid_method(self):
        """测试非法方法校验"""
        loader = PolicyLoader()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["service_level_target", "safety_stock_method"])
            writer.writerow(["0.95", "invalid_method"])
            temp_path = f.name
        try:
            with pytest.raises(ValueError, match="safety_stock_method 必须是"):
                loader.load_policy(temp_path)
        finally:
            os.unlink(temp_path)

    def test_load_policy_with_spaces_in_fields(self):
        """测试字段名含空格"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["service level target", "safety stock method"])
            writer.writerow(["0.97", "simulation"])
            temp_path = f.name

        try:
            loader = PolicyLoader()
            config = loader.load_policy(temp_path)
            assert config.service_level_target == 0.97
            assert config.safety_stock_method == "simulation"
        finally:
            os.unlink(temp_path)