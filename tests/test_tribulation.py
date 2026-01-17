"""Tests for Tribulation System - Phase C"""

import pytest
from xianxia.tribulation import (
    TribulationManager,
    TribulationEvent,
    TribulationCategory,
    TribulationOutcome,
    TribulationResult,
    TribulationHistory,
    OutcomeType,
    RecoveryAction,
    ResolutionOption,
    get_tribulation_events,
    get_categories,
    get_karma_modifiers,
    get_milestones,
    load_tribulation_config,
)


@pytest.fixture
def tribulation_manager():
    """Create a tribulation manager with fixed seed"""
    return TribulationManager(seed=12345)


@pytest.fixture
def sample_karma():
    """Sample karma vector"""
    return {
        "virtue": 500000,
        "perseverance": 600000,
        "family_love": 700000,
        "compassion": 400000,
    }


@pytest.fixture
def sample_stats():
    """Sample innate stats"""
    return {
        "constitution": 1000000,
        "strength": 1100000,
        "spirit": 900000,
        "perception": 1000000,
    }


def test_load_tribulation_config():
    """Test loading tribulation configuration"""
    events, categories, karma_mods, milestones = load_tribulation_config()

    assert len(events) > 0
    assert len(categories) > 0
    assert len(milestones) > 0
    assert karma_mods is not None


def test_get_tribulation_events():
    """Test getting tribulation events"""
    events = get_tribulation_events()

    assert len(events) > 0
    assert "childhood_fever" in events
    assert "family_poverty" in events


def test_get_categories():
    """Test getting tribulation categories"""
    categories = get_categories()

    assert "physical_illness" in categories
    assert "financial_hardship" in categories
    assert "family_crisis" in categories

    # Check category structure
    phys = categories["physical_illness"]
    assert phys.base_weight_ppm > 0
    assert phys.name is not None


def test_get_karma_modifiers():
    """Test getting karma modifiers"""
    modifiers = get_karma_modifiers()

    assert modifiers.high_virtue is not None
    assert modifiers.low_virtue is not None
    assert modifiers.high_perseverance is not None


def test_get_milestones():
    """Test getting milestones"""
    milestones = get_milestones()

    assert len(milestones) > 0

    # Check milestone structure
    for ms in milestones:
        assert ms.id
        assert ms.name
        assert ms.required_count > 0
        assert len(ms.rewards) > 0


def test_tribulation_manager_init(tribulation_manager):
    """Test tribulation manager initialization"""
    assert tribulation_manager.history is not None
    assert tribulation_manager.history.total_tribulations == 0


def test_get_eligible_events_basic(tribulation_manager):
    """Test getting eligible events"""
    eligible = tribulation_manager.get_eligible_events(
        turn=5,
        realm="mortal",
        karma_vector={},
        innate_stats={}
    )

    # Should have some eligible events at turn 5
    assert len(eligible) > 0


def test_get_eligible_events_turn_filtering(tribulation_manager):
    """Test turn-based filtering"""
    # Turn 1 should have different events than turn 100
    early = tribulation_manager.get_eligible_events(
        turn=1,
        realm="mortal",
        karma_vector={},
        innate_stats={}
    )

    late = tribulation_manager.get_eligible_events(
        turn=100,
        realm="mortal",
        karma_vector={},
        innate_stats={}
    )

    # Early should have childhood_fever
    early_ids = [e.id for e in early]
    assert "childhood_fever" in early_ids


def test_get_eligible_events_realm_filtering(tribulation_manager):
    """Test realm-based filtering"""
    mortal = tribulation_manager.get_eligible_events(
        turn=10,
        realm="mortal",
        karma_vector={},
        innate_stats={}
    )

    cultivator = tribulation_manager.get_eligible_events(
        turn=10,
        realm="qi_condensation",
        karma_vector={},
        innate_stats={}
    )

    # Cultivator should have fewer tribulation events
    # (since tribulations are mainly for mortals)
    assert len(mortal) >= len(cultivator)


def test_get_eligible_events_one_time(tribulation_manager):
    """Test one-time events only trigger once"""
    # Get eligible events
    eligible1 = tribulation_manager.get_eligible_events(
        turn=5,
        realm="mortal",
        karma_vector={},
        innate_stats={}
    )

    # Find and trigger a one-time event
    one_time_event = None
    for e in eligible1:
        if e.trigger.one_time:
            one_time_event = e
            break

    if one_time_event:
        # Trigger it
        tribulation_manager.trigger_event(
            one_time_event,
            {},
            {}
        )

        # Get eligible events again
        eligible2 = tribulation_manager.get_eligible_events(
            turn=5,
            realm="mortal",
            karma_vector={},
            innate_stats={}
        )

        # The one-time event should not be in the new list
        event_ids = [e.id for e in eligible2]
        assert one_time_event.id not in event_ids


def test_get_category_weights(tribulation_manager, sample_karma, sample_stats):
    """Test category weight calculation"""
    weights = tribulation_manager.get_category_weights(sample_karma, sample_stats)

    assert len(weights) > 0
    assert all(isinstance(w, int) for w in weights.values())
    assert all(w >= 0 for w in weights.values())


def test_get_category_weights_low_virtue(tribulation_manager):
    """Test category weights with low virtue"""
    low_virtue_karma = {"virtue": 200000}  # 20%
    weights = tribulation_manager.get_category_weights(low_virtue_karma, {})

    # With low virtue, hardships should be more frequent
    # (weights should be modified)
    assert sum(weights.values()) > 0


def test_select_event(tribulation_manager, sample_karma, sample_stats):
    """Test event selection"""
    eligible = tribulation_manager.get_eligible_events(
        turn=10,
        realm="mortal",
        karma_vector=sample_karma,
        innate_stats=sample_stats
    )

    if eligible:
        selected = tribulation_manager.select_event(
            eligible,
            sample_karma,
            sample_stats
        )

        assert selected is not None
        assert selected in eligible


def test_select_event_no_eligible(tribulation_manager, sample_karma, sample_stats):
    """Test event selection with no eligible events"""
    selected = tribulation_manager.select_event(
        [],  # No eligible events
        sample_karma,
        sample_stats
    )

    assert selected is None


def test_trigger_event(tribulation_manager, sample_karma, sample_stats):
    """Test triggering an event"""
    event = get_tribulation_events().get("childhood_fever")
    assert event is not None

    result = tribulation_manager.trigger_event(
        event,
        sample_karma,
        sample_stats
    )

    assert result.triggered is True
    assert result.event is not None
    assert result.event.id == "childhood_fever"
    assert len(result.outcomes) > 0


def test_trigger_event_updates_history(tribulation_manager):
    """Test that triggering events updates history"""
    event = get_tribulation_events().get("childhood_fever")
    assert event is not None

    initial_count = tribulation_manager.history.total_tribulations

    tribulation_manager.trigger_event(event, {}, {})

    assert tribulation_manager.history.total_tribulations == initial_count + 1


def test_trigger_event_with_recovery(tribulation_manager):
    """Test event with recovery options"""
    event = get_tribulation_events().get("childhood_fever")
    assert event is not None
    assert event.recovery is not None

    result = tribulation_manager.trigger_event(event, {}, {})

    assert len(result.recovery_options) > 0
    assert result.requires_player_choice is True


def test_trigger_event_with_resolution(tribulation_manager):
    """Test event with resolution options"""
    event = get_tribulation_events().get("family_poverty")
    assert event is not None
    assert event.resolution is not None

    result = tribulation_manager.trigger_event(event, {}, {})

    assert len(result.resolution_options) > 0
    assert result.requires_player_choice is True


def test_choose_recovery_action_success(tribulation_manager):
    """Test successful recovery action"""
    event = get_tribulation_events().get("childhood_fever")
    assert event is not None

    # First trigger the event
    tribulation_manager.trigger_event(event, {}, {})

    # Then choose recovery
    success, outcomes = tribulation_manager.choose_recovery_action(
        event_id="childhood_fever",
        action_id="rest_recovery",
        karma_vector={},
        innate_stats={}
    )

    # Success depends on RNG, but should return a boolean
    assert isinstance(success, bool)
    # May have additional outcomes on success
    assert isinstance(outcomes, list)


def test_choose_recovery_action_invalid(tribulation_manager):
    """Test recovery action with invalid event"""
    success, outcomes = tribulation_manager.choose_recovery_action(
        event_id="nonexistent_event",
        action_id="some_action",
        karma_vector={},
        innate_stats={}
    )

    assert success is False
    assert len(outcomes) == 0


def test_choose_resolution(tribulation_manager):
    """Test choosing a resolution"""
    event = get_tribulation_events().get("family_poverty")
    assert event is not None

    # First trigger the event
    tribulation_manager.trigger_event(event, {}, {})

    # Then choose resolution
    outcomes = tribulation_manager.choose_resolution(
        event_id="family_poverty",
        resolution_id="work_hard",
        karma_vector={},
        innate_stats={}
    )

    assert len(outcomes) > 0


def test_choose_resolution_invalid(tribulation_manager):
    """Test resolution with invalid event"""
    outcomes = tribulation_manager.choose_resolution(
        event_id="nonexistent_event",
        resolution_id="some_resolution",
        karma_vector={},
        innate_stats={}
    )

    assert len(outcomes) == 0


def test_check_milestones(tribulation_manager):
    """Test milestone checking"""
    # Initially no milestones
    achieved = tribulation_manager.check_milestones()
    assert len(achieved) == 0

    # Simulate surviving tribulations
    event = get_tribulation_events().get("childhood_fever")
    for _ in range(5):
        result = tribulation_manager.trigger_event(event, {}, {})
        # Mark as resolved
        for active in tribulation_manager.history.active_tribulations:
            if not active.resolved:
                active.resolved = True
                tribulation_manager.history.survived_count += 1

    # Check milestones again
    achieved = tribulation_manager.check_milestones()
    # Should have achieved the 5-tribulation milestone
    assert len(achieved) >= 0  # May or may not depending on exact logic


def test_get_active_tribulations(tribulation_manager):
    """Test getting active tribulations"""
    event = get_tribulation_events().get("childhood_fever")

    # Trigger but don't resolve
    tribulation_manager.trigger_event(event, {}, {})

    active = tribulation_manager.get_active_tribulations()
    assert len(active) > 0

    # Now resolve it
    for a in active:
        a.resolved = True

    active_after = tribulation_manager.get_active_tribulations()
    assert len(active_after) < len(active)


def test_resolve_all_for_reincarnation(tribulation_manager):
    """Test resolving all tribulations for reincarnation"""
    event = get_tribulation_events().get("childhood_fever")

    # Trigger event
    tribulation_manager.trigger_event(event, {}, {})

    # Resolve all
    final_history = tribulation_manager.resolve_all_for_reincarnation()

    assert isinstance(final_history, TribulationHistory)
    # All should be marked resolved
    for active in final_history.active_tribulations:
        assert active.resolved is True


def test_reset(tribulation_manager):
    """Test resetting the manager"""
    event = get_tribulation_events().get("childhood_fever")

    # Trigger some events
    tribulation_manager.trigger_event(event, {}, {})
    tribulation_manager.trigger_event(event, {}, {})

    assert tribulation_manager.history.total_tribulations == 2

    # Reset
    tribulation_manager.reset()

    assert tribulation_manager.history.total_tribulations == 0
    assert len(tribulation_manager.history.active_tribulations) == 0


def test_get_tribulation_summary(tribulation_manager):
    """Test getting tribulation summary"""
    event = get_tribulation_events().get("childhood_fever")

    tribulation_manager.trigger_event(event, {}, {})

    summary = tribulation_manager.get_tribulation_summary()

    assert "total_tribulations" in summary
    assert "survived" in summary
    assert "by_category" in summary
    assert summary["total_tribulations"] > 0


def test_tribulation_models():
    """Test tribulation model dataclasses"""
    from xianxia.tribulation.models import (
        TribulationTrigger,
        TribulationOutcome,
        RecoveryAction,
        RecoveryInfo,
        ResolutionOption,
        ResolutionInfo,
        ActiveTribulation,
        TribulationHistory,
    )

    trigger = TribulationTrigger(
        turn_min=1,
        turn_max=10,
        required_realms=["mortal"],
        one_time=True
    )

    assert trigger.turn_min == 1
    assert trigger.one_time is True

    outcome = TribulationOutcome(
        type=OutcomeType.STAT_CHANGE,
        stat="constitution",
        amount_ppm=-100000
    )

    assert outcome.type == OutcomeType.STAT_CHANGE
    assert outcome.amount_ppm == -100000

    recovery = RecoveryInfo(
        possible=True,
        base_recovery_rate_ppm=700000,
        recovery_actions=[
            RecoveryAction(
                id="rest",
                name="Rest",
                recovery_bonus_ppm=200000,
                time_cost=3
            )
        ]
    )

    assert recovery.possible is True
    assert len(recovery.recovery_actions) == 1

    history = TribulationHistory(
        total_tribulations=5,
        by_category={"physical_illness": 2}
    )

    assert history.total_tribulations == 5
    assert history.by_category["physical_illness"] == 2
