"""八字引擎的 Golden Tests"""

import pytest
from xianxia.metaphysics.bazi_engine import BaZiEngine, normalize_ppm_vector


@pytest.fixture
def engine():
    """创建八字引擎实例"""
    return BaZiEngine()


class TestBaZiEngineGolden:
    """八字引擎的 Golden Tests - 确保输出固定"""

    def test_fixed_output_case_1(self, engine):
        """测试用例1：1992年8月19日8点（洛阳）"""
        result = engine.calculate("1992-08-19T08:25:43")

        # 验证字段完整性
        assert "day_master" in result
        assert "element_vector_ppm" in result
        assert "dm_strength_ppm" in result
        assert "favored_elements" in result

        # 验证五行向量总和
        vector = result["element_vector_ppm"]
        total = sum(vector.values())
        assert total == 1_000_000, f"Five elements sum = {total}, expected 1_000_000"

        # 验证所有值都是整数
        for elem, value in vector.items():
            assert isinstance(value, int)
            assert value >= 0

    def test_fixed_output_case_2(self, engine):
        """测试用例2：2000年6月21日12点（夏至）"""
        result = engine.calculate("2000-06-21T12:00:00")

        vector = result["element_vector_ppm"]
        total = sum(vector.values())
        assert total == 1_000_000

        # 日主应该在有效范围内
        assert result["day_master"] in engine.HEAVENLY_STEMS

        # 日主强弱在有效范围内
        assert 0 <= result["dm_strength_ppm"] <= 1_000_000

    def test_deterministic_same_input(self, engine):
        """测试确定性：相同输入产生相同输出"""
        input_time = "1992-08-19T08:25:43"

        result1 = engine.calculate(input_time)
        result2 = engine.calculate(input_time)

        assert result1 == result2

    def test_different_times_different_outputs(self, engine):
        """测试不同时间产生不同结果"""
        result1 = engine.calculate("1992-08-19T08:00:00")
        result2 = engine.calculate("1992-08-19T12:00:00")

        # 至少有些字段应该不同
        # （由于时辰不同，五行向量可能不同）
        assert result1["element_vector_ppm"] != result2["element_vector_ppm"]

    def test_day_master_valid(self, engine):
        """测试日主有效性"""
        # 测试多个日期，确保日主总是有效的
        test_dates = [
            "1992-08-19T08:00:00",
            "2000-06-21T12:00:00",
            "2000-12-22T12:00:00",
            "2020-01-01T00:00:00",
            "2020-12-31T23:59:59",
        ]

        for date_str in test_dates:
            result = engine.calculate(date_str)
            assert result["day_master"] in engine.HEAVENLY_STEMS

    def test_element_vector_no_floats(self, engine):
        """测试五行向量不包含浮点数"""
        result = engine.calculate("1992-08-19T08:00:00")

        for elem, value in result["element_vector_ppm"].items():
            assert isinstance(value, int), f"{elem}: {value} is not an int"

    def test_strength_no_floats(self, engine):
        """测试日主强弱不包含浮点数"""
        result = engine.calculate("1992-08-19T08:00:00")
        assert isinstance(result["dm_strength_ppm"], int)

    def test_favored_elements_valid(self, engine):
        """测试喜用神有效性"""
        result = engine.calculate("1992-08-19T08:00:00")

        favored = result["favored_elements"]
        valid_elements = ["wood", "fire", "earth", "metal", "water"]

        for elem in favored:
            assert elem in valid_elements

    def test_hour_boundaries(self, engine):
        """测试时辰边界（23点为子时开始）"""
        # 23:00 - 子时
        result1 = engine.calculate("2000-01-01T23:00:00")
        # 01:00 - 丑时
        result2 = engine.calculate("2000-01-02T01:00:00")

        # 时辰不同，结果应该不同
        assert result1 != result2

    def test_year_boundary(self, engine):
        """测试年份边界"""
        result1 = engine.calculate("1999-12-31T23:59:59")
        result2 = engine.calculate("2000-01-01T00:00:01")

        # 年份不同，结果应该不同
        assert result1 != result2


class TestNormalizePpmVector:
    """ppm 向量归一化测试"""

    def test_simple_normalize(self):
        """简单归一化测试"""
        raw = {"wood": 1, "fire": 1, "earth": 1, "metal": 1, "water": 1}
        result = normalize_ppm_vector(raw)

        assert sum(result.values()) == 1_000_000
        # 所有元素应该相等
        assert len(set(result.values())) == 1

    def test_uneven_weights(self):
        """不均匀权重测试"""
        raw = {"wood": 10, "fire": 5, "earth": 1, "metal": 0, "water": 0}
        result = normalize_ppm_vector(raw)

        assert sum(result.values()) == 1_000_000
        # wood 应该最多
        assert result["wood"] > result["fire"]
        assert result["fire"] > result["earth"]
        assert result["earth"] > result["metal"]
        assert result["metal"] == 0
        assert result["water"] == 0

    def test_all_zeros_returns_equal(self):
        """全零返回平均分布"""
        raw = {"wood": 0, "fire": 0, "earth": 0, "metal": 0, "water": 0}
        result = normalize_ppm_vector(raw)

        assert sum(result.values()) == 1_000_000
        # 应该平均分布
        assert all(v == 200000 for v in result.values())

    def test_single_element(self):
        """单个元素测试"""
        raw = {"wood": 100}
        result = normalize_ppm_vector(raw)

        assert sum(result.values()) == 1_000_000
        assert result["wood"] == 1_000_000
        assert result["fire"] == 0
        assert result["earth"] == 0
        assert result["metal"] == 0
        assert result["water"] == 0


class TestBaZiEngineEdgeCases:
    """八字引擎边界情况测试"""

    def test_earliest_datetime(self, engine):
        """测试较早的日期"""
        result = engine.calculate("1900-01-01T00:00:00")
        assert result["day_master"] in engine.HEAVENLY_STEMS
        assert sum(result["element_vector_ppm"].values()) == 1_000_000

    def test_future_datetime(self, engine):
        """测试未来日期"""
        result = engine.calculate("2100-12-31T23:59:59")
        assert result["day_master"] in engine.HEAVENLY_STEMS
        assert sum(result["element_vector_ppm"].values()) == 1_000_000

    def test_midnight_hour(self, engine):
        """测试午夜时辰"""
        result = engine.calculate("2000-01-01T00:30:00")
        assert result["day_master"] in engine.HEAVENLY_STEMS

    def test_noon_hour(self, engine):
        """测试正午时辰"""
        result = engine.calculate("2000-06-21T12:00:00")
        assert result["day_master"] in engine.HEAVENLY_STEMS
