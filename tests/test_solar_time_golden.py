"""真太阳时校正的 Golden Tests"""

import json
import pytest
from pathlib import Path
from xianxia.metaphysics.solar_time import SolarTimeCorrector, CityNotFoundError


# 测试数据目录
GOLDEN_DIR = Path(__file__).parent.parent / "tests" / "golden"
CITIES_CSV = Path(__file__).parent.parent / "data" / "cities_latlon.csv"


@pytest.fixture
def corrector():
    """创建校正器实例"""
    return SolarTimeCorrector(str(CITIES_CSV))


class TestSolarTimeGolden:
    """真太阳时校正的 Golden Tests"""

    def test_luoyang_summer_noon(self, corrector):
        """测试洛阳夏季正午"""
        # 1992年8月19日12:00（夏季，正午）
        result, audit = corrector.correct(
            naive_datetime="1992-08-19T12:00:00",
            tz="Asia/Shanghai",
            city="Luoyang"
        )

        # 验证结果存在
        assert result is not None
        assert "T" in result

        # 验证审计信息
        assert audit["city_source"] == "offline_csv"
        assert audit["latitude"] == 34.61968
        assert audit["longitude"] == 112.45404

        # 夏季均时差约为 -5 到 -6 分钟
        # 洛阳经度约112.45°，比中央经度120°西7.55°
        # 经度改正 ≈ -30 分钟
        # 总校正 ≈ -5 - (-30) = +25 分钟
        # 所以真太阳时应比平太阳时晚约25分钟
        assert "total_correction_minutes" in audit

    def test_beijing_winter_solstice(self, corrector):
        """测试北京冬至"""
        result, audit = corrector.correct(
            naive_datetime="1992-12-22T12:00:00",
            tz="Asia/Shanghai",
            city="Beijing"
        )

        assert result is not None
        assert audit["latitude"] == 39.9042
        assert audit["longitude"] == 116.4074

        # 冬至均时差约为 +2 分钟
        # 北京经度约116.4°，比中央经度120°西3.6°
        # 经度改正 ≈ -14.4 分钟
        # 总校正 ≈ +2 - (-14.4) = +16.4 分钟

    def test_direct_coordinates(self, corrector):
        """测试直接指定经纬度（绕过城市查表）"""
        result, audit = corrector.correct(
            naive_datetime="2000-06-21T06:00:00",
            tz="Asia/Shanghai",
            latitude=31.2304,
            longitude=121.4737  # 上海
        )

        assert result is not None
        assert audit["city_source"] == "direct_coordinates"

    def test_city_not_found_with_fallback(self, corrector):
        """测试城市未找到但提供了坐标的情况"""
        result, audit = corrector.correct(
            naive_datetime="2000-01-01T12:00:00",
            tz="Asia/Shanghai",
            city="NonExistentCity",
            latitude=30.0,
            longitude=120.0
        )

        assert result is not None
        assert audit["city_source"] == "not_found"
        assert audit["city_fallback"] == "using_coordinates"

    def test_city_not_found_without_fallback_raises(self, corrector):
        """测试城市未找到且未提供坐标应抛出异常"""
        with pytest.raises(CityNotFoundError):
            corrector.correct(
                naive_datetime="2000-01-01T12:00:00",
                tz="Asia/Shanghai",
                city="NonExistentCity"
            )

    def test_deterministic_results(self, corrector):
        """测试结果确定性（相同输入产生相同输出）"""
        result1, audit1 = corrector.correct(
            naive_datetime="1992-08-19T08:00:00",
            tz="Asia/Shanghai",
            city="Luoyang"
        )

        result2, audit2 = corrector.correct(
            naive_datetime="1992-08-19T08:00:00",
            tz="Asia/Shanghai",
            city="Luoyang"
        )

        assert result1 == result2
        assert audit1 == audit2

    def test_different_locations_different_results(self, corrector):
        """测试不同位置产生不同结果"""
        result_beijing, _ = corrector.correct(
            naive_datetime="2000-06-21T12:00:00",
            tz="Asia/Shanghai",
            city="Beijing"
        )

        result_shanghai, _ = corrector.correct(
            naive_datetime="2000-06-21T12:00:00",
            tz="Asia/Shanghai",
            city="Shanghai"
        )

        # 不同城市经度不同，真太阳时应该不同
        assert result_beijing != result_shanghai

    def test_equation_of_time_seasonal_variation(self, corrector):
        """测试均时差的季节性变化"""
        # 夏至（约6月21日）
        _, audit_summer = corrector.correct(
            naive_datetime="2000-06-21T12:00:00",
            tz="Asia/Shanghai",
            latitude=39.9042,
            longitude=116.4074
        )

        # 冬至（约12月22日）
        _, audit_winter = corrector.correct(
            naive_datetime="2000-12-22T12:00:00",
            tz="Asia/Shanghai",
            latitude=39.9042,
            longitude=116.4074
        )

        # 夏季和冬季的均时差应该不同
        assert audit_summer["equation_of_time_minutes"] != audit_winter["equation_of_time_minutes"]

    def test_invalid_datetime_format_raises(self, corrector):
        """测试无效日期时间格式应抛出异常"""
        with pytest.raises(ValueError):
            corrector.correct(
                naive_datetime="invalid-date",
                tz="Asia/Shanghai",
                city="Beijing"
            )

    def test_missing_city_and_coordinates_raises(self, corrector):
        """测试既没有城市也没有坐标应抛出异常"""
        with pytest.raises(ValueError):
            corrector.correct(
                naive_datetime="2000-01-01T12:00:00",
                tz="Asia/Shanghai"
            )


class TestSolarTimeEdgeCases:
    """真太阳时校正的边界情况测试"""

    def test_zero_longitude_correction(self):
        """测试位于时区中央经度时的经度改正为零"""
        corrector = SolarTimeCorrector(str(CITIES_CSV))

        # 使用中央经度 120°（UTC+8）
        _, audit = corrector.correct(
            naive_datetime="2000-01-01T12:00:00",
            tz="Asia/Shanghai",
            latitude=0,
            longitude=120.0
        )

        # 经度改正应该接近零
        assert abs(audit["longitude_correction_minutes"]) < 0.1

    def test_west_of_meridian_negative_correction(self):
        """测试中央经度以西的经度改正为负"""
        corrector = SolarTimeCorrector(str(CITIES_CSV))

        _, audit = corrector.correct(
            naive_datetime="2000-01-01T12:00:00",
            tz="Asia/Shanghai",
            latitude=0,
            longitude=100.0  # 比中央经度120°西20°
        )

        # (100 - 120) × 4 = -80 分钟
        assert audit["longitude_correction_minutes"] == -80.0

    def test_east_of_meridian_positive_correction(self):
        """测试中央经度以东的经度改正为正"""
        corrector = SolarTimeCorrector(str(CITIES_CSV))

        _, audit = corrector.correct(
            naive_datetime="2000-01-01T12:00:00",
            tz="Asia/Shanghai",
            latitude=0,
            longitude=130.0  # 比中央经度120°东10°
        )

        # (130 - 120) × 4 = 40 分钟
        assert audit["longitude_correction_minutes"] == 40.0
