"""Karma System - Phase B

Provides six-dimensional karma system with panel display and weight linkage.
"""

from .config import (
    SIX_KARMAS,
    KARMA_NAMES,
    KARMA_TO_REALM,
    REALM_NAMES,
    KarmaWeights,
    DEFAULT_WEIGHTS,
    get_karma_display_name,
    get_realm_from_karma,
    get_realm_name,
)
from .panel import (
    KarmaEntry,
    KarmaAnalysis,
    KarmaPanel,
)

__all__ = [
    # Config
    "SIX_KARMAS",
    "KARMA_NAMES",
    "KARMA_TO_REALM",
    "REALM_NAMES",
    "KarmaWeights",
    "DEFAULT_WEIGHTS",
    "get_karma_display_name",
    "get_realm_from_karma",
    "get_realm_name",
    # Panel
    "KarmaEntry",
    "KarmaAnalysis",
    "KarmaPanel",
]
