"""Tests for Reincarnation System - Phase B"""

import pytest
import random
from xianxia.reincarnation.manager import ReincarnationManager, DeathContext, RebirthResult
from xianxia.reincarnation.config import (
    KARMA_TO_REALM,
    REALM_NAMES,
    DEFAULT_BARDO_DURATION,
    determine_realm_from_karma,
    get_realm_name,
    calculate_inherited_stats,
    INHERITANCE_RATES,
)


@pytest.fixture
def reincarnation_manager() -> ReincarnationManager:
    """Create a reincarnation manager"""
    return ReincarnationManager()


@pytest.fixture
def sample_death_context() -> dict:
    """Sample death context data"""
    return {
        "cause": "combat",
        "killer_id": "bandit",
        "turn": 100,
        "realm": "qi_condensation",
        "karma": {
            "anger": 100000,
            "greed": 200000,
            "ignorance": 50000,
            "jealousy": 150000,
            "pride": 100000,
            "virtue": 400000,
        },
        "innate_stats": {
            "constitution": 1100000,
            "spirit": 1050000,
            "strength": 1000000,
            "agility": 1000000,
            "perception": 1000000,
        }
    }


def test_karma_to_realm_mapping():
    """Test karma to realm mapping"""
    assert KARMA_TO_REALM["anger"] == "hell"
    assert KARMA_TO_REALM["greed"] == "hungry_ghost"
    assert KARMA_TO_REALM["virtue"] == "human"


def test_realm_names():
    """Test realm display names"""
    assert "Hell" in get_realm_name("hell")
    assert "Human" in get_realm_name("human")


def test_determine_realm_from_karma_dominant_virtue():
    """Test realm determination with dominant virtue"""
    karma = {
        "anger": 100000,
        "greed": 100000,
        "ignorance": 100000,
        "jealousy": 100000,
        "pride": 100000,
        "virtue": 600000,  # Dominant
    }
    realm = determine_realm_from_karma(karma)
    assert realm == "human"


def test_determine_realm_from_karma_dominant_anger():
    """Test realm determination with dominant anger"""
    karma = {
        "anger": 700000,
        "greed": 100000,
        "ignorance": 100000,
        "jealousy": 100000,
        "pride": 100000,
        "virtue": 100000,
    }
    realm = determine_realm_from_karma(karma)
    assert realm == "hell"


def test_determine_realm_from_karma_balanced():
    """Test realm determination with balanced karma"""
    karma = {k: 100000 for k in KARMA_TO_REALM.keys()}
    realm = determine_realm_from_karma(karma)
    # Should default to human when balanced
    assert realm == "human"


def test_calculate_inherited_stats():
    """Test stat inheritance calculation"""
    old_stats = {
        "constitution": 1200000,  # 20% above baseline
        "spirit": 800000,         # 20% below baseline
    }
    old_karma = {"virtue": 500000}

    new_stats = calculate_inherited_stats(old_stats, old_karma)

    # New stats should be influenced by old stats but near baseline
    # 20% of 200k = 40k bonus carried over
    # So constitution should be around 1040k (1000k + 40k +/- variation)
    assert 900000 <= new_stats["constitution"] <= 1100000
    assert 900000 <= new_stats["spirit"] <= 1100000


def test_process_death(reincarnation_manager, sample_death_context):
    """Test death processing"""
    context = reincarnation_manager.process_death(
        cause=sample_death_context["cause"],
        killer_id=sample_death_context["killer_id"],
        turn=sample_death_context["turn"],
        realm=sample_death_context["realm"],
        karma=sample_death_context["karma"],
        innate_stats=sample_death_context["innate_stats"]
    )

    assert isinstance(context, DeathContext)
    assert context.cause == "combat"
    assert context.turn == 100
    assert context.realm_at_death == "qi_condensation"

    # Bardo state should be created
    assert reincarnation_manager.bardo_state is not None
    assert reincarnation_manager.is_in_bardo


def test_bardo_available_realms(reincarnation_manager, sample_death_context):
    """Test available realms in bardo"""
    reincarnation_manager.process_death(**sample_death_context)

    available = reincarnation_manager.bardo_state.suggested_realms

    # Should have at least human realm
    assert "human" in available

    # With dominant virtue, human should be available
    assert len(available) >= 1


def test_choose_realm(reincarnation_manager, sample_death_context):
    """Test realm choice for rebirth"""
    reincarnation_manager.process_death(**sample_death_context)

    rng = random.Random(42)
    result = reincarnation_manager.choose_realm("human", rng)

    assert isinstance(result, RebirthResult)
    assert result.new_realm == "human"
    assert "constitution" in result.new_innate_stats
    assert "virtue" in result.new_karma


def test_choose_invalid_realm(reincarnation_manager, sample_death_context):
    """Test choosing invalid realm raises error"""
    reincarnation_manager.process_death(**sample_death_context)

    with pytest.raises(ValueError):
        reincarnation_manager.choose_realm("invalid_realm", random.Random(42))


def test_choose_realm_without_death(reincarnation_manager):
    """Test choosing realm without death raises error"""
    with pytest.raises(RuntimeError):
        reincarnation_manager.choose_realm("human", random.Random(42))


def test_bardo_turns_decrement(reincarnation_manager, sample_death_context):
    """Test bardo turns decrement"""
    reincarnation_manager.process_death(**sample_death_context)

    initial_turns = reincarnation_manager.bardo_state.turns_remaining
    reincarnation_manager.decrement_bardo_turns()

    assert reincarnation_manager.bardo_state.turns_remaining == initial_turns - 1


def test_bardo_display(reincarnation_manager, sample_death_context):
    """Test bardo display formatting"""
    reincarnation_manager.process_death(**sample_death_context)

    display = reincarnation_manager.format_bardo_display()

    assert "BARDO STATE" in display
    assert "Available Realms" in display
    assert "human" in display.lower()


def test_rebirth_display(reincarnation_manager, sample_death_context):
    """Test rebirth display formatting"""
    reincarnation_manager.process_death(**sample_death_context)

    rng = random.Random(42)
    result = reincarnation_manager.choose_realm("human", rng)

    display = reincarnation_manager.format_rebirth_display(result)

    assert "REBIRTH" in display
    assert "Human" in display
    assert "Inheritance" in display


def test_clear_bardo(reincarnation_manager, sample_death_context):
    """Test clearing bardo state"""
    reincarnation_manager.process_death(**sample_death_context)

    assert reincarnation_manager.is_in_bardo

    reincarnation_manager.clear_bardo()

    assert not reincarnation_manager.is_in_bardo
    assert reincarnation_manager.bardo_state is None


def test_memory_retention_randomness(reincarnation_manager, sample_death_context):
    """Test memory retention is random but deterministic with seed"""
    reincarnation_manager.process_death(**sample_death_context)

    # Different seeds may give different results
    rng1 = random.Random(1)
    rng2 = random.Random(999)

    result1 = reincarnation_manager.choose_realm("human", rng1)
    reincarnation_manager.process_death(**sample_death_context)
    result2 = reincarnation_manager.choose_realm("human", rng2)

    # Results could be same or different, but both should be valid
    assert isinstance(result1.memory_retention, bool)
    assert isinstance(result2.memory_retention, bool)


def test_custom_bardo_duration():
    """Test custom bardo duration"""
    manager = ReincarnationManager(bardo_duration=5)

    sample = {
        "cause": "old_age",
        "killer_id": None,
        "turn": 200,
        "realm": "mortal",
        "karma": {"virtue": 300000},
        "innate_stats": {"constitution": 1000000}
    }

    manager.process_death(**sample)

    assert manager.bardo_state.turns_remaining == 5


def test_dominant_anger_karma_leads_to_hell():
    """Test that dominant anger leads to hell realm"""
    karma = {
        "anger": 800000,
        "greed": 100000,
        "ignorance": 100000,
        "jealousy": 100000,
        "pride": 100000,
        "virtue": 100000,
    }

    realm = determine_realm_from_karma(karma)
    assert realm == "hell"


def test_high_virtue_special_body():
    """Test high virtue grants special body type"""
    manager = ReincarnationManager()

    sample = {
        "cause": "cultivation_failure",
        "killer_id": None,
        "turn": 150,
        "realm": "core_formation",
        "karma": {"virtue": 900000},  # 90% virtue
        "innate_stats": {"constitution": 1000000}
    }

    manager.process_death(**sample)
    rng = random.Random(42)
    result = manager.choose_realm("human", rng)

    # High virtue should grant special body
    assert result.body_type in ["spiritual_root", "talented"]


def test_karma_fully_carried_over(reincarnation_manager, sample_death_context):
    """Test that karma is fully carried over"""
    reincarnation_manager.process_death(**sample_death_context)

    original_karma = sample_death_context["karma"].copy()

    rng = random.Random(42)
    result = reincarnation_manager.choose_realm("human", rng)

    # Karma should be identical
    for karma_type, value in original_karma.items():
        assert result.new_karma[karma_type] == value


def test_inheritance_rates():
    """Test inheritance rates are defined"""
    assert "innate_stats" in INHERITANCE_RATES
    assert "karma_vector" in INHERITANCE_RATES
    assert "constraints" in INHERITANCE_RATES

    # Karma should be fully carried over
    assert INHERITANCE_RATES["karma_vector"] == 1000000

    # Constraints should not carry over
    assert INHERITANCE_RATES["constraints"] == 0
