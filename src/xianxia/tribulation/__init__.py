"""Tribulation System - Phase C

Provides tribulation/mortification events that mortals face,
including physical illness, financial hardship, family crises,
social conflicts, and natural disasters.
"""

from .models import (
    TribulationCategory,
    OutcomeType,
    RewardType,
    TribulationTrigger,
    TribulationOutcome,
    RecoveryAction,
    RecoveryInfo,
    ResolutionOption,
    ResolutionInfo,
    MilestoneReward,
    TribulationMilestone,
    TribulationEvent,
    ActiveTribulation,
    TribulationResult,
    TribulationHistory,
)
from .config import (
    CategoryConfig,
    KarmaModifier,
    load_tribulation_config,
    get_tribulation_events,
    get_categories,
    get_karma_modifiers,
    get_milestones,
    get_event_by_id,
    get_events_by_category,
)
from .manager import TribulationManager

__all__ = [
    # Models
    "TribulationCategory",
    "OutcomeType",
    "RewardType",
    "TribulationTrigger",
    "TribulationOutcome",
    "RecoveryAction",
    "RecoveryInfo",
    "ResolutionOption",
    "ResolutionInfo",
    "MilestoneReward",
    "TribulationMilestone",
    "TribulationEvent",
    "ActiveTribulation",
    "TribulationResult",
    "TribulationHistory",
    # Config
    "CategoryConfig",
    "KarmaModifier",
    "load_tribulation_config",
    "get_tribulation_events",
    "get_categories",
    "get_karma_modifiers",
    "get_milestones",
    "get_event_by_id",
    "get_events_by_category",
    # Manager
    "TribulationManager",
]
