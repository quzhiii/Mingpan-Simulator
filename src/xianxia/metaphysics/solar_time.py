"""真太阳时校正 - 离线实现"""

import csv
from datetime import datetime, timedelta
from typing import Optional, Tuple
from pathlib import Path


class CityNotFoundError(Exception):
    """城市未找到异常"""
    pass


class SolarTimeCorrector:
    """
    真太阳时校正器 - 离线实现

    计算公式：
    真太阳时 = 平太阳时 + 均时差 - 经度改正

    约束：运行时禁止联网，所有数据来自本地 CSV
    """

    # 时区中央经度（每15度一个时区）
    TIMEZONE_MERIDIANS = {
        "UTC": 0,
        "UTC+1": 15,
        "UTC+2": 30,
        "UTC+3": 45,
        "UTC+4": 60,
        "UTC+5": 75,
        "UTC+6": 90,
        "UTC+7": 105,
        "UTC+8": 120,  # 中国标准时间
        "UTC+9": 135,
        "UTC+10": 150,
        "UTC+11": 165,
        "UTC+12": 180,
        "UTC-1": -15,
        "UTC-2": -30,
        "UTC-3": -45,
        "UTC-4": -60,
        "UTC-5": -75,
        "UTC-6": -90,
        "UTC-7": -105,
        "UTC-8": -120,
        "UTC-9": -135,
        "UTC-10": -150,
        "UTC-11": -165,
        "UTC-12": -180,
    }

    def __init__(self, cities_csv_path: Optional[str] = None):
        """
        初始化校正器

        Args:
            cities_csv_path: 城市经纬度 CSV 文件路径
        """
        self.cities_csv_path = cities_csv_path
        self._city_cache: dict[str, dict[str, str]] = {}

        # 加载城市数据
        if cities_csv_path:
            self._load_cities(cities_csv_path)

    def _load_cities(self, csv_path: str) -> None:
        """加载城市经纬度数据"""
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row.get('city_name', '')
                    if name:
                        self._city_cache[name.lower()] = row
        except FileNotFoundError:
            # 文件不存在是允许的，后续可以通过 lat/lon 指定
            pass

    def get_city_coords(self, city: str) -> Tuple[float, float]:
        """
        获取城市经纬度

        Returns: (latitude, longitude)
        """
        key = city.lower()
        if key not in self._city_cache:
            raise CityNotFoundError(f"City not found in offline database: {city}")

        row = self._city_cache[key]
        lat = float(row['latitude'])
        lon = float(row['longitude'])
        return lat, lon

    def _get_timezone_meridian(self, tz: str) -> float:
        """
        获取时区中央经度

        支持格式：Asia/Shanghai -> UTC+8
        """
        # 简化版映射常见时区
        tz_to_utc = {
            "Asia/Shanghai": "UTC+8",
            "Asia/Tokyo": "UTC+9",
            "Asia/Seoul": "UTC+9",
            "Australia/Sydney": "UTC+10",
            "Europe/London": "UTC+0",
            "Europe/Paris": "UTC+1",
            "Europe/Berlin": "UTC+1",
            "America/New_York": "UTC-5",
            "America/Los_Angeles": "UTC-8",
            "America/Chicago": "UTC-6",
            "UTC": "UTC+0",
        }

        utc_key = tz_to_utc.get(tz, f"UTC{self._parse_utc_offset_from_tz(tz)}")
        return self.TIMEZONE_MERIDIANS.get(utc_key, 0)

    def _parse_utc_offset_from_tz(self, tz: str) -> str:
        """从时区字符串解析 UTC 偏移（简化版）"""
        # 默认返回 UTC+8（中国）
        return "+8"

    def _calculate_equation_of_time(self, date: datetime) -> float:
        """
        计算均时差（Equation of Time）

        使用简化公式，单位：分钟

        均时差范围约为 -14 到 +16 分钟
        """
        # 一年中的第几天（1-365）
        day_of_year = date.timetuple().tm_yday

        # 简化公式（精度约±1分钟）
        # B = 360 * (N - 81) / 365
        b = 360 * (day_of_year - 81) / 365

        # 转换为弧度
        import math
        b_rad = math.radians(b)

        # 均时差（分钟）
        eot = 9.87 * math.sin(2 * b_rad) - 7.53 * math.cos(b_rad) - 1.5 * math.sin(b_rad)

        return eot

    def _longitude_correction(self, longitude: float, tz_meridian: float) -> float:
        """
        计算经度改正

        公式：(当地经度 - 时区中央经度) × 4 分钟/度

        单位：分钟
        """
        return (longitude - tz_meridian) * 4

    def correct(
        self,
        naive_datetime: str,
        tz: str,
        city: Optional[str] = None,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        audit_info: Optional[dict] = None,
    ) -> Tuple[str, dict]:
        """
        计算真太阳时

        Args:
            naive_datetime: 本地时间（ISO 8601 格式，不含时区）
            tz: 时区（如 Asia/Shanghai）
            city: 城市名称（用于查表）
            latitude: 纬度（可选，直接指定）
            longitude: 经度（可选，直接指定）
            audit_info: 审计信息（用于记录回退策略）

        Returns:
            (真太阳时 ISO 字符串, 审计信息)

        Raises:
            CityNotFoundError: 城市未找到且未提供经纬度
            ValueError: 参数无效
        """
        audit = audit_info or {}

        # 解析输入时间
        try:
            dt = datetime.fromisoformat(naive_datetime)
        except ValueError as e:
            raise ValueError(f"Invalid datetime format: {naive_datetime}") from e

        # 获取经纬度
        lat, lon = None, None
        if city:
            try:
                lat, lon = self.get_city_coords(city)
                audit["city_source"] = "offline_csv"
            except CityNotFoundError:
                audit["city_source"] = "not_found"
                audit["city_fallback"] = "using_coordinates" if (latitude and longitude) else "failed"
                if latitude is not None and longitude is not None:
                    lat, lon = latitude, longitude
                else:
                    raise CityNotFoundError(
                        f"City '{city}' not found and no coordinates provided"
                    )
        elif latitude is not None and longitude is not None:
            lat, lon = latitude, longitude
            audit["city_source"] = "direct_coordinates"
        else:
            raise ValueError("Must provide either city or both latitude/longitude")

        # 获取时区中央经度
        tz_meridian = self._get_timezone_meridian(tz)

        # 计算均时差（分钟）
        eot_minutes = self._calculate_equation_of_time(dt)

        # 计算经度改正（分钟）
        lon_correction_minutes = self._longitude_correction(lon, tz_meridian)

        # 总校正量（分钟）
        total_correction_minutes = eot_minutes - lon_correction_minutes

        # 应用校正
        corrected_dt = dt + timedelta(minutes=total_correction_minutes)

        # 记录审计信息
        audit["latitude"] = lat
        audit["longitude"] = lon
        audit["timezone_meridian"] = tz_meridian
        audit["equation_of_time_minutes"] = round(eot_minutes, 2)
        audit["longitude_correction_minutes"] = round(lon_correction_minutes, 2)
        audit["total_correction_minutes"] = round(total_correction_minutes, 2)

        return corrected_dt.isoformat(), audit


def load_cities_from_csv(csv_path: str) -> dict:
    """
    便捷函数：加载城市数据

    Returns: {city_name: {latitude, longitude, tz, ...}}
    """
    cities = {}
    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get('city_name', '')
                if name:
                    cities[name.lower()] = row
    except FileNotFoundError:
        pass
    return cities
