"""Endings System - Phase B

Provides goals tracking and ending evaluation.
"""

from .config import (
    GoalType,
    EndingType,
    Goal,
    EndingCondition,
    PREDEFINED_GOALS,
    ENDING_CONDITIONS,
    get_ending_description,
    check_ending_conditions,
    calculate_ending_score,
)
from .manager import (
    GameState,
    EndingResult,
    GoalManager,
    EndingManager,
    sync_goals_with_events,
)
from .xianxia_endings import (
    XianxiaEnding,
    XianxiaEndingType,
    XIANXIA_ENDINGS,
    check_xianxia_ending,
    get_ending_description as get_xianxia_ending_description,
    get_ending_name as get_xianxia_ending_name,
)

__all__ = [
    # Config
    "GoalType",
    "EndingType",
    "Goal",
    "EndingCondition",
    "PREDEFINED_GOALS",
    "ENDING_CONDITIONS",
    "get_ending_description",
    "check_ending_conditions",
    "calculate_ending_score",
    # Manager
    "GameState",
    "EndingResult",
    "GoalManager",
    "EndingManager",
    "sync_goals_with_events",
    # Xianxia Endings (M5-4)
    "XianxiaEnding",
    "XianxiaEndingType",
    "XIANXIA_ENDINGS",
    "check_xianxia_ending",
    "get_xianxia_ending_description",
    "get_xianxia_ending_name",
]
