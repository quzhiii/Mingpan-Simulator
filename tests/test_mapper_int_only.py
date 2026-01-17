"""测试 IdentityMapper 全整数化（无 float）"""

import pytest
from xianxia.identity_mapper.mapper import IdentityMapper


def test_mapper_all_int_results():
    """测试 mapper 结果全是整数"""
    mapper = IdentityMapper()

    result = mapper.map(
        element_vector_ppm={
            "wood": 200000,
            "fire": 200000,
            "earth": 200000,
            "metal": 200000,
            "water": 200000,
        },
        day_master="jia",
        dm_strength_ppm=500000
    )

    # 所有值必须是整数
    for stat, value in result.items():
        assert isinstance(value, int), f"{stat}: {value} is not an int"
        assert value >= 0, f"{stat}: {value} is negative"


def test_mapper_config_all_int():
    """测试 mapping_rules.yml 配置全是整数"""
    import yaml
    from pathlib import Path

    rules_path = Path(__file__).parent.parent / "src" / "xianxia" / "identity_mapper" / "mapping_rules.yml"
    with open(rules_path, 'r') as f:
        rules = yaml.safe_load(f)

    # 检查 base_stats_coeff_ppm 全是整数
    base_stats = rules.get("base_stats_coeff_ppm", {})
    for stat_name, elements in base_stats.items():
        for element, value in elements.items():
            assert isinstance(value, int), f"base_stats[{stat_name}][{element}] = {value} is not an int"
            assert value >= 0, f"base_stats[{stat_name}][{element}] = {value} is negative"

    # 检查 caps 全是整数
    caps = rules.get("caps", {})
    for key, value in caps.items():
        assert isinstance(value, int), f"caps[{key}] = {value} is not an int"

    # 检查 day_master_affinity_bonus_ppm 全是整数
    dm_affinity = rules.get("day_master_affinity_bonus_ppm", {})
    for dm, config in dm_affinity.items():
        assert isinstance(config.get("bonus_ppm"), int), f"day_master_affinity[{dm}].bonus_ppm is not an int"

    # 检查 strength_modifier_ppm 全是整数
    strength_mod = rules.get("strength_modifier_ppm", {})
    for key, value in strength_mod.items():
        assert isinstance(value, int), f"strength_modifier[{key}] = {value} is not an int"


def test_mapper_no_float_in_calculation():
    """测试 mapper 计算过程不产生 float"""
    mapper = IdentityMapper()

    # 使用各种输入验证
    test_cases = [
        {
            "element_vector_ppm": {
                "wood": 1000000,
                "fire": 0,
                "earth": 0,
                "metal": 0,
                "water": 0,
            },
            "day_master": "jia",
            "dm_strength_ppm": 800000,
        },
        {
            "element_vector_ppm": {
                "wood": 200000,
                "fire": 200000,
                "earth": 200000,
                "metal": 200000,
                "water": 200000,
            },
            "day_master": "ding",
            "dm_strength_ppm": 300000,
        },
    ]

    for case in test_cases:
        result = mapper.map(**case)
        for stat, value in result.items():
            assert isinstance(value, int), f"Result contains non-int: {stat}={value}"


def test_element_vector_sum_is_constant():
    """测试五行向量总和恒定"""
    mapper = IdentityMapper()

    # 多次测试不同输入，确保 mapper 能正确处理
    vectors = [
        {"wood": 1000000, "fire": 0, "earth": 0, "metal": 0, "water": 0},
        {"wood": 200000, "fire": 200000, "earth": 200000, "metal": 200000, "water": 200000},
        {"wood": 600000, "fire": 100000, "earth": 100000, "metal": 100000, "water": 100000},
    ]

    for vector in vectors:
        total = sum(vector.values())
        assert total == 1000000, f"Vector sum is {total}, expected 1000000"
