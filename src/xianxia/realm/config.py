"""Realm Configuration - Cultivation realm system

Phase B - Growth and Breakthrough

Realms (境界):
- mortal: 凡人
- qi_condensation: 炼气期
- foundation_establishment: 筑基期
- core_formation: 结丹期
- nascent_soul: 元婴期

All values use ppm (parts per million, 1/1000000)
"""

from dataclasses import dataclass
from typing import Dict, List, Optional


# Realm hierarchy (境界等级)
REALM_LEVELS = [
    "mortal",                  # 0 - 凡人
    "qi_condensation",         # 1 - 炼气期
    "foundation_establishment", # 2 - 筑基期
    "core_formation",          # 3 - 结丹期
    "nascent_soul",            # 4 - 元婴期
]

# Realm display names (境界名称)
REALM_NAMES = {
    "mortal": "Mortal (凡人)",
    "qi_condensation": "Qi Condensation (炼气期)",
    "foundation_establishment": "Foundation Establishment (筑基期)",
    "core_formation": "Core Formation (结丹期)",
    "nascent_soul": "Nascent Soul (元婴期)",
}

# Realm sub-levels (子境界)
REALM_SUBLEVELS = {
    "mortal": ["none"],
    "qi_condensation": ["early", "middle", "late", "peak"],
    "foundation_establishment": ["early", "middle", "late", "peak"],
    "core_formation": ["early", "middle", "late", "peak"],
    "nascent_soul": ["early", "middle", "late", "peak"],
}


@dataclass
class RealmThresholds:
    """Realm advancement thresholds"""
    # Essence required for breakthrough (in ppm)
    qi_to_foundation_essence_ppm: int = 800000
    foundation_to_core_essence_ppm: int = 1500000
    core_to_nascent_essence_ppm: int = 2500000

    # Success rate modifiers
    base_breakthrough_rate_ppm: int = 500000  # 50% base
    per_sublevel_bonus_ppm: int = 100000      # +10% per sublevel

    # Stat requirements
    foundation_min_constitution_ppm: int = 1100000  # 10% above baseline
    core_min_spirit_ppm: int = 1300000             # 30% above baseline
    nascent_min_perception_ppm: int = 1500000       # 50% above baseline


# Default thresholds
DEFAULT_THRESHOLDS = RealmThresholds()


def get_realm_name(realm: str) -> str:
    """Get display name for realm"""
    return REALM_NAMES.get(realm, realm)


def get_realm_level(realm: str) -> int:
    """Get numeric level for realm"""
    try:
        return REALM_LEVELS.index(realm)
    except ValueError:
        return 0


def get_next_realm(current_realm: str) -> Optional[str]:
    """Get next realm in progression"""
    level = get_realm_level(current_realm)
    if level + 1 < len(REALM_LEVELS):
        return REALM_LEVELS[level + 1]
    return None


def can_advance_to_realm(
    current_realm: str,
    target_realm: str,
    innate_stats: Dict[str, int],
    current_essence: int,
    thresholds: Optional[RealmThresholds] = None
) -> tuple[bool, str]:
    """
    Check if can advance to target realm

    Returns:
        (can_advance, error_message)
    """
    if thresholds is None:
        thresholds = DEFAULT_THRESHOLDS

    current_level = get_realm_level(current_realm)
    target_level = get_realm_level(target_realm)

    if target_level <= current_level:
        return False, "Cannot advance to lower or equal realm"

    if target_level > current_level + 1:
        return False, "Can only advance one realm at a time"

    # Check stat requirements
    if target_realm == "foundation_establishment":
        constitution = innate_stats.get("constitution", 1000000)
        if constitution < thresholds.foundation_min_constitution_ppm:
            return False, f"Requires constitution >= {thresholds.foundation_min_constitution_ppm / 10000:.0f}%"

    elif target_realm == "core_formation":
        spirit = innate_stats.get("spirit", 1000000)
        if spirit < thresholds.core_min_spirit_ppm:
            return False, f"Requires spirit >= {thresholds.core_min_spirit_ppm / 10000:.0f}%"

    elif target_realm == "nascent_soul":
        perception = innate_stats.get("perception", 1000000)
        if perception < thresholds.nascent_min_perception_ppm:
            return False, f"Requires perception >= {thresholds.nascent_min_perception_ppm / 10000:.0f}%"

    return True, ""


def calculate_breakthrough_success_rate(
    current_realm: str,
    sublevel: str,
    essence: int,
    thresholds: Optional[RealmThresholds] = None
) -> int:
    """
    Calculate breakthrough success rate (in ppm)

    Args:
        current_realm: Current realm
        sublevel: Current sublevel (early/middle/late/peak)
        essence: Current essence
        thresholds: Realm thresholds

    Returns:
        Success rate in ppm (0-1000000)
    """
    if thresholds is None:
        thresholds = DEFAULT_THRESHOLDS

    base_rate = thresholds.base_breakthrough_rate_ppm

    # Add sublevel bonus
    sublevel_bonus = 0
    if current_realm == "qi_condensation":
        if sublevel == "middle":
            sublevel_bonus = thresholds.per_sublevel_bonus_ppm
        elif sublevel == "late":
            sublevel_bonus = thresholds.per_sublevel_bonus_ppm * 2
        elif sublevel == "peak":
            sublevel_bonus = thresholds.per_sublevel_bonus_ppm * 3

    # Calculate total rate
    total_rate = base_rate + sublevel_bonus

    # Clamp between 10% and 90%
    return max(100000, min(900000, total_rate))
