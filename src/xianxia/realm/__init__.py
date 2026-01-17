"""Realm System - Phase B

Provides cultivation realm system with advancement and breakthrough mechanics.
"""

from .config import (
    REALM_LEVELS,
    REALM_NAMES,
    REALM_SUBLEVELS,
    RealmThresholds,
    DEFAULT_THRESHOLDS,
    get_realm_name,
    get_realm_level,
    get_next_realm,
    can_advance_to_realm,
    calculate_breakthrough_success_rate,
)
from .manager import (
    CultivationProgress,
    BreakthroughResult,
    RealmManager,
)

__all__ = [
    # Config
    "REALM_LEVELS",
    "REALM_NAMES",
    "REALM_SUBLEVELS",
    "RealmThresholds",
    "DEFAULT_THRESHOLDS",
    "get_realm_name",
    "get_realm_level",
    "get_next_realm",
    "can_advance_to_realm",
    "calculate_breakthrough_success_rate",
    # Manager
    "CultivationProgress",
    "BreakthroughResult",
    "RealmManager",
]
