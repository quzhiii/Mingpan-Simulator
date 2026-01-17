"""Cycle Configuration - Phase C

Defines triggers and configuration for multi-cycle cultivation.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from .models import CycleTrigger, CycleTriggerType


# Default cycle triggers
DEFAULT_CYCLE_TRIGGERS = [
    CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death triggers reincarnation (standard)",
        auto_trigger=True,
    ),
    CycleTrigger(
        trigger_type=CycleTriggerType.ASCENSION,
        description="Successfully ascending allows choice to continue in higher realm",
        min_cycles_required=1,
        realm_requirements=["nascent_soul"],
        auto_trigger=False,
    ),
    CycleTrigger(
        trigger_type=CycleTriggerType.KARMA_THRESHOLD,
        description="Achieve enlightenment through perfect karma balance",
        min_cycles_required=2,
        karma_requirements={
            "virtue": 900000,  # 90% virtue
            "balance": 950000,  # 95% balance across all karmas
        },
        auto_trigger=False,
    ),
    CycleTrigger(
        trigger_type=CycleTriggerType.MILESTONE_REACHED,
        description="Survive 10 tribulations to gain wisdom",
        min_cycles_required=1,
        auto_trigger=False,
    ),
    CycleTrigger(
        trigger_type=CycleTriggerType.MANUAL_CHOICE,
        description="Player chooses to reincarnate early",
        min_cycles_required=1,
        auto_trigger=False,
    ),
]


# Cycle progression bonuses
CYCLE_BONUSES = {
    1: {  # First cycle
        "stat_modifier": 0,
        "karma_retention": 1000000,  # 100% karma carries over
        "memory_chance": 0,  # No memory
    },
    2: {  # Second cycle
        "stat_modifier": 50000,  # +5% to all stats
        "karma_retention": 1000000,
        "memory_chance": 300000,  # 30% memory retention
    },
    3: {  # Third cycle
        "stat_modifier": 100000,  # +10% to all stats
        "karma_retention": 1000000,
        "memory_chance": 500000,  # 50% memory retention
        "unlock_feature": "tribulation_insight",
    },
    4: {  # Fourth cycle
        "stat_modifier": 150000,  # +15% to all stats
        "karma_retention": 1000000,
        "memory_chance": 700000,  # 70% memory retention
        "unlock_feature": "karma_vision",
    },
    5: {  # Fifth cycle
        "stat_modifier": 200000,  # +20% to all stats
        "karma_retention": 1000000,
        "memory_chance": 900000,  # 90% memory retention
        "unlock_feature": "realm_insight",
        "special_title": "cycle_veteran",
    },
}


def get_cycle_bonuses(cycle_number: int) -> Dict[str, Any]:
    """
    Get bonuses for a specific cycle number.

    Args:
        cycle_number: The cycle number (1-indexed)

    Returns:
        Dictionary of bonuses for this cycle
    """
    # Find the highest applicable bonus tier
    applicable_bonus = {}
    for tier, bonuses in sorted(CYCLE_BONUSES.items()):
        if cycle_number >= tier:
            applicable_bonus = bonuses

    return applicable_bonus.copy()


def get_available_triggers(
    current_cycle: int,
    current_realm: str,
    karma_vector: Dict[str, int],
    custom_triggers: Optional[List[CycleTrigger]] = None
) -> List[CycleTrigger]:
    """
    Get list of available cycle triggers based on current state.

    Args:
        current_cycle: Current cycle number
        current_realm: Current cultivation realm
        karma_vector: Current karma values
        custom_triggers: Optional custom triggers

    Returns:
        List of available triggers
    """
    triggers = custom_triggers if custom_triggers is not None else DEFAULT_CYCLE_TRIGGERS
    available = []

    for trigger in triggers:
        # Check cycle requirement
        if current_cycle < trigger.min_cycles_required:
            continue

        # Check realm requirement
        if trigger.realm_requirements:
            if current_realm not in trigger.realm_requirements:
                # For cultivation realms, check if current realm meets or exceeds
                realm_levels = ["mortal", "qi_condensation", "foundation_establishment",
                               "core_formation", "nascent_soul"]
                try:
                    current_idx = realm_levels.index(current_realm)
                    req_met = any(
                        realm_levels.index(req) <= current_idx
                        for req in trigger.realm_requirements
                        if req in realm_levels
                    )
                    if not req_met:
                        continue
                except ValueError:
                    continue

        # Check karma requirements
        if trigger.karma_requirements:
            meets_karma = True
            for karma_name, required_value in trigger.karma_requirements.items():
                if karma_name == "balance":
                    # Special case for balance - check variance across all karmas
                    values = list(karma_vector.values())
                    if values:
                        variance = max(values) - min(values)
                        if variance > (1000000 - required_value):
                            meets_karma = False
                            break
                else:
                    if karma_vector.get(karma_name, 0) < required_value:
                        meets_karma = False
                        break

            if not meets_karma:
                continue

        available.append(trigger)

    return available


def should_auto_trigger(
    triggers: List[CycleTrigger],
    current_realm: str,
    karma_vector: Dict[str, int],
    has_died: bool = False
) -> Optional[CycleTrigger]:
    """
    Check if any trigger should auto-start a new cycle.

    Args:
        triggers: List of available triggers
        current_realm: Current realm
        karma_vector: Current karma
        has_died: Whether player has died

    Returns:
        The trigger that should auto-start, or None
    """
    for trigger in triggers:
        if not trigger.auto_trigger:
            continue

        if trigger.trigger_type == CycleTriggerType.DEATH:
            if has_died:
                return trigger

        # Other auto-triggers can be added here

    return None


def calculate_stat_bonus(
    base_stat: int,
    cycle_number: int
) -> int:
    """
    Calculate stat bonus from cycle progression.

    Args:
        base_stat: Base stat value (in ppm)
        cycle_number: Current cycle number

    Returns:
        Bonus to add to base stat
    """
    bonuses = get_cycle_bonuses(cycle_number)
    modifier = bonuses.get("stat_modifier", 0)

    # Apply modifier as percentage of base above 1000000
    base_excess = max(0, base_stat - 1000000)
    bonus = (base_excess * modifier) // 1000000

    return bonus


def get_cycle_progression_summary(cycle_history: 'CycleHistory') -> str:
    """
    Get a summary of cycle progression.

    Args:
        cycle_history: The cycle history to summarize

    Returns:
        Formatted summary string
    """
    lines = []
    lines.append("=" * 50)
    lines.append("CYCLE PROGRESSION (轮回进度)")
    lines.append("=" * 50)

    cumulative = cycle_history.cumulative

    lines.append(f"\nTotal Cycles: {cumulative.total_cycles}")
    lines.append(f"Total Turns (All Lives): {cumulative.total_turns}")
    lines.append(f"Highest Realm: {cumulative.highest_reach}")
    lines.append(f"Total Deaths: {cumulative.total_deaths}")

    if cumulative.total_branches > 0:
        lines.append(f"\nParallel Branches: {cumulative.total_branches}")
        lines.append(f"Active Branches: {cumulative.active_branches}")

    # Show recent cycles
    lines.append("\nRecent Cycles:")
    sorted_cycles = sorted(
        cycle_history.cycles.values(),
        key=lambda c: c.cycle_number,
        reverse=True
    )[:5]  # Last 5 cycles

    for cycle in sorted_cycles:
        status_icon = "*" if cycle.status.value == "active" else " "
        lines.append(
            f"  {status_icon} Cycle {cycle.cycle_number}: {cycle.realm} "
            f"({cycle.total_turns} turns, {cycle.max_realm_reached})"
        )

    lines.append("\n" + "=" * 50)
    return "\n".join(lines)
