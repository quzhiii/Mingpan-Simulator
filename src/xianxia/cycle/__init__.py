"""Cycle System - Phase C

Multi-cycle cultivation and parallel timeline management.
Extends the reincarnation system with:
- Multi-cycle tracking
- Parallel cultivation branches
- Cumulative bonuses across lives
- Auto-trigger based on conditions
"""

from .models import (
    CycleTriggerType,
    CycleStatus,
    CycleTrigger,
    CycleRecord,
    BranchPoint,
    CumulativeStats,
    CycleHistory,
    NewCycleOptions,
    CycleStartResult,
)
from .config import (
    DEFAULT_CYCLE_TRIGGERS,
    CYCLE_BONUSES,
    get_cycle_bonuses,
    get_available_triggers,
    should_auto_trigger,
    calculate_stat_bonus,
    get_cycle_progression_summary,
)
from .manager import CycleManager

__all__ = [
    # Models
    "CycleTriggerType",
    "CycleStatus",
    "CycleTrigger",
    "CycleRecord",
    "BranchPoint",
    "CumulativeStats",
    "CycleHistory",
    "NewCycleOptions",
    "CycleStartResult",
    # Config
    "DEFAULT_CYCLE_TRIGGERS",
    "CYCLE_BONUSES",
    "get_cycle_bonuses",
    "get_available_triggers",
    "should_auto_trigger",
    "calculate_stat_bonus",
    "get_cycle_progression_summary",
    # Manager
    "CycleManager",
]
