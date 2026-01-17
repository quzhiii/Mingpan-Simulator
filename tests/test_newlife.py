"""Tests for New Life System - Phase C"""

import pytest
import json
from pathlib import Path
from xianxia.newlife.character import CharacterProfile, CharacterManager


@pytest.fixture
def character_manager(tmp_path):
    """Create a character manager with temp directory"""
    import tempfile
    import shutil

    # Create temp directory
    temp_dir = Path(tmp_path)

    # Mock the paths
    import xianxia.newlife.character as char_module
    original_get_saves_dir = char_module.get_saves_dir

    def mock_get_saves_dir():
        return temp_dir

    char_module.get_saves_dir = mock_get_saves_dir

    manager = CharacterManager()

    # Restore after test
    yield manager

    char_module.get_saves_dir = original_get_saves_dir


def test_character_profile_creation():
    """Test character profile dataclass"""
    profile = CharacterProfile(
        profile_id="test_id",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        world_seed=12345
    )

    assert profile.profile_id == "test_id"
    assert profile.current_realm == "mortal"
    assert profile.current_turn == 0


def test_character_profile_to_dict():
    """Test converting profile to dict"""
    profile = CharacterProfile(
        profile_id="test_id",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        world_seed=12345
    )

    data = profile.to_dict()

    assert data["profile_id"] == "test_id"
    assert "birth_info" in data
    assert "bazi" in data
    assert "innate_stats" in data


def test_character_profile_from_dict():
    """Test creating profile from dict"""
    data = {
        "profile_id": "test_id",
        "created_at": "2024-01-01T00:00:00",
        "birth_info": {
            "datetime": "2000-01-01T12:00:00",
            "timezone": "Asia/Shanghai",
            "city": "Beijing",
        },
        "bazi": {"day_master": "jia"},
        "innate_stats": {"constitution": 1000000},
        "constraints": [],
        "game_state": {
            "world_seed": 12345,
            "current_turn": 0,
            "current_realm": "mortal"
        }
    }

    profile = CharacterProfile.from_dict(data)

    assert profile.profile_id == "test_id"
    assert profile.city == "Beijing"
    assert profile.innate_stats["constitution"] == 1000000


def test_character_manager_init(character_manager):
    """Test character manager initialization"""
    assert character_manager.profiles_dir.exists()


def test_character_manager_generate_id(character_manager):
    """Test profile ID generation"""
    id1 = character_manager.generate_profile_id("2000-01-01T00:00:00", "Beijing")
    id2 = character_manager.generate_profile_id("2000-01-01T00:00:01", "Beijing")

    # IDs should be unique
    assert id1 != id2
    assert len(id1) == 32  # BLAKE2b with digest_size=16


def test_character_manager_save_and_load(character_manager):
    """Test saving and loading profile"""
    # Create a simple profile (without actual metaphysics calculation)
    profile = CharacterProfile(
        profile_id="test_save",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        world_seed=12345
    )

    # Save
    character_manager.save_profile(profile)

    # Load
    loaded = character_manager.load_profile("test_save")

    assert loaded is not None
    assert loaded.profile_id == "test_save"
    assert loaded.city == "Beijing"


def test_character_manager_load_default(character_manager):
    """Test loading default profile"""
    profile = CharacterProfile(
        profile_id="default_test",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        world_seed=12345
    )

    character_manager.save_profile(profile)

    # Load without specifying ID
    loaded = character_manager.load_profile(None)

    assert loaded is not None
    assert loaded.profile_id == "default_test"


def test_character_manager_list_profiles(character_manager):
    """Test listing profiles"""
    # Create multiple profiles
    for i in range(3):
        profile = CharacterProfile(
            profile_id=f"test_list_{i}",
            created_at=f"2024-01-0{i+1}T00:00:00",
            birth_datetime="2000-01-01T12:00:00",
            timezone="Asia/Shanghai",
            city="Beijing",
            bazi_result={"day_master": "jia"},
            innate_stats={"constitution": 1000000},
            constraints=[],
            world_seed=12345 + i
        )
        character_manager.save_profile(profile)

    profiles = character_manager.list_profiles()

    assert len(profiles) == 3


def test_character_manager_delete_profile(character_manager):
    """Test deleting profile"""
    profile = CharacterProfile(
        profile_id="test_delete",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        world_seed=12345
    )

    character_manager.save_profile(profile)

    # Verify exists
    assert character_manager.load_profile("test_delete") is not None

    # Delete
    result = character_manager.delete_profile("test_delete")

    assert result is True

    # Verify deleted
    assert character_manager.load_profile("test_delete") is None


def test_character_profile_reincarnation_fields():
    """Test reincarnation fields in profile"""
    profile = CharacterProfile(
        profile_id="reincarnation_test",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        previous_life_id="previous_life_123",
        inherited_stats={"spirit": 1050000},
        inherited_karma={"virtue": 300000},
        memory_retention=True,
        world_seed=12345
    )

    assert profile.previous_life_id == "previous_life_123"
    assert profile.memory_retention is True
    assert profile.inherited_stats["spirit"] == 1050000


def test_character_profile_to_dict_with_reincarnation():
    """Test converting profile with reincarnation to dict"""
    profile = CharacterProfile(
        profile_id="reincarnation_test",
        created_at="2024-01-01T00:00:00",
        birth_datetime="2000-01-01T12:00:00",
        timezone="Asia/Shanghai",
        city="Beijing",
        bazi_result={"day_master": "jia"},
        innate_stats={"constitution": 1000000},
        constraints=[],
        previous_life_id="previous_life_123",
        inherited_stats={"spirit": 1050000},
        inherited_karma={"virtue": 300000},
        memory_retention=True,
        world_seed=12345
    )

    data = profile.to_dict()

    assert "reincarnation" in data
    assert data["reincarnation"]["previous_life_id"] == "previous_life_123"
    assert data["reincarnation"]["memory_retention"] is True


def test_character_profile_from_dict_with_reincarnation():
    """Test creating profile with reincarnation from dict"""
    data = {
        "profile_id": "reincarnation_test",
        "created_at": "2024-01-01T00:00:00",
        "birth_info": {
            "datetime": "2000-01-01T12:00:00",
            "timezone": "Asia/Shanghai",
            "city": "Beijing",
        },
        "bazi": {"day_master": "jia"},
        "innate_stats": {"constitution": 1000000},
        "constraints": [],
        "reincarnation": {
            "previous_life_id": "previous_life_123",
            "inherited_stats": {"spirit": 1050000},
            "inherited_karma": {"virtue": 300000},
            "memory_retention": True
        },
        "game_state": {
            "world_seed": 12345,
            "current_turn": 0,
            "current_realm": "mortal"
        }
    }

    profile = CharacterProfile.from_dict(data)

    assert profile.previous_life_id == "previous_life_123"
    assert profile.memory_retention is True
    assert profile.inherited_stats["spirit"] == 1050000


def test_reincarnated_character_without_previous():
    """Test creating reincarnated character without previous life"""
    data = {
        "profile_id": "normal_test",
        "created_at": "2024-01-01T00:00:00",
        "birth_info": {
            "datetime": "2000-01-01T12:00:00",
            "timezone": "Asia/Shanghai",
            "city": "Beijing",
        },
        "bazi": {"day_master": "jia"},
        "innate_stats": {"constitution": 1000000},
        "constraints": [],
        "game_state": {
            "world_seed": 12345,
            "current_turn": 0,
            "current_realm": "mortal"
        }
    }

    profile = CharacterProfile.from_dict(data)

    assert profile.previous_life_id is None
    assert profile.memory_retention is False
    assert len(profile.inherited_stats) == 0
