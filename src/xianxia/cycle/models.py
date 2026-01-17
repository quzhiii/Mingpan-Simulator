"""Cycle Models - Phase C

Multi-cycle reincarnation and parallel cultivation tracking.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class CycleTriggerType(str, Enum):
    """Types of triggers that can start a new cycle"""
    DEATH = "death"
    ASCENSION = "ascension"
    KARMA_THRESHOLD = "karma_threshold"
    MILESTONE_REACHED = "milestone_reached"
    MANUAL_CHOICE = "manual_choice"


class CycleStatus(str, Enum):
    """Status of a cultivation cycle"""
    ACTIVE = "active"
    COMPLETED = "completed"
    ABANDONED = "abandoned"
    MERGED = "merged"  # Merged into another timeline


@dataclass
class CycleTrigger:
    """A trigger that can start a new cultivation cycle"""
    trigger_type: CycleTriggerType
    description: str
    min_cycles_required: int = 0  # Minimum cycles before this trigger is available
    karma_requirements: Optional[Dict[str, int]] = None
    realm_requirements: Optional[List[str]] = None
    auto_trigger: bool = False  # If True, automatically starts new cycle


@dataclass
class CycleRecord:
    """A record of one cultivation cycle (one life)"""
    cycle_id: str
    cycle_number: int  # 1, 2, 3, ...
    parent_cycle_id: Optional[str] = None  # For parallel branches
    branch_id: Optional[str] = None  # Timeline branch identifier

    # Birth info
    birth_time: str = ""  # ISO timestamp
    realm: str = "mortal"
    innate_stats: Dict[str, int] = field(default_factory=dict)
    karma_at_birth: Dict[str, int] = field(default_factory=dict)

    # Life events
    death_turn: Optional[int] = None
    death_cause: Optional[str] = None
    max_realm_reached: str = "mortal"
    total_turns: int = 0

    # End state
    karma_at_death: Dict[str, int] = field(default_factory=dict)
    innate_stats_at_death: Dict[str, int] = field(default_factory=dict)
    ending_type: Optional[str] = None

    # Special achievements
    milestones_achieved: List[str] = field(default_factory=list)
    tribulations_survived: int = 0
    choices_made: List[str] = field(default_factory=list)

    # Memory retention
    memory_retention: bool = False
    past_life_memories: List[str] = field(default_factory=list)

    # Status
    status: CycleStatus = CycleStatus.ACTIVE
    completion_time: Optional[str] = None

    def to_summary(self) -> Dict[str, Any]:
        """Get summary of this cycle"""
        return {
            "cycle_number": self.cycle_number,
            "realm": self.realm,
            "max_realm": self.max_realm_reached,
            "turns": self.total_turns,
            "death_cause": self.death_cause,
            "ending": self.ending_type,
            "status": self.status,
            "branch_id": self.branch_id,
        }


@dataclass
class BranchPoint:
    """A point where cultivation branches into parallel paths"""
    branch_id: str
    parent_cycle_id: str
    turn_number: int
    choice_id: str
    description: str
    child_cycles: List[str] = field(default_factory=list)  # cycle_ids
    created_at: str = ""  # ISO timestamp


@dataclass
class CumulativeStats:
    """Stats accumulated across all cycles"""
    total_cycles: int = 0
    total_turns: int = 0
    total_tribulations: int = 0
    highest_reach: str = "mortal"
    total_deaths: int = 0

    # Karma accumulation across cycles
    cumulative_karma: Dict[str, int] = field(default_factory=dict)

    # Innate stat evolution
    stat_trends: Dict[str, List[int]] = field(default_factory=dict)

    # Endings achieved
    endings_seen: List[str] = field(default_factory=list)

    # Parallel branches
    total_branches: int = 0
    active_branches: int = 0


@dataclass
class CycleHistory:
    """Complete history of all cultivation cycles"""
    cycles: Dict[str, CycleRecord] = field(default_factory=dict)
    branch_points: Dict[str, BranchPoint] = field(default_factory=dict)
    current_cycle_id: Optional[str] = None
    main_timeline_id: Optional[str] = None  # The primary timeline
    cumulative: CumulativeStats = field(default_factory=CumulativeStats)

    # Available triggers
    available_triggers: List[CycleTrigger] = field(default_factory=list)

    def get_active_cycle(self) -> Optional[CycleRecord]:
        """Get the currently active cycle"""
        if self.current_cycle_id:
            return self.cycles.get(self.current_cycle_id)
        return None

    def get_cycle_by_number(self, number: int) -> Optional[CycleRecord]:
        """Get a cycle by its number"""
        for cycle in self.cycles.values():
            if cycle.cycle_number == number:
                return cycle
        return None

    def get_all_cycles_in_branch(self, branch_id: str) -> List[CycleRecord]:
        """Get all cycles in a specific branch"""
        return [c for c in self.cycles.values() if c.branch_id == branch_id]

    def get_children_of_cycle(self, cycle_id: str) -> List[CycleRecord]:
        """Get all direct child cycles (parallel branches)"""
        return [
            c for c in self.cycles.values()
            if c.parent_cycle_id == cycle_id
        ]


@dataclass
class NewCycleOptions:
    """Options when starting a new cycle"""
    preserve_memory: bool = False
    inherit_karma: bool = True
    inherit_stats: bool = True
    create_parallel_branch: bool = False
    branch_from_turn: Optional[int] = None
    seed_variation: Optional[int] = None


@dataclass
class CycleStartResult:
    """Result of starting a new cycle"""
    success: bool
    new_cycle_id: Optional[str] = None
    cycle_number: int = 0
    is_parallel: bool = False
    parent_cycle_id: Optional[str] = None
    message: str = ""
