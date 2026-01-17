"""Tests for reincarnation bridge system."""

import sys
sys.path.insert(0, 'src')

from xianxia.content.bridge import (
    ReincarnationBridge,
    ReincarnationPath,
    Chapter,
    KarmicImprint,
    create_reincarnation_bridge,
    CHAPTER_TRANSITIONS,
)


def test_reincarnation_path():
    """Test reincarnation path enum."""
    assert ReincarnationPath.DEATH.value == "death"
    assert ReincarnationPath.AWAKENING.value == "awakening"


def test_chapter_enum():
    """Test chapter enum."""
    assert Chapter.REAL_WORLD.value == "real_world"
    assert Chapter.BARDO.value == "bardo"
    assert Chapter.XIANXIA.value == "xianxia"


def test_bridge_creation():
    """Test creating a reincarnation bridge."""
    bridge = create_reincarnation_bridge(12345)
    assert bridge.world_seed == 12345
    assert bridge._current_chapter == Chapter.REAL_WORLD


def test_death_trigger():
    """Test death triggering conditions."""
    bridge = create_reincarnation_bridge(12345)

    # HP <= 0 should trigger
    assert bridge.check_death_trigger(0, 10, {}) is True
    assert bridge.check_death_trigger(-100, 10, {}) is True

    # Positive HP should not trigger
    assert bridge.check_death_trigger(100, 10, {}) is False

    # High virtue might trigger awakening
    result = bridge.check_death_trigger(100, 25, {"virtue": 900000})
    # It's random, so just check it returns a boolean
    assert isinstance(result, bool)


def test_trigger_path():
    """Test determining trigger path."""
    bridge = create_reincarnation_bridge(12345)

    # Death HP -> DEATH path
    assert bridge.get_trigger_path(0) == ReincarnationPath.DEATH
    assert bridge.get_trigger_path(-100) == ReincarnationPath.DEATH

    # Positive HP -> AWAKENING path (if triggered)
    assert bridge.get_trigger_path(100) == ReincarnationPath.AWAKENING


def test_enter_bardo():
    """Test entering bardo state."""
    bridge = create_reincarnation_bridge(12345)

    death_context = {
        "path": ReincarnationPath.DEATH,
        "turn": 50,
        "hp": 0
    }

    bardo_state = bridge.enter_bardo(death_context)

    assert bardo_state["chapter"] == Chapter.BARDO
    assert bardo_state["turns_remaining"] == 3
    assert "message" in bardo_state
    assert bridge.is_in_bardo() is True


def test_available_realms():
    """Test getting available realms based on karma."""
    bridge = create_reincarnation_bridge(12345)

    # High anger -> hell realm
    karma = {"anger": 800000, "virtue": 100000, "greed": 100000}
    realms = bridge.get_available_realms(karma)

    assert len(realms) > 0
    # Should have hell and human (cultivator is special)
    realm_ids = [r["id"] for r in realms]
    assert "hell" in realm_ids
    assert "human" in realm_ids
    assert "cultivator" in realm_ids


def test_available_imprints():
    """Test getting available imprints."""
    bridge = create_reincarnation_bridge(12345)

    # High virtue should unlock virtue-based imprints
    karma = {"virtue": 900000, "anger": 100000}
    imprints = bridge.get_available_imprints(karma)

    # Should return exactly 3 imprints
    assert len(imprints) == 3

    # All should be KarmicImprint instances
    for imprint in imprints:
        assert isinstance(imprint, KarmicImprint)
        assert imprint.id is not None
        assert imprint.name is not None


def test_select_imprint():
    """Test selecting an imprint."""
    bridge = create_reincarnation_bridge(12345)

    imprint = bridge.select_imprint("virtue_heart")
    assert imprint.id == "virtue_heart"
    assert imprint.name == "善心印记"
    assert bridge._selected_imprint == imprint


def test_transition_to_xianxia():
    """Test transitioning to xianxia world."""
    bridge = create_reincarnation_bridge(12345)

    # First enter bardo
    bridge.enter_bardo({"path": ReincarnationPath.DEATH})

    # Then transition
    new_state = bridge.transition_to_xianxia("cultivator", "virtue_heart")

    assert new_state["chapter"] == Chapter.XIANXIA
    assert new_state["realm"] == "cultivator"
    assert new_state["imprint"]["id"] == "virtue_heart"
    assert bridge.get_current_chapter() == Chapter.XIANXIA
    assert bridge.is_in_bardo() is False


def test_advance_bardo_turn():
    """Test advancing turns in bardo."""
    bridge = create_reincarnation_bridge(12345)

    # Enter bardo
    bridge.enter_bardo({"path": ReincarnationPath.DEATH})

    # Advance first turn
    result = bridge.advance_bardo_turn()
    assert result["turns_remaining"] == 2

    # Advance second turn
    result = bridge.advance_bardo_turn()
    assert result["turns_remaining"] == 1

    # Advance third turn - should signal bardo ending
    result = bridge.advance_bardo_turn()
    assert result["bardo_ending"] is True


def test_chapter_transitions():
    """Test chapter transition configuration."""
    assert "real_world_to_bardo" in CHAPTER_TRANSITIONS
    assert "bardo_to_xianxia" in CHAPTER_TRANSITIONS
    assert "real_world_to_xianxia_direct" in CHAPTER_TRANSITIONS

    transition = CHAPTER_TRANSITIONS["bardo_to_xianxia"]
    assert transition["title"] == "轮回转世"
    assert transition["overlay"] is True
    assert transition["animation"] == "seal_stamp"


def test_imprint_data():
    """Test imprint data structure."""
    from xianxia.content.bridge import IMPRINTS

    assert len(IMPRINTS) >= 6

    # Check virtue_heart imprint
    virtue_imprint = next(i for i in IMPRINTS if i.id == "virtue_heart")
    assert virtue_imprint.name == "善心印记"
    assert "karma_virtue" in virtue_imprint.effects
    assert virtue_imprint.rarity == "common"

    # Check legendary imprint exists
    legendary_imprints = [i for i in IMPRINTS if i.rarity == "legendary"]
    assert len(legendary_imprints) >= 2


if __name__ == "__main__":
    print("Running reincarnation bridge tests...")
    test_reincarnation_path()
    print("  [OK] Reincarnation path")
    test_chapter_enum()
    print("  [OK] Chapter enum")
    test_bridge_creation()
    print("  [OK] Bridge creation")
    test_death_trigger()
    print("  [OK] Death trigger")
    test_trigger_path()
    print("  [OK] Trigger path")
    test_enter_bardo()
    print("  [OK] Enter bardo")
    test_available_realms()
    print("  [OK] Available realms")
    test_available_imprints()
    print("  [OK] Available imprints")
    test_select_imprint()
    print("  [OK] Select imprint")
    test_transition_to_xianxia()
    print("  [OK] Transition to xianxia")
    test_advance_bardo_turn()
    print("  [OK] Advance bardo turn")
    test_chapter_transitions()
    print("  [OK] Chapter transitions")
    test_imprint_data()
    print("  [OK] Imprint data")
    print("\nAll tests passed!")
