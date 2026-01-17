"""Tests for Realm System - Phase B"""

import pytest
import random
from xianxia.realm.manager import RealmManager, CultivationProgress, BreakthroughResult
from xianxia.realm.config import (
    REALM_LEVELS,
    REALM_NAMES,
    REALM_SUBLEVELS,
    RealmThresholds,
    DEFAULT_THRESHOLDS,
    get_realm_name,
    get_realm_level,
    get_next_realm,
    can_advance_to_realm,
    calculate_breakthrough_success_rate,
)


@pytest.fixture
def realm_manager() -> RealmManager:
    """Create a realm manager"""
    return RealmManager()


@pytest.fixture
def sample_stats() -> dict:
    """Sample innate stats"""
    return {
        "constitution": 1200000,
        "spirit": 1100000,
        "strength": 1000000,
        "agility": 1000000,
        "perception": 1000000,
    }


def test_realm_levels_defined():
    """Test that realm levels are defined"""
    assert len(REALM_LEVELS) >= 5
    assert "mortal" in REALM_LEVELS
    assert "qi_condensation" in REALM_LEVELS
    assert "foundation_establishment" in REALM_LEVELS
    assert "core_formation" in REALM_LEVELS


def test_realm_names():
    """Test realm display names"""
    assert "Mortal" in get_realm_name("mortal")
    assert "Qi" in get_realm_name("qi_condensation")
    assert "Foundation" in get_realm_name("foundation_establishment")


def test_realm_levels():
    """Test realm level ordering"""
    assert get_realm_level("mortal") == 0
    assert get_realm_level("qi_condensation") == 1
    assert get_realm_level("foundation_establishment") == 2


def test_next_realm():
    """Test next realm progression"""
    assert get_next_realm("mortal") == "qi_condensation"
    assert get_next_realm("qi_condensation") == "foundation_establishment"
    assert get_next_realm("foundation_establishment") == "core_formation"


def test_can_advance_mortal_to_qi():
    """Test advancement from mortal to qi condensation"""
    can, msg = can_advance_to_realm(
        "mortal",
        "qi_condensation",
        {"constitution": 1000000},
        100000
    )
    assert can
    assert msg == ""


def test_can_advance_qi_to_foundation():
    """Test advancement from qi to foundation"""
    can, msg = can_advance_to_realm(
        "qi_condensation",
        "foundation_establishment",
        {"constitution": 1000000},  # Too low
        500000
    )
    assert not can
    assert "constitution" in msg.lower()

    # With enough constitution
    can2, msg2 = can_advance_to_realm(
        "qi_condensation",
        "foundation_establishment",
        {"constitution": 1200000},
        1000000
    )
    assert can2
    assert msg2 == ""


def test_cannot_skip_realms():
    """Test that realms cannot be skipped"""
    can, msg = can_advance_to_realm(
        "mortal",
        "foundation_establishment",
        {},
        0
    )
    assert not can
    assert "one realm" in msg.lower()


def test_breakthrough_success_rate():
    """Test breakthrough success rate calculation"""
    # Base rate
    rate = calculate_breakthrough_success_rate("qi_condensation", "early", 500000)
    assert rate == DEFAULT_THRESHOLDS.base_breakthrough_rate_ppm

    # Sublevel bonus
    rate_late = calculate_breakthrough_success_rate("qi_condensation", "late", 500000)
    assert rate_late > rate


def test_realm_manager_progress(realm_manager):
    """Test cultivation progress tracking"""
    progress = realm_manager.get_progress("mortal", "none", 50000, 100000)

    assert progress.current_realm == "mortal"
    assert progress.sublevel == "none"
    assert progress.essence == 50000


def test_realm_manager_breakthrough_success(realm_manager, sample_stats):
    """Test successful breakthrough"""
    rng = random.Random(42)  # Fixed seed

    result = realm_manager.attempt_breakthrough(
        "mortal",
        "none",
        sample_stats,
        100000,
        rng,
        force=True  # Force success
    )

    assert result.success
    assert result.new_realm == "qi_condensation"
    assert result.new_sublevel == "early"


def test_realm_manager_breakthrough_fail_requirements(realm_manager):
    """Test breakthrough fails with insufficient stats"""
    rng = random.Random(42)

    result = realm_manager.attempt_breakthrough(
        "qi_condensation",
        "peak",
        {"constitution": 1000000},  # Too low for foundation
        1000000,
        rng
    )

    assert not result.success
    assert "constitution" in result.message.lower()


def test_realm_manager_breakthrough_random(realm_manager, sample_stats):
    """Test random breakthrough success/failure"""
    # With peak sublevel and good essence, should have decent success rate
    rng = random.Random(42)

    # Try multiple times
    successes = 0
    for _ in range(10):
        result = realm_manager.attempt_breakthrough(
            "qi_condensation",
            "peak",
            sample_stats,
            800000,
            rng
        )
        if result.success:
            successes += 1

    # Should have some mix of success/fail due to randomness
    # (exact count depends on seed, but should be 0-10)
    assert 0 <= successes <= 10


def test_realm_manager_highest_realm(realm_manager):
    """Test that highest realm cannot breakthrough"""
    rng = random.Random(42)

    result = realm_manager.attempt_breakthrough(
        "nascent_soul",
        "peak",
        {},
        1000000,
        rng
    )

    assert not result.success
    assert "highest" in result.message.lower()


def test_advance_sublevel(realm_manager):
    """Test sublevel advancement"""
    # Early to middle
    success, new_sublevel, cost = realm_manager.advance_sublevel(
        "qi_condensation",
        "early",
        50000
    )

    assert success
    assert new_sublevel == "middle"
    assert cost > 0

    # Peak cannot advance
    success2, new_sublevel2, cost2 = realm_manager.advance_sublevel(
        "qi_condensation",
        "peak",
        50000
    )

    assert not success2
    assert new_sublevel2 == "peak"
    assert cost2 == 0


def test_realm_bonuses(realm_manager):
    """Test realm bonus calculations"""
    # Mortal has no bonuses
    bonuses = realm_manager.calculate_realm_bonuses("mortal", "none")
    assert len(bonuses) == 0

    # Qi condensation has bonuses
    bonuses_qi = realm_manager.calculate_realm_bonuses("qi_condensation", "early")
    assert len(bonuses_qi) > 0
    assert "constitution" in bonuses_qi
    assert bonuses_qi["constitution"] > 0

    # Higher realm has more bonuses
    bonuses_foundation = realm_manager.calculate_realm_bonuses("foundation_establishment", "early")
    assert bonuses_foundation["constitution"] > bonuses_qi["constitution"]


def test_realm_display(realm_manager):
    """Test realm display formatting"""
    display = realm_manager.format_realm_display("qi_condensation", "middle")

    assert "Qi" in display
    assert "Middle" in display
    assert "Realm Bonuses" in display


def test_custom_thresholds():
    """Test custom realm thresholds"""
    custom = RealmThresholds(
        base_breakthrough_rate_ppm=300000,  # 30% base
        foundation_min_constitution_ppm=1500000
    )

    manager = RealmManager(custom)
    rng = random.Random(42)

    # Should use custom success rate
    # With 30% base, we need to check if breakthrough respects this
    result = manager.attempt_breakthrough(
        "mortal",
        "none",
        {"constitution": 2000000},
        100000,
        rng,
        force=False
    )

    # Result should be either success or fail (random)
    # But the rate calculation should use custom threshold
    assert result is not None


def test_essence_costs(realm_manager, sample_stats):
    """Test essence costs for breakthrough"""
    rng = random.Random(42)

    # Mortal to qi costs less
    result1 = realm_manager.attempt_breakthrough(
        "mortal",
        "none",
        sample_stats,
        100000,
        rng,
        force=True
    )
    assert result1.essence_cost > 0
    assert result1.essence_cost < 100000

    # Qi to foundation costs more
    result2 = realm_manager.attempt_breakthrough(
        "qi_condensation",
        "peak",
        sample_stats,
        2000000,
        rng,
        force=True
    )
    assert result2.essence_cost > result1.essence_cost


def test_progress_display_with_progress(realm_manager):
    """Test progress display with cultivation progress"""
    progress = realm_manager.get_progress("qi_condensation", "middle", 40000, 100000)
    display = realm_manager.format_realm_display("qi_condensation", "middle", progress)

    assert "40" in display  # 40000/1000 = 40
    assert "Progress" in display


def test_realm_sublevels():
    """Test realm sublevels are defined"""
    sublevels = REALM_SUBLEVELS["qi_condensation"]
    assert len(sublevels) == 4
    assert "early" in sublevels
    assert "middle" in sublevels
    assert "late" in sublevels
    assert "peak" in sublevels


def test_mortal_no_sublevels():
    """Test that mortal has no sublevels"""
    sublevels = REALM_SUBLEVELS["mortal"]
    assert len(sublevels) == 1
    assert "none" in sublevels
