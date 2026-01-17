"""Reincarnation System - Phase B

Provides death, bardo, and rebirth mechanics with inheritance.
"""

from .config import (
    KARMA_TO_REALM,
    REALM_NAMES,
    INHERITANCE_RATES,
    BardoState,
    DEFAULT_BARDO_DURATION,
    determine_realm_from_karma,
    get_realm_name,
    calculate_inherited_stats,
    get_inheritance_summary,
)
from .manager import (
    DeathContext,
    RebirthResult,
    ReincarnationManager,
)

__all__ = [
    # Config
    "KARMA_TO_REALM",
    "REALM_NAMES",
    "INHERITANCE_RATES",
    "BardoState",
    "DEFAULT_BARDO_DURATION",
    "determine_realm_from_karma",
    "get_realm_name",
    "calculate_inherited_stats",
    "get_inheritance_summary",
    # Manager
    "DeathContext",
    "RebirthResult",
    "ReincarnationManager",
]
