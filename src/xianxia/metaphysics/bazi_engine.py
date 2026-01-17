"""八字引擎 MVP - 简化但可扩展的实现"""

from datetime import datetime
from typing import Dict, Tuple, Optional
import calendar


class BaZiEngine:
    """
    八字引擎 MVP

    最小实现：
    - 日主判定
    - 五行向量（ppm 单位，总和=1,000,000）
    - 日主强弱判定（简化版）

    约束：
    - 必须确定性（相同输入产生相同输出）
    - 五行向量总和必须恒等于 1_000_000
    - 使用整数 ppm 避免浮点数
    """

    # 天干地支映射
    HEAVENLY_STEMS = ["jia", "yi", "bing", "ding", "wu", "ji", "geng", "xin", "ren", "gui"]
    EARTHLY_BRANCHES = ["zi", "chou", "yin", "mao", "chen", "si", "wu", "wei", "shen", "you", "xu", "hai"]

    # 五行映射
    FIVE_ELEMENTS = {
        # 天干
        "jia": "wood", "yi": "wood",
        "bing": "fire", "ding": "fire",
        "wu": "earth", "ji": "earth",
        "geng": "metal", "xin": "metal",
        "ren": "water", "gui": "water",
        # 地支（简化，取主气）
        "yin": "wood", "mao": "wood",
        "si": "fire", "wu": "fire",
        "chen": "earth", "wei": "earth", "xu": "earth", "chou": "earth",
        "shen": "metal", "you": "metal",
        "hai": "water", "zi": "water",
    }

    # 五行生克关系
    GENERATING_CYCLE = {
        "wood": "fire",    # 木生火
        "fire": "earth",   # 火生土
        "earth": "metal",  # 土生金
        "metal": "water",  # 金生水
        "water": "wood",   # 水生木
    }

    def __init__(self):
        """初始化八字引擎"""
        pass

    def calculate(self, true_solar_time_iso: str) -> Dict:
        """
        计算八字信息

        Args:
            true_solar_time_iso: 真太阳时（ISO 8601 格式）

        Returns:
            {
                "day_master": str,  # 日主（日干）
                "element_vector_ppm": dict,  # 五行向量（ppm）
                "dm_strength_ppm": int,  # 日主强弱（ppm）
                "favored_elements": list[str],  # 喜用神（可选）
            }
        """
        # 解析时间
        dt = datetime.fromisoformat(true_solar_time_iso)

        # 计算日柱
        year, month, day = dt.year, dt.month, dt.day
        day_stem_index = self._calculate_day_stem_index(year, month, day)
        day_master = self.HEAVENLY_STEMS[day_stem_index]

        # 计算五行向量
        element_vector_ppm = self._calculate_element_vector(dt, day_master)

        # 判定日主强弱
        dm_strength_ppm = self._calculate_day_master_strength(dt, day_master, element_vector_ppm)

        # 判定喜用神（简化版）
        favored_elements = self._calculate_favored_elements(day_master, dm_strength_ppm)

        return {
            "day_master": day_master,
            "element_vector_ppm": element_vector_ppm,
            "dm_strength_ppm": dm_strength_ppm,
            "favored_elements": favored_elements,
        }

    def _calculate_day_stem_index(self, year: int, month: int, day: int) -> int:
        """
        计算日干索引（0-9）

        使用简化的计算公式（实际应用中可使用更精确的天文算法）
        """
        # 基准：1900年1月1日为甲辰日，日干为甲（索引0）
        # 计算距离基准的天数
        base_date = datetime(1900, 1, 1)
        target_date = datetime(year, month, day)
        days_diff = (target_date - base_date).days

        # 日干每10天循环一次
        day_stem_index = days_diff % 10
        return day_stem_index

    def _calculate_element_vector(self, dt: datetime, day_master: str) -> Dict[str, int]:
        """
        计算五行向量

        简化算法：
        1. 日干对应的五行占 30%
        2. 月支对应的五行占 25%
        3. 年干对应的五行占 15%
        4. 年支对应的五行占 15%
        5. 日支对应的五行占 10%
        6. 时干对应的五行占 5%
        7. 时支对应的五行占 0%

        总和 = 1,000,000 ppm
        """
        # 获取各柱干支
        year_stem_idx = (dt.year - 4) % 10
        year_branch_idx = (dt.year - 4) % 12
        month_branch_idx = (dt.month - 1) % 12
        day_branch_idx = self._get_day_branch_index(dt.year, dt.month, dt.day)
        hour_stem_idx = self._get_hour_stem_index(dt.hour, year_stem_idx, day_branch_idx)
        hour_branch_idx = dt.hour // 2

        # 获取各干支对应的五行
        day_master_elem = self.FIVE_ELEMENTS[day_master]
        year_stem_elem = self.FIVE_ELEMENTS[self.HEAVENLY_STEMS[year_stem_idx]]
        year_branch_elem = self.FIVE_ELEMENTS[self.EARTHLY_BRANCHES[year_branch_idx]]
        month_branch_elem = self.FIVE_ELEMENTS[self.EARTHLY_BRANCHES[month_branch_idx]]
        day_branch_elem = self.FIVE_ELEMENTS[self.EARTHLY_BRANCHES[day_branch_idx]]
        hour_stem_elem = self.FIVE_ELEMENTS[self.HEAVENLY_STEMS[hour_stem_idx]]
        hour_branch_elem = self.FIVE_ELEMENTS[self.EARTHLY_BRANCHES[hour_branch_idx]]

        # 初始化权重（百分比 * 10000）
        weights = {
            day_master_elem: 300000,    # 日干 30%
            year_stem_elem: 150000,     # 年干 15%
            year_branch_elem: 150000,   # 年支 15%
            month_branch_elem: 250000,  # 月支 25%
            day_branch_elem: 100000,    # 日支 10%
            hour_stem_elem: 50000,      # 时干 5%
            hour_branch_elem: 0,        # 时支 0%（MVP 简化）
        }

        # 尾差修正：确保总和 = 1,000,000
        total = sum(weights.values())
        if total != 1000000:
            # 找到权重的元素进行调整
            max_elem = max(weights, key=weights.get)
            weights[max_elem] += (1000000 - total)

        return {
            "wood": weights.get("wood", 0),
            "fire": weights.get("fire", 0),
            "earth": weights.get("earth", 0),
            "metal": weights.get("metal", 0),
            "water": weights.get("water", 0),
        }

    def _calculate_day_master_strength(
        self,
        dt: datetime,
        day_master: str,
        element_vector: Dict[str, int]
    ) -> int:
        """
        判定日主强弱

        简化算法：
        - 得令（月令相同）：40%
        - 得地（日支同气）：30%
        - 得势（其他干支生扶）：20%
        """
        day_master_elem = self.FIVE_ELEMENTS[day_master]
        month_branch_idx = (dt.month - 1) % 12
        month_branch_elem = self.FIVE_ELEMENTS[self.EARTHLY_BRANCHES[month_branch_idx]]
        day_branch_idx = self._get_day_branch_index(dt.year, dt.month, dt.day)
        day_branch_elem = self.FIVE_ELEMENTS[self.EARTHLY_BRANCHES[day_branch_idx]]

        strength_ppm = 0

        # 得令：月支与日主同五行（40%）
        if month_branch_elem == day_master_elem:
            strength_ppm += 400000

        # 得地：日支与日主同五行（30%）
        if day_branch_elem == day_master_elem:
            strength_ppm += 300000

        # 得势：计算生扶力量（20%）
        # 日主生我的五行（如日主是木，火是生我）
        generated_elem = self.GENERATING_CYCLE.get(day_master_elem)
        if generated_elem:
            # 检查其他位置是否有生扶五行
            if month_branch_elem == generated_elem:
                strength_ppm += 100000
            if day_branch_elem == generated_elem:
                strength_ppm += 100000

        # 基础值（10%）
        strength_ppm += 100000

        # 限制范围 [0, 1_000_000]
        return max(0, min(1000000, strength_ppm))

    def _calculate_favored_elements(self, day_master: str, dm_strength_ppm: int) -> list[str]:
        """
        判定喜用神

        简化算法：
        - 身强：喜克泄（财官食伤）
        - 身弱：喜生扶（印比）
        """
        day_master_elem = self.FIVE_ELEMENTS[day_master]
        favored = []

        # 强弱阈值
        STRENGTH_THRESHOLD = 500000  # ppm

        if dm_strength_ppm > STRENGTH_THRESHOLD:
            # 身强：喜克我者为财，我生者为食伤
            # 找克日主的五行
            for elem, generated_elem in self.GENERATING_CYCLE.items():
                if generated_elem == day_master_elem:
                    favored.append(elem)  # 克我者为财
                    break
            # 食伤
            favored.append(self.GENERATING_CYCLE[day_master_elem])
        else:
            # 身弱：喜同五行（比劫）和生我者（印）
            favored.append(day_master_elem)  # 比劫
            # 找生我者
            for elem, generated_elem in self.GENERATING_CYCLE.items():
                if generated_elem == day_master_elem:
                    pass  # 这个是克我的
                elif elem == day_master_elem:
                    continue
                else:
                    # 检查是否生我
                    if self.GENERATING_CYCLE.get(elem) == day_master_elem:
                        favored.append(elem)

        return favored

    def _get_day_branch_index(self, year: int, month: int, day: int) -> int:
        """计算日支索引（0-11）"""
        base_date = datetime(1900, 1, 1)  # 甲辰日，地支为辰（索引4）
        target_date = datetime(year, month, day)
        days_diff = (target_date - base_date).days
        return (4 + days_diff) % 12

    def _get_hour_stem_index(self, hour: int, year_stem_idx: int, day_branch_idx: int) -> int:
        """
        计算时干索引（0-9）

        公式：时干 = (日干奇偶 × 5 + 时支) % 10
        """
        hour_branch_idx = hour // 2
        day_stem_parity = 1 if (year_stem_idx % 2 == 1) else 0
        return (day_stem_parity * 5 + hour_branch_idx) % 10


def normalize_ppm_vector(raw_weights: Dict[str, float]) -> Dict[str, int]:
    """
    将任意权重归一化为 ppm

    确保总和恒等于 1,000,000
    """
    # 转换为整数 ppm
    total = sum(raw_weights.values())
    if total == 0:
        return {"wood": 200000, "fire": 200000, "earth": 200000, "metal": 200000, "water": 200000}

    ppm_vector = {}
    running_total = 0

    elements = ["wood", "fire", "earth", "metal", "water"]
    for i, elem in enumerate(elements):
        if elem in raw_weights:
            # 计算比例并转换为 ppm
            raw_ppm = int(raw_weights[elem] * 1000000 / total)
            if i == len(elements) - 1:
                # 最后一个元素用剩余值（确保总和=1000000）
                ppm_vector[elem] = 1000000 - running_total
            else:
                ppm_vector[elem] = raw_ppm
                running_total += raw_ppm
        else:
            ppm_vector[elem] = 0

    return ppm_vector
