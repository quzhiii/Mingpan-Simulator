"""Tests for Choice Engine - Phase B"""

import pytest
import random
from xianxia.choice.engine import ChoiceEngine
from xianxia.choice.models import ChoiceEvent, ChoiceOption, ChoiceTrigger
from xianxia.engine.state import WorldState, EntityState, Clock


@pytest.fixture
def sample_state() -> WorldState:
    """Create a sample world state for testing"""
    return WorldState(
        world_seed=12345,
        turn_count=5,
        clock=Clock(year=1, month=1, day=5, hour=0),
        player=EntityState(
            entity_id="player",
            name="Test Player",
            hp=100000,
            max_hp=100000,
            essence=50000,
            max_essence=50000,
            location="forest",
            innate_stats={"constitution": 1000000},
            constraints=[],
            inventory={"herb": 2},
        )
    )


def test_choice_engine_loads_events():
    """Test that ChoiceEngine loads events from YAML"""
    engine = ChoiceEngine()
    assert len(engine.events) > 0, "Should load at least one choice event"

    # Check first event structure
    first_event = engine.events[0]
    assert isinstance(first_event, ChoiceEvent)
    assert first_event.id
    assert first_event.name
    assert first_event.description
    assert len(first_event.choices) > 0


def test_choice_trigger_turn_range(sample_state):
    """Test choice trigger based on turn range"""
    engine = ChoiceEngine()

    # Create a custom event with specific turn range
    custom_event = ChoiceEvent(
        id="test_turn_event",
        name="Test Turn Event",
        description="Test",
        trigger=ChoiceTrigger(turn_min=3, turn_max=7),
        choices=[
            ChoiceOption(id="opt1", text="Option 1")
        ]
    )

    # Add to engine temporarily
    engine.events.append(custom_event)

    rng = random.Random(42)
    eligible = engine.get_eligible_events(sample_state, rng)

    # Should include our custom event (turn 5 is within 3-7)
    event_ids = [e.id for e in eligible]
    assert "test_turn_event" in event_ids


def test_choice_trigger_realm_filter(sample_state):
    """Test choice trigger based on player realm"""
    engine = ChoiceEngine()

    # Create event that requires mortal realm
    custom_event = ChoiceEvent(
        id="test_realm_event",
        name="Test Realm Event",
        description="Test",
        trigger=ChoiceTrigger(
            turn_min=1,
            turn_max=10,
            required_realms=["mortal"]
        ),
        choices=[
            ChoiceOption(id="opt1", text="Option 1")
        ]
    )

    engine.events.append(custom_event)

    rng = random.Random(42)
    eligible = engine.get_eligible_events(sample_state, rng)

    event_ids = [e.id for e in eligible]
    assert "test_realm_event" in event_ids


def test_choice_one_time_tracking(sample_state):
    """Test that one_time events are only triggered once"""
    engine = ChoiceEngine()

    custom_event = ChoiceEvent(
        id="test_onetime_event",
        name="Test OneTime Event",
        description="Test",
        trigger=ChoiceTrigger(turn_min=1, turn_max=10, one_time=True),
        choices=[
            ChoiceOption(id="opt1", text="Option 1")
        ]
    )

    engine.events.append(custom_event)

    rng = random.Random(42)

    # First check - should be eligible
    eligible1 = engine.get_eligible_events(sample_state, rng)
    event_ids1 = [e.id for e in eligible1]
    assert "test_onetime_event" in event_ids1

    # Mark as triggered
    engine._triggered_events.add("test_onetime_event")

    # Second check - should NOT be eligible
    eligible2 = engine.get_eligible_events(sample_state, rng)
    event_ids2 = [e.id for e in eligible2]
    assert "test_onetime_event" not in event_ids2


def test_choice_requirements_check(sample_state):
    """Test choice requirement validation"""
    engine = ChoiceEngine()

    # Create choice with stat requirement
    option_with_req = ChoiceOption(
        id="opt_hard",
        text="Hard Choice",
        requirements={
            "stat_min_ppm": {"constitution": 1200000}  # Requires 20% above baseline
        }
    )

    option_no_req = ChoiceOption(
        id="opt_easy",
        text="Easy Choice"
    )

    # Player has constitution = 1000000 (baseline)
    can_choose_hard, error = engine.check_choice_requirements(option_with_req, sample_state.player)
    assert not can_choose_hard
    assert "constitution" in error

    can_choose_easy, _ = engine.check_choice_requirements(option_no_req, sample_state.player)
    assert can_choose_easy


def test_choice_item_requirements(sample_state):
    """Test choice item requirement validation"""
    engine = ChoiceEngine()

    # Create choice with item requirement
    option_with_item = ChoiceOption(
        id="opt_item",
        text="Item Choice",
        requirements={
            "has_item": "rare_herbs",
            "min_quantity": 3
        }
    )

    # Player has herb:2, not rare_herbs:3
    can_choose, error = engine.check_choice_requirements(option_with_item, sample_state.player)
    assert not can_choose
    assert "rare_herbs" in error


def test_make_choice_event():
    """Test creating a ChoiceMade event"""
    engine = ChoiceEngine()

    # Use a valid event ID from loaded events
    first_event = engine.events[0]
    first_choice = first_event.choices[0]

    event = engine.make_choice(
        event_id=first_event.id,
        choice_id=first_choice.id,
        player_id="player",
        turn=10,
        timestamp="T10:00"
    )

    assert event is not None
    assert event.event_type.value == "CHOICE_MADE"
    assert event.payload.entity_id == "player"
    assert event.payload.event_id == first_event.id
    assert event.payload.choice_id == first_choice.id


def test_get_choice_outcomes():
    """Test retrieving choice outcomes"""
    engine = ChoiceEngine()

    # Get first event and first choice
    first_event = engine.events[0]
    first_choice = first_event.choices[0]

    outcomes = engine.get_choice_outcomes(first_event.id, first_choice.id)

    assert isinstance(outcomes, list)
    assert len(outcomes) > 0
    # Each outcome should have a 'type' field
    for outcome in outcomes:
        assert "type" in outcome


def test_trigger_event_creates_payload():
    """Test that trigger_event creates proper event"""
    engine = ChoiceEngine()

    first_event = engine.events[0]

    event = engine.trigger_event(
        event=first_event,
        player_id="player",
        turn=5,
        timestamp="T5:00"
    )

    assert event is not None
    assert event.event_type.value == "CHOICE_EVENT_TRIGGERED"
    assert event.payload.entity_id == "player"
    assert event.payload.event_id == first_event.id
    assert len(event.payload.choice_options) == len(first_event.choices)


def test_reset_triggered_events():
    """Test resetting triggered events"""
    engine = ChoiceEngine()

    # Add some triggered events
    engine._triggered_events.add("event1")
    engine._triggered_events.add("event2")

    assert len(engine._triggered_events) == 2

    engine.reset_triggered_events()

    assert len(engine._triggered_events) == 0
