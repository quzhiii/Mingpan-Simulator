"""Tribulation Event Models - Phase C

Data models for tribulation/mortification events that mortals face.
All numeric values use integers (ppm for ratios).
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class TribulationCategory(str, Enum):
    """Categories of tribulation events"""
    PHYSICAL_ILLNESS = "physical_illness"
    FINANCIAL_HARDSHIP = "financial_hardship"
    FAMILY_CRISIS = "family_crisis"
    SOCIAL_CONFLICT = "social_conflict"
    NATURAL_DISASTER = "natural_disaster"


class OutcomeType(str, Enum):
    """Types of tribulation outcomes"""
    STAT_CHANGE = "stat_change"
    STAT_BOOST = "stat_boost"
    KARMA_CHANGE = "karma_change"
    GOLD_LOSS = "gold_loss"
    TIME_COST = "time_cost"
    SOCIAL_STATUS_CHANGE = "social_status_change"
    SOCIAL_DEBT = "social_debt"
    MAX_ESSENCE_REDUCTION = "max_essence_reduction"
    LOCK_FEATURE = "lock_feature"
    UNLOCK_FEATURE = "unlock_feature"
    SPECIAL_REWARD = "special_reward"
    SPECIAL_TITLE = "special_title"
    CLEAR_ACCUSATION = "clear_accusation"
    KARMA_MERIT = "karma_merit"
    REPUTATION = "reputation"


class RewardType(str, Enum):
    """Types of special rewards"""
    KARMA_MERIT = "karma_merit"
    REPUTATION = "reputation"
    HIDDEN_CULTIVATION_OPPORTUNITY = "hidden_cultivation_opportunity"
    SPECIAL_TITLE = "special_title"


@dataclass
class TribulationTrigger:
    """Conditions for triggering a tribulation"""
    turn_min: int = 1
    turn_max: int = 999
    required_realms: List[str] = field(default_factory=lambda: ["mortal"])
    one_time: bool = False
    karma_threshold: Optional[Dict[str, int]] = None  # e.g., {"virtue": 300000}
    random_chance_ppm: int = 0  # 0 = always trigger if conditions met
    stat_requirements: Optional[Dict[str, int]] = None  # Min stats in ppm


@dataclass
class TribulationOutcome:
    """An outcome of a tribulation event"""
    type: OutcomeType
    stat: Optional[str] = None
    amount_ppm: Optional[int] = None
    amount: Optional[int] = None  # Fixed amount (not ppm)
    values: Optional[Dict[str, int]] = None  # For karma changes
    feature: Optional[str] = None
    reward_type: Optional[RewardType] = None
    value: Optional[str] = None  # For rewards like reputation/titles
    time_cost: Optional[int] = None
    requires_item: Optional[str] = None
    min_quantity: Optional[int] = None
    min_gold: Optional[int] = None
    recovery_bonus_ppm: Optional[int] = None


@dataclass
class RecoveryAction:
    """An action to recover from tribulation"""
    id: str
    name: str
    recovery_bonus_ppm: int
    time_cost: int = 0
    requires_item: Optional[str] = None
    requires_realm_min: Optional[str] = None
    cost_gold: Optional[int] = None


@dataclass
class RecoveryInfo:
    """Recovery information for a tribulation"""
    possible: bool
    base_recovery_rate_ppm: int
    recovery_actions: List[RecoveryAction] = field(default_factory=list)


@dataclass
class ResolutionOption:
    """An option for resolving a tribulation"""
    id: str
    name: str
    outcomes: List[TribulationOutcome] = field(default_factory=list)
    requirements: Optional[Dict[str, Any]] = None


@dataclass
class ResolutionInfo:
    """Resolution options for a tribulation"""
    options: List[ResolutionOption] = field(default_factory=list)


@dataclass
class MilestoneReward:
    """A reward for reaching a tribulation milestone"""
    type: OutcomeType
    stat: Optional[str] = None
    amount_ppm: Optional[int] = None
    values: Optional[Dict[str, int]] = None
    feature: Optional[str] = None
    title: Optional[str] = None
    value: Optional[str] = None
    value_ppm: Optional[int] = None


@dataclass
class TribulationMilestone:
    """A milestone for surviving tribulations"""
    id: str
    name: str
    description: str
    required_count: int
    rewards: List[MilestoneReward] = field(default_factory=list)


@dataclass
class TribulationEvent:
    """A tribulation event that can occur to mortals"""
    id: str
    name: str
    category: TribulationCategory
    description: str
    trigger: TribulationTrigger
    outcomes: List[TribulationOutcome] = field(default_factory=list)
    recovery: Optional[RecoveryInfo] = None
    resolution: Optional[ResolutionInfo] = None


@dataclass
class ActiveTribulation:
    """A currently active tribulation"""
    event_id: str
    turn_triggered: int
    outcomes_applied: List[TribulationOutcome] = field(default_factory=list)
    recovery_attempted: bool = False
    resolved: bool = False
    resolution_choice: Optional[str] = None
    recovery_action: Optional[str] = None


@dataclass
class TribulationResult:
    """Result of tribulation processing"""
    event: Optional[TribulationEvent] = None
    triggered: bool = False
    outcomes: List[TribulationOutcome] = field(default_factory=list)
    requires_player_choice: bool = False
    recovery_options: List[RecoveryAction] = field(default_factory=list)
    resolution_options: List[ResolutionOption] = field(default_factory=list)
    milestone_achieved: Optional[TribulationMilestone] = None


@dataclass
class TribulationHistory:
    """History of tribulations experienced"""
    total_tribulations: int = 0
    by_category: Dict[str, int] = field(default_factory=dict)
    survived_count: int = 0
    resolved_count: int = 0
    milestones_achieved: List[str] = field(default_factory=list)
    active_tribulations: List[ActiveTribulation] = field(default_factory=list)
