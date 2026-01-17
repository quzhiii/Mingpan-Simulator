"""Tests for Cycle System - Phase C"""

import pytest
from xianxia.cycle import (
    CycleManager,
    CycleTrigger,
    CycleTriggerType,
    CycleStatus,
    CycleRecord,
    CycleHistory,
    NewCycleOptions,
    CycleStartResult,
    DEFAULT_CYCLE_TRIGGERS,
    get_available_triggers,
    get_cycle_bonuses,
    calculate_stat_bonus,
    should_auto_trigger,
)


@pytest.fixture
def cycle_manager():
    """Create a cycle manager with fixed seed"""
    return CycleManager(seed=12345)


@pytest.fixture
def sample_karma():
    """Sample karma vector"""
    return {
        "virtue": 500000,
        "perseverance": 600000,
        "family_love": 700000,
    }


@pytest.fixture
def sample_stats():
    """Sample innate stats"""
    return {
        "constitution": 1050000,
        "strength": 1100000,
        "spirit": 950000,
    }


def test_cycle_manager_init(cycle_manager):
    """Test cycle manager initialization"""
    assert cycle_manager.history is not None
    assert cycle_manager.current_cycle is not None
    assert cycle_manager.current_cycle_number == 1
    assert cycle_manager.current_cycle.status == CycleStatus.ACTIVE


def test_cycle_manager_first_cycle(cycle_manager):
    """Test first cycle is created automatically"""
    cycles = cycle_manager.history.cycles
    assert len(cycles) == 1

    first_cycle = list(cycles.values())[0]
    assert first_cycle.cycle_number == 1
    assert first_cycle.status == CycleStatus.ACTIVE


def test_update_current_turn(cycle_manager):
    """Test updating current turn"""
    cycle_manager.update_current_turn(10)

    assert cycle_manager._current_turn == 10
    assert cycle_manager.current_cycle.total_turns == 10


def test_update_cycle_progress(cycle_manager, sample_karma, sample_stats):
    """Test updating cycle progress"""
    cycle_manager.update_cycle_progress(
        realm="qi_condensation",
        karma_vector=sample_karma,
        innate_stats=sample_stats,
        tribulation_count=3
    )

    cycle = cycle_manager.current_cycle
    assert cycle.realm == "qi_condensation"
    assert cycle.max_realm_reached == "qi_condensation"
    assert cycle.tribulations_survived == 3


def test_update_cycle_progress_realm_upgrade(cycle_manager, sample_karma, sample_stats):
    """Test realm upgrade is tracked"""
    # Start at mortal
    cycle_manager.update_cycle_progress(
        realm="mortal",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    assert cycle_manager.current_cycle.max_realm_reached == "mortal"

    # Upgrade to qi_condensation
    cycle_manager.update_cycle_progress(
        realm="qi_condensation",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    assert cycle_manager.current_cycle.max_realm_reached == "qi_condensation"


def test_check_triggers_death(cycle_manager):
    """Test death trigger"""
    triggers = cycle_manager.check_triggers(has_died=True)

    # Death should be an available trigger
    assert len(triggers) > 0
    death_triggers = [t for t in triggers if t.trigger_type == CycleTriggerType.DEATH]
    assert len(death_triggers) > 0


def test_check_triggers_no_death(cycle_manager):
    """Test triggers without death"""
    triggers = cycle_manager.check_triggers(has_died=False)

    # Without death, death auto-trigger should still be available but not auto-fire
    # The should_auto_trigger function filters it
    from xianxia.cycle import should_auto_trigger
    auto_trigger = should_auto_trigger(triggers, "mortal", {}, has_died=False)
    assert auto_trigger is None


def test_start_new_cycle_basic(cycle_manager, sample_karma, sample_stats):
    """Test starting a new basic cycle"""
    # Update some progress first
    cycle_manager.update_cycle_progress(
        realm="mortal",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    # Get death trigger
    death_trigger = CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death",
        auto_trigger=True
    )

    death_context = {
        "cause": "old_age",
        "turn": 50,
        "ending_type": "natural_death",
        "karma_at_death": sample_karma,
        "stats_at_death": sample_stats
    }

    options = NewCycleOptions(
        preserve_memory=False,
        inherit_karma=True,
        inherit_stats=True,
    )

    result = cycle_manager.start_new_cycle(death_trigger, options, death_context)

    assert result.success is True
    assert result.new_cycle_id is not None
    assert result.cycle_number == 2
    assert result.is_parallel is False


def test_start_new_cycle_parallel(cycle_manager, sample_karma, sample_stats):
    """Test starting a parallel cycle"""
    cycle_manager.update_cycle_progress(
        realm="qi_condensation",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    trigger = CycleTrigger(
        trigger_type=CycleTriggerType.MANUAL_CHOICE,
        description="Player chose to branch",
    )

    options = NewCycleOptions(
        preserve_memory=True,
        inherit_karma=True,
        inherit_stats=True,
        create_parallel_branch=True,
    )

    result = cycle_manager.start_new_cycle(trigger, options)

    assert result.success is True
    assert result.is_parallel is True
    assert result.cycle_number == 1  # Same cycle number for parallel


def test_cycle_inheritance_stats(cycle_manager, sample_karma, sample_stats):
    """Test stats are inherited correctly"""
    cycle_manager.update_cycle_progress(
        realm="mortal",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    death_trigger = CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death",
        auto_trigger=True
    )

    death_context = {
        "cause": "old_age",
        "turn": 50,
        "karma_at_death": sample_karma,
        "stats_at_death": sample_stats
    }

    options = NewCycleOptions(inherit_stats=True)

    result = cycle_manager.start_new_cycle(death_trigger, options, death_context)

    assert result.success is True

    # Check new cycle has inherited stats
    new_cycle = cycle_manager.current_cycle
    assert new_cycle.innate_stats is not None

    # Stats should be close to 1M + some inheritance
    for stat_value in new_cycle.innate_stats.values():
        assert 900000 <= stat_value <= 1200000


def test_cycle_memory_retention(cycle_manager, sample_karma, sample_stats):
    """Test memory retention across cycles"""
    cycle_manager.update_cycle_progress(
        realm="mortal",
        karma_vector=sample_karma,
        innate_stats=sample_stats,
        tribulation_count=5
    )

    death_trigger = CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death",
        auto_trigger=True
    )

    death_context = {
        "cause": "old_age",
        "turn": 50,
        "karma_at_death": sample_karma,
        "stats_at_death": sample_stats
    }

    options = NewCycleOptions(preserve_memory=True)

    result = cycle_manager.start_new_cycle(death_trigger, options, death_context)

    assert result.success is True

    # Check memory was retained
    new_cycle = cycle_manager.current_cycle
    assert new_cycle.memory_retention is True
    # Memories are collected from completed cycles; since first cycle is now completed,
    # we should have memories from it
    # Note: In actual implementation, memories would be populated based on cycle completion


def test_get_cumulative_stats(cycle_manager):
    """Test cumulative statistics"""
    # Initially
    cumulative = cycle_manager.history.cumulative
    assert cumulative.total_cycles == 1
    assert cumulative.total_turns == 0

    # After some progress
    cycle_manager.update_current_turn(50)
    cycle_manager._update_cumulative_stats()

    cumulative = cycle_manager.history.cumulative
    assert cumulative.total_turns == 50


def test_get_available_branch_points(cycle_manager, sample_karma, sample_stats):
    """Test getting branch points"""
    # Initially no branches
    assert len(cycle_manager.get_available_branch_points()) == 0

    # Create a parallel branch
    cycle_manager.update_cycle_progress(
        realm="mortal",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    trigger = CycleTrigger(
        trigger_type=CycleTriggerType.MANUAL_CHOICE,
        description="Branch choice",
    )

    options = NewCycleOptions(create_parallel_branch=True)
    cycle_manager.start_new_cycle(trigger, options)

    # Should have one branch point now
    branches = cycle_manager.get_available_branch_points()
    assert len(branches) == 1
    assert branches[0].branch_id is not None


def test_get_cycle_bonuses():
    """Test getting cycle bonuses"""
    # Cycle 1 - base bonuses
    bonuses = get_cycle_bonuses(1)
    assert "stat_modifier" in bonuses
    assert "memory_chance" in bonuses

    # Cycle 3 - should have more bonuses
    bonuses = get_cycle_bonuses(3)
    assert bonuses["stat_modifier"] >= get_cycle_bonuses(1)["stat_modifier"]


def test_calculate_stat_bonus():
    """Test stat bonus calculation"""
    # No bonus for cycle 1
    bonus = calculate_stat_bonus(1100000, 1)
    assert bonus >= 0

    # Higher bonus for cycle 3
    bonus = calculate_stat_bonus(1100000, 3)
    assert bonus > 0


def test_should_auto_trigger_death():
    """Test auto-trigger for death"""
    death_trigger = CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death trigger",
        auto_trigger=True
    )

    result = should_auto_trigger([death_trigger], "mortal", {}, has_died=True)

    assert result is not None
    assert result.trigger_type == CycleTriggerType.DEATH


def test_should_auto_trigger_no_death():
    """Test no auto-trigger when not dead"""
    death_trigger = CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death trigger",
        auto_trigger=True
    )

    result = should_auto_trigger([death_trigger], "mortal", {}, has_died=False)

    assert result is None


def test_get_available_triggers():
    """Test getting available triggers"""
    triggers = get_available_triggers(
        current_cycle=1,
        current_realm="mortal",
        karma_vector={}
    )

    # Death trigger should always be available
    death_triggers = [t for t in triggers if t.trigger_type == CycleTriggerType.DEATH]
    assert len(death_triggers) > 0


def test_get_available_triggers_realm_requirement():
    """Test triggers with realm requirements"""
    triggers = get_available_triggers(
        current_cycle=2,
        current_realm="mortal",  # Not high enough realm
        karma_vector={}
    )

    # Ascension trigger should NOT be available (realm too low)
    ascension_triggers = [t for t in triggers if t.trigger_type == CycleTriggerType.ASCENSION]
    assert len(ascension_triggers) == 0


def test_get_available_triggers_karma_requirement():
    """Test triggers with karma requirements"""
    triggers = get_available_triggers(
        current_cycle=3,
        current_realm="nascent_soul",
        karma_vector={"virtue": 300000}  # Too low virtue
    )

    # Karma threshold trigger should NOT be available
    karma_triggers = [
        t for t in triggers
        if t.trigger_type == CycleTriggerType.KARMA_THRESHOLD
    ]
    assert len(karma_triggers) == 0


def test_format_progression_display(cycle_manager):
    """Test formatting progression display"""
    display = cycle_manager.format_progression_display()

    assert "CYCLE PROGRESSION" in display
    assert "Total Cycles:" in display
    assert "Cycle 1:" in display


def test_get_cycle_summary(cycle_manager):
    """Test getting cycle summary"""
    current_id = cycle_manager.history.current_cycle_id
    summary = cycle_manager.get_cycle_summary(current_id)

    assert summary is not None
    assert "cycle_number" in summary
    assert summary["cycle_number"] == 1


def test_multiple_cycles_sequence(cycle_manager, sample_karma, sample_stats):
    """Test multiple sequential cycles"""
    # First cycle
    cycle_manager.update_cycle_progress(
        realm="qi_condensation",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    death_trigger = CycleTrigger(
        trigger_type=CycleTriggerType.DEATH,
        description="Death",
        auto_trigger=True
    )

    death_context = {
        "cause": "combat",
        "turn": 30,
        "karma_at_death": sample_karma,
        "stats_at_death": sample_stats
    }

    options = NewCycleOptions()

    # Start cycle 2
    result1 = cycle_manager.start_new_cycle(death_trigger, options, death_context)
    assert result1.cycle_number == 2

    # Start cycle 3
    result2 = cycle_manager.start_new_cycle(death_trigger, options, death_context)
    assert result2.cycle_number == 3

    # Check cumulative
    assert cycle_manager.history.cumulative.total_cycles == 3
    assert cycle_manager.history.cumulative.total_deaths >= 2


def test_cycle_models():
    """Test cycle model dataclasses"""
    from xianxia.cycle.models import (
        CycleRecord,
        BranchPoint,
        CumulativeStats,
        CycleHistory,
        NewCycleOptions,
    )

    # Test CycleRecord
    record = CycleRecord(
        cycle_id="test_id",
        cycle_number=1,
        birth_time="2024-01-01T00:00:00",
        realm="mortal",
        status=CycleStatus.ACTIVE
    )

    assert record.cycle_number == 1
    assert record.status == CycleStatus.ACTIVE

    summary = record.to_summary()
    assert summary["cycle_number"] == 1

    # Test BranchPoint
    branch = BranchPoint(
        branch_id="branch_1",
        parent_cycle_id="cycle_1",
        turn_number=10,
        choice_id="test_choice",
        description="Test branch"
    )

    assert branch.branch_id == "branch_1"

    # Test CumulativeStats
    stats = CumulativeStats(
        total_cycles=5,
        total_turns=500,
        highest_reach="core_formation"
    )

    assert stats.total_cycles == 5

    # Test NewCycleOptions
    options = NewCycleOptions(
        preserve_memory=True,
        inherit_stats=False,
        create_parallel_branch=True
    )

    assert options.preserve_memory is True
    assert options.inherit_stats is False
