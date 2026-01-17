"""Cycle Manager - Phase C

Manages multi-cycle cultivation and parallel timelines.
"""

import random
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import replace
from datetime import datetime

from .models import (
    CycleRecord,
    CycleStatus,
    BranchPoint,
    CycleHistory,
    CumulativeStats,
    NewCycleOptions,
    CycleStartResult,
    CycleTrigger,
    CycleTriggerType,
)
from .config import (
    get_available_triggers,
    should_auto_trigger,
    calculate_stat_bonus,
    get_cycle_bonuses,
    get_cycle_progression_summary,
    DEFAULT_CYCLE_TRIGGERS,
)


class CycleManager:
    """
    Manages multi-cycle cultivation and parallel timelines.

    Features:
    - Track multiple cultivation cycles
    - Handle parallel branches
    - Calculate cumulative bonuses
    - Auto-trigger reincarnation based on conditions
    """

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize Cycle Manager.

        Args:
            seed: Random seed for deterministic behavior
        """
        self._rng = random.Random(seed)
        self._history = CycleHistory()
        self._current_turn = 0

        # Initialize with first cycle
        self._initialize_first_cycle()

    def _initialize_first_cycle(self) -> None:
        """Initialize the first cultivation cycle"""
        cycle_id = self._generate_cycle_id(1, None)

        first_cycle = CycleRecord(
            cycle_id=cycle_id,
            cycle_number=1,
            birth_time=datetime.now().isoformat(),
            status=CycleStatus.ACTIVE,
        )

        self._history.cycles[cycle_id] = first_cycle
        self._history.current_cycle_id = cycle_id
        self._history.main_timeline_id = cycle_id
        self._history.cumulative.total_cycles = 1

    @property
    def history(self) -> CycleHistory:
        """Get cycle history"""
        return self._history

    @property
    def current_cycle(self) -> Optional[CycleRecord]:
        """Get current active cycle"""
        return self._history.get_active_cycle()

    @property
    def current_cycle_number(self) -> int:
        """Get current cycle number"""
        cycle = self.current_cycle
        return cycle.cycle_number if cycle else 1

    def _generate_cycle_id(
        self,
        cycle_number: int,
        parent_id: Optional[str]
    ) -> str:
        """Generate unique cycle ID"""
        timestamp = datetime.now().isoformat()
        data = f"{cycle_number}_{parent_id}_{timestamp}"
        hash_obj = hashlib.blake2b(data.encode("utf-8"), digest_size=16)
        return hash_obj.hexdigest()

    def _generate_branch_id(self) -> str:
        """Generate unique branch ID"""
        existing_branches = set(c.branch_id for c in self._history.cycles.values() if c.branch_id)
        counter = len(existing_branches)
        while True:
            branch_id = f"branch_{counter}"
            if branch_id not in existing_branches:
                return branch_id
            counter += 1

    def update_current_turn(self, turn: int) -> None:
        """Update current turn number"""
        self._current_turn = turn
        if self.current_cycle:
            self.current_cycle.total_turns = turn

    def update_cycle_progress(
        self,
        realm: str,
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int],
        tribulation_count: int = 0
    ) -> None:
        """
        Update progress of current cycle.

        Args:
            realm: Current realm
            karma_vector: Current karma values
            innate_stats: Current innate stats
            tribulation_count: Number of tribulations survived
        """
        cycle = self.current_cycle
        if not cycle:
            return

        cycle.realm = realm

        # Update max realm reached
        realm_levels = ["mortal", "qi_condensation", "foundation_establishment",
                       "core_formation", "nascent_soul"]
        try:
            current_idx = realm_levels.index(realm)
            max_idx = realm_levels.index(cycle.max_realm_reached)
            if current_idx > max_idx:
                cycle.max_realm_reached = realm
        except ValueError:
            pass

        # Update karma (take cumulative max)
        for karma_name, value in karma_vector.items():
            current_max = cycle.karma_at_birth.get(karma_name, 0)
            cycle.karma_at_birth[karma_name] = max(current_max, value)

        cycle.tribulations_survived = tribulation_count

        # Update cumulative stats
        self._update_cumulative_stats()

    def _update_cumulative_stats(self) -> None:
        """Update cumulative statistics across all cycles"""
        cumulative = self._history.cumulative

        # Count completed cycles
        completed = [c for c in self._history.cycles.values() if c.status != CycleStatus.ACTIVE]
        cumulative.total_cycles = len(self._history.cycles)
        cumulative.total_deaths = len([c for c in completed if c.death_cause])

        # Sum turns
        cumulative.total_turns = sum(c.total_turns for c in self._history.cycles.values())

        # Sum tribulations
        cumulative.total_tribulations = sum(c.tribulations_survived for c in self._history.cycles.values())

        # Find highest realm
        realm_levels = ["mortal", "qi_condensation", "foundation_establishment",
                       "core_formation", "nascent_soul"]
        for cycle in self._history.cycles.values():
            try:
                current_idx = realm_levels.index(cycle.max_realm_reached)
                max_idx = realm_levels.index(cumulative.highest_reach)
                if current_idx > max_idx:
                    cumulative.highest_reach = cycle.max_realm_reached
            except ValueError:
                pass

        # Collect endings
        cumulative.endings_seen = list(set(
            c.ending_type for c in self._history.cycles.values()
            if c.ending_type
        ))

        # Count branches
        branches = set(c.branch_id for c in self._history.cycles.values() if c.branch_id)
        cumulative.total_branches = len(branches)
        cumulative.active_branches = len([
            b for b in branches
            if any(c.status == CycleStatus.ACTIVE for c in self._history.cycles.values() if c.branch_id == b)
        ])

        # Accumulate karma
        all_karmas = {}
        for cycle in self._history.cycles.values():
            for karma_name, value in cycle.karma_at_birth.items():
                all_karmas[karma_name] = all_karmas.get(karma_name, 0) + value

        # Average the karma across cycles
        if self._history.cycles:
            for karma_name in all_karmas:
                all_karmas[karma_name] = all_karmas[karma_name] // len(self._history.cycles)

        cumulative.cumulative_karma = all_karmas

    def check_triggers(
        self,
        has_died: bool = False,
        ending_type: Optional[str] = None
    ) -> List[CycleTrigger]:
        """
        Check if any cycle triggers are available.

        Args:
            has_died: Whether the player has died
            ending_type: The type of ending achieved

        Returns:
            List of available triggers
        """
        cycle = self.current_cycle
        if not cycle:
            return []

        # Get available triggers based on current state
        available = get_available_triggers(
            current_cycle=cycle.cycle_number,
            current_realm=cycle.realm,
            karma_vector=cycle.karma_at_birth,
        )

        # Check for auto-trigger
        auto_trigger = should_auto_trigger(
            triggers=available,
            current_realm=cycle.realm,
            karma_vector=cycle.karma_at_birth,
            has_died=has_died
        )

        if auto_trigger:
            # Only return the auto-trigger
            return [auto_trigger]

        return available

    def start_new_cycle(
        self,
        trigger: CycleTrigger,
        options: NewCycleOptions,
        death_context: Optional[Dict[str, Any]] = None
    ) -> CycleStartResult:
        """
        Start a new cultivation cycle.

        Args:
            trigger: The trigger that caused this new cycle
            options: Options for the new cycle
            death_context: Context of death (if applicable)

        Returns:
            CycleStartResult with new cycle information
        """
        old_cycle = self.current_cycle
        if not old_cycle:
            return CycleStartResult(
                success=False,
                message="No current cycle to transition from"
            )

        # Complete the old cycle
        old_cycle.status = CycleStatus.COMPLETED
        old_cycle.completion_time = datetime.now().isoformat()

        if death_context:
            old_cycle.death_cause = death_context.get("cause", "unknown")
            old_cycle.death_turn = death_context.get("turn", 0)
            old_cycle.ending_type = death_context.get("ending_type")
            old_cycle.karma_at_death = death_context.get("karma_at_death", {})
            old_cycle.innate_stats_at_death = death_context.get("stats_at_death", {})

        # Determine new cycle number
        if options.create_parallel_branch:
            # Parallel branch - same cycle number
            new_cycle_number = old_cycle.cycle_number
            parent_id = old_cycle.cycle_id
            branch_id = self._generate_branch_id()
            is_parallel = True
        else:
            # Sequential cycle
            new_cycle_number = old_cycle.cycle_number + 1
            parent_id = None
            branch_id = None
            is_parallel = False

        # Generate new cycle ID
        new_cycle_id = self._generate_cycle_id(new_cycle_number, parent_id)

        # Calculate inherited stats and karma
        new_stats = self._calculate_inherited_stats(
            old_stats=old_cycle.innate_stats_at_death or old_cycle.innate_stats,
            old_karma=old_cycle.karma_at_death or old_cycle.karma_at_birth,
            cycle_number=new_cycle_number,
            inherit_stats=options.inherit_stats,
        )

        new_karma = {}
        if options.inherit_karma:
            new_karma = (old_cycle.karma_at_death or old_cycle.karma_at_birth).copy()
        else:
            # Reset karma for new cycle
            new_karma = {"virtue": 500000}  # Start neutral

        # Determine memory retention
        memory_chance = get_cycle_bonuses(new_cycle_number).get("memory_chance", 0)
        if options.preserve_memory:
            memory_retention = True
        else:
            memory_retention = self._rng.random() * 1000000 < memory_chance

        # Collect past life memories
        past_memories = []
        if memory_retention:
            past_memories = self._collect_past_memories(old_cycle.cycle_id)

        # Create new cycle record
        new_cycle = CycleRecord(
            cycle_id=new_cycle_id,
            cycle_number=new_cycle_number,
            parent_cycle_id=parent_id,
            branch_id=branch_id,
            birth_time=datetime.now().isoformat(),
            innate_stats=new_stats,
            karma_at_birth=new_karma,
            memory_retention=memory_retention,
            past_life_memories=past_memories,
            status=CycleStatus.ACTIVE,
        )

        # Add to history
        self._history.cycles[new_cycle_id] = new_cycle
        self._history.current_cycle_id = new_cycle_id

        # Create branch point if parallel
        if is_parallel:
            branch_point = BranchPoint(
                branch_id=branch_id,
                parent_cycle_id=old_cycle.cycle_id,
                turn_number=self._current_turn,
                choice_id=f"cycle_branch_{new_cycle_number}",
                description=f"Parallel branch created at turn {self._current_turn}",
                child_cycles=[new_cycle_id],
                created_at=datetime.now().isoformat(),
            )
            self._history.branch_points[branch_id] = branch_point

        # Update cumulative
        self._update_cumulative_stats()

        return CycleStartResult(
            success=True,
            new_cycle_id=new_cycle_id,
            cycle_number=new_cycle_number,
            is_parallel=is_parallel,
            parent_cycle_id=parent_id,
            message=f"Started cycle {new_cycle_number}" + (" (parallel branch)" if is_parallel else "")
        )

    def _calculate_inherited_stats(
        self,
        old_stats: Dict[str, int],
        old_karma: Dict[str, int],
        cycle_number: int,
        inherit_stats: bool = True
    ) -> Dict[str, int]:
        """Calculate stats for new cycle"""
        if not inherit_stats:
            # Start fresh with base stats
            return {stat: 1000000 for stat in old_stats.keys()}

        # Get cycle bonuses
        bonuses = get_cycle_bonuses(cycle_number)
        base_modifier = bonuses.get("stat_modifier", 0)

        new_stats = {}
        for stat_name, old_value in old_stats.items():
            # Base inheritance: 20% of previous
            inherited = (old_value * 200000) // 1000000

            # Add cycle bonus
            cycle_bonus = calculate_stat_bonus(old_value, cycle_number)

            # Calculate new value (base 1000000 + inherited + bonus)
            new_value = 1000000 + inherited + cycle_bonus

            # Add some deterministic variation
            variation = self._rng.randint(-50000, 50000)
            new_value = max(900000, min(1100000, new_value + variation))

            new_stats[stat_name] = new_value

        return new_stats

    def _collect_past_memories(self, up_to_cycle_id: str) -> List[str]:
        """Collect memories from past cycles"""
        memories = []

        for cycle in self._history.cycles.values():
            if cycle.cycle_id == up_to_cycle_id:
                break

            if cycle.status != CycleStatus.ACTIVE:
                memory = f"Cycle {cycle.cycle_number}: {cycle.realm}, "
                memory += f"reached {cycle.max_realm_reached}, "
                memory += f"{cycle.total_turns} turns"
                if cycle.death_cause:
                    memory += f", died of {cycle.death_cause}"
                memories.append(memory)

        return memories

    def get_available_branch_points(self) -> List[BranchPoint]:
        """Get all branch points where parallel timelines were created"""
        return list(self._history.branch_points.values())

    def get_cycle_summary(self, cycle_id: str) -> Optional[Dict[str, Any]]:
        """Get summary of a specific cycle"""
        cycle = self._history.cycles.get(cycle_id)
        if cycle:
            return cycle.to_summary()
        return None

    def format_progression_display(self) -> str:
        """Format the cycle progression for display"""
        return get_cycle_progression_summary(self._history)

    def get_cumulative_bonuses(self) -> Dict[str, Any]:
        """Get cumulative bonuses from all cycles"""
        return get_cycle_bonuses(self.current_cycle_number)

    def reset(self) -> None:
        """Reset cycle manager (for new game)"""
        self._history = CycleHistory()
        self._current_turn = 0
        self._initialize_first_cycle()
