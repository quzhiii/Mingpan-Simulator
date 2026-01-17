"""Karma Configuration - Six-dimensional karma system

Phase B - Karma System

Six Karmas (六业):
- anger (嗔): Hell realm (地狱道)
- greed (贪): Hungry ghost realm (饿鬼道)
- ignorance (痴): Animal realm (畜生道)
- jealousy (疑): Asura realm (阿修罗道)
- pride (慢): Heaven realm (天道)
- virtue (善): Human realm (人道)

All values use ppm (parts per million, 1/1000000)
"""

from dataclasses import dataclass
from typing import Dict, Optional


# Six karma dimensions (六业)
SIX_KARMAS = [
    "anger",     # 嗔 - 地狱道
    "greed",     # 贪 - 饿鬼道
    "ignorance", # 痴 - 畜生道
    "jealousy",  # 疑 - 阿修罗道
    "pride",     # 慢 - 天道
    "virtue",    # 善 - 人道
]

# Karma display names (业力显示名称)
KARMA_NAMES = {
    "anger": "Anger (嗔)",
    "greed": "Greed (贪)",
    "ignorance": "Ignorance (痴)",
    "jealousy": "Jealousy (疑)",
    "pride": "Pride (慢)",
    "virtue": "Virtue (善)",
}

# Realm mappings (六道映射)
KARMA_TO_REALM = {
    "anger": "hell",
    "greed": "hungry_ghost",
    "ignorance": "animal",
    "jealousy": "asura",
    "pride": "heaven",
    "virtue": "human",
}

REALM_NAMES = {
    "hell": "Hell Realm (地狱道)",
    "hungry_ghost": "Hungry Ghost Realm (饿鬼道)",
    "animal": "Animal Realm (畜生道)",
    "asura": "Asura Realm (阿修罗道)",
    "heaven": "Heaven Realm (天道)",
    "human": "Human Realm (人道)",
}


@dataclass
class KarmaWeights:
    """业力权重配置 - 业力影响事件触发和选择权重"""
    # Base weight for karma influence on event triggering
    event_trigger_weight_ppm: int = 500000  # 50% influence

    # Weight multiplier for karma requirements in choices
    choice_req_multiplier_ppm: int = 200000  # 20% per karma point

    # Karma decay rate per turn (natural decay)
    karma_decay_per_turn_ppm: int = 100  # 0.01% per turn

    # Karma synergy bonus (positive karma helps other positive karma)
    virtue_synergy_bonus_ppm: int = 50000  # 5% bonus

    # Karma threshold for significant effects
    significant_threshold_ppm: int = 500000  # 50%


# Default karma weights
DEFAULT_WEIGHTS = KarmaWeights()


def get_karma_display_name(karma_type: str) -> str:
    """Get display name for karma type"""
    return KARMA_NAMES.get(karma_type, karma_type)


def get_realm_from_karma(karma_type: str) -> Optional[str]:
    """Get realm associated with karma type"""
    return KARMA_TO_REALM.get(karma_type)


def get_realm_name(realm: str) -> str:
    """Get display name for realm"""
    return REALM_NAMES.get(realm, realm)
