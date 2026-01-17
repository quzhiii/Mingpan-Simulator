"""身份映射器 - 五行到游戏属性（全整数 ppm 运算）"""

from pathlib import Path
from typing import Dict, List, Optional
import yaml


class IdentityMapper:
    """
    身份映射器 - Phase 1.5+ 全整数版本

    将命理五行向量映射到游戏属性
    所有计算使用整数 ppm，避免浮点数
    """

    # 基础属性默认值（单位 ppm，1.0 = 1_000_000）
    BASE_STATS_PPM = {
        "constitution": 1_000_000,
        "spirit": 1_000_000,
        "strength": 1_000_000,
        "agility": 1_000_000,
        "perception": 1_000_000,
    }

    def __init__(self, rules_path: Optional[str] = None):
        """
        初始化映射器

        Args:
            rules_path: 映射规则 YAML 文件路径
        """
        if rules_path is None:
            rules_path = Path(__file__).parent / "mapping_rules.yml"

        with open(rules_path, 'r', encoding='utf-8') as f:
            self.rules = yaml.safe_load(f)

        self.base_stats_coeff = self.rules.get("base_stats_coeff_ppm", {})
        self.constraints_rules = self.rules.get("innate_constraints", {})
        self.caps = self.rules.get("caps", {})
        self.dm_affinity = self.rules.get("day_master_affinity_bonus_ppm", {})
        self.strength_mod = self.rules.get("strength_modifier_ppm", {})

    def map(
        self,
        element_vector_ppm: Dict[str, int],
        day_master: str,
        dm_strength_ppm: int
    ) -> Dict[str, int]:
        """
        将五行向量映射到游戏属性（全整数运算）

        Args:
            element_vector_ppm: 五行向量（ppm）
            day_master: 日主
            dm_strength_ppm: 日主强弱（ppm）

        Returns:
            游戏属性字典（所有值为整数 ppm）
        """
        innate_stats = {}

        # 计算每个属性
        for stat_name in self.BASE_STATS_PPM.keys():
            value = self._calculate_stat_int(
                stat_name,
                element_vector_ppm,
                day_master,
                dm_strength_ppm
            )
            innate_stats[stat_name] = value

        return innate_stats

    def _calculate_stat_int(
        self,
        stat_name: str,
        element_vector_ppm: Dict[str, int],
        day_master: str,
        dm_strength_ppm: int
    ) -> int:
        """
        计算单个属性值（全整数运算）

        流程：
        1. 获取基础值（1_000_000 ppm）
        2. 应用五行乘数（整数加权平均）
        3. 应用日主加成（整数 ppm）
        4. 应用强弱修正（整数 ppm）
        5. 应用上下限
        """
        # 1. 获取基础值
        base_value = self.BASE_STATS_PPM[stat_name]

        # 2. 应用五行乘数（整数加权平均）
        element_multiplier = self._calculate_element_multiplier_int(
            stat_name, element_vector_ppm
        )

        # 基础值 × 乘数 / 1_000_000 = 调整后基础值
        adjusted_base = (base_value * element_multiplier) // 1_000_000

        # 3. 应用日主加成
        dm_bonus = self._calculate_day_master_bonus_int(stat_name, day_master)

        # 4. 应用强弱修正
        strength_modifier = self._calculate_strength_modifier_int(
            dm_strength_ppm, stat_name, day_master
        )

        # 综合计算
        value = adjusted_base + dm_bonus + strength_modifier

        # 5. 应用上限（相对于基础值的偏移）
        max_bonus = self.caps.get("max_stat_bonus_ppm", 50000)
        min_penalty = self.caps.get("min_stat_penalty_ppm", -30000)

        # 计算相对于基础值的偏移
        offset = value - base_value
        offset = max(min_penalty, min(max_bonus, offset))

        return base_value + offset

    def _calculate_element_multiplier_int(
        self,
        stat_name: str,
        element_vector_ppm: Dict[str, int]
    ) -> int:
        """
        计算五行乘数（整数 ppm）

        公式：Σ(元素 ppm × 元素系数 ppm) / 总元素 ppm / 1_000_000
        """
        rules = self.base_stats_coeff.get(stat_name, {})

        # 加权求和：Σ(element_ppm × coeff_ppm)
        weighted_sum = 0
        for element, ppm in element_vector_ppm.items():
            coeff_ppm = rules.get(element, 1_000_000)
            weighted_sum += (ppm * coeff_ppm) // 1_000_000

        # 总元素 ppm（应该恒等于 1_000_000）
        total_element_ppm = sum(element_vector_ppm.values())

        # 返回加权平均（作为 ppm 比例）
        # multiplier = weighted_sum / total_element_ppm * 1_000_000
        multiplier = (weighted_sum * 1_000_000) // total_element_ppm if total_element_ppm > 0 else 1_000_000

        return multiplier

    def _calculate_day_master_bonus_int(self, stat_name: str, day_master: str) -> int:
        """
        计算日主加成（整数 ppm）

        根据日主与属性的亲和度给予加成
        """
        # 从配置读取亲和关系
        if day_master in self.dm_affinity:
            affinity = self.dm_affinity[day_master]
            if affinity.get("stat") == stat_name:
                return affinity.get("bonus_ppm", 0)
        return 0

    def _calculate_strength_modifier_int(
        self,
        dm_strength_ppm: int,
        stat_name: str,
        day_master: str
    ) -> int:
        """
        计算强弱修正（整数 ppm）

        身强：属性加成
        身弱：属性惩罚
        """
        strong_threshold = self.strength_mod.get("strong_threshold_ppm", 600_000)
        weak_threshold = self.strength_mod.get("weak_threshold_ppm", 400_000)
        bonus_per_ppm = self.strength_mod.get("strong_bonus_per_ppm", 5)
        penalty_per_ppm = self.strength_mod.get("weak_penalty_per_ppm", 5)
        max_bonus = self.strength_mod.get("max_bonus_ppm", 30_000)
        max_penalty = self.strength_mod.get("max_penalty_ppm", -20_000)

        if dm_strength_ppm > strong_threshold:
            # 身强：加成
            excess = dm_strength_ppm - strong_threshold
            modifier = (excess * bonus_per_ppm) // 1000  # 缩放到合理范围
            return min(max_bonus, modifier)
        elif dm_strength_ppm < weak_threshold:
            # 身弱：惩罚
            deficit = weak_threshold - dm_strength_ppm
            modifier = -((deficit * penalty_per_ppm) // 1000)
            return max(max_penalty, modifier)
        else:
            return 0

    def get_constraints(
        self,
        element_vector_ppm: Dict[str, int],
        dm_strength_ppm: int
    ) -> List[str]:
        """
        获取先天约束列表

        基于最弱的五行元素
        """
        constraints = []

        # 找出最弱的元素
        min_element = min(element_vector_ppm, key=element_vector_ppm.get)
        min_value = element_vector_ppm[min_element]

        # 如果元素过弱（低于平均值的 60%）
        avg_value = 1_000_000 // 5  # 200_000
        if min_value < (avg_value * 3 // 5):  # < 120_000
            weak_key = f"{min_element}_weak"
            if weak_key in self.constraints_rules:
                constraints.extend(self.constraints_rules[weak_key])

        # 身弱特殊约束
        if dm_strength_ppm < 400_000:
            constraints.append("weak_constitution")

        return list(set(constraints))  # 去重
