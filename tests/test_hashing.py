"""测试 StateHash 计算"""

import pytest
from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash, compute_hash_from_dict, compute_hash_from_string
from xianxia.engine.events.models import create_move_event, create_item_acquired_event, create_combat_damage_event


def test_compute_state_hash_basic():
    """测试基本的 StateHash 计算"""
    state = WorldState(
        world_seed=12345,
        turn_count=0,
        player=EntityState(
            entity_id="player_1",
            name="TestPlayer"
        )
    )
    hash_value = compute_state_hash(state)
    assert isinstance(hash_value, str)
    assert len(hash_value) == 64  # BLAKE2b hex digest (32 bytes = 64 hex chars)


def test_state_hash_deterministic():
    """测试 StateHash 确定性（相同状态产生相同哈希）"""
    state1 = WorldState(
        world_seed=12345,
        turn_count=0,
        player=EntityState(
            entity_id="player_1",
            name="TestPlayer"
        )
    )
    state2 = WorldState(
        world_seed=12345,
        turn_count=0,
        player=EntityState(
            entity_id="player_1",
            name="TestPlayer"
        )
    )
    hash1 = compute_state_hash(state1)
    hash2 = compute_state_hash(state2)
    assert hash1 == hash2


def test_state_hash_sensitive_to_changes():
    """测试 StateHash 对状态变化敏感"""
    state1 = WorldState(
        world_seed=12345,
        turn_count=0,
        player=EntityState(
            entity_id="player_1",
            name="TestPlayer"
        )
    )
    state2 = WorldState(
        world_seed=12345,
        turn_count=1,  # 不同的 turn_count
        player=EntityState(
            entity_id="player_1",
            name="TestPlayer"
        )
    )
    hash1 = compute_state_hash(state1)
    hash2 = compute_state_hash(state2)
    assert hash1 != hash2


def test_compute_hash_from_dict():
    """测试从字典计算哈希"""
    data = {"a": 1, "b": 2}
    hash_value = compute_hash_from_dict(data)
    assert isinstance(hash_value, str)
    assert len(hash_value) == 64


def test_compute_hash_from_string():
    """测试从字符串计算哈希"""
    hash_value = compute_hash_from_string("test string")
    assert isinstance(hash_value, str)
    assert len(hash_value) == 64


def test_hash_dict_key_order_independent():
    """测试字典键顺序不影响哈希值"""
    hash1 = compute_hash_from_dict({"a": 1, "b": 2, "c": 3})
    hash2 = compute_hash_from_dict({"c": 3, "a": 1, "b": 2})
    assert hash1 == hash2


# ==================== 事件哈希测试 ====================

def test_event_hash_deterministic():
    """测试事件哈希确定性"""
    event1 = create_move_event("player_1", "origin", "forest", turn=1, timestamp="2024-01-01T00:00:00")
    event2 = create_move_event("player_1", "origin", "forest", turn=1, timestamp="2024-01-01T00:00:00")
    hash1 = compute_hash_from_dict(event1.model_dump(mode="json", exclude_none=True))
    hash2 = compute_hash_from_dict(event2.model_dump(mode="json", exclude_none=True))
    assert hash1 == hash2


def test_event_hash_sensitive_to_changes():
    """测试事件哈希对变化敏感"""
    event1 = create_move_event("player_1", "origin", "forest", turn=1, timestamp="2024-01-01T00:00:00")
    event2 = create_move_event("player_1", "origin", "mountain", turn=1, timestamp="2024-01-01T00:00:00")  # 不同目的地
    hash1 = compute_hash_from_dict(event1.model_dump(mode="json", exclude_none=True))
    hash2 = compute_hash_from_dict(event2.model_dump(mode="json", exclude_none=True))
    assert hash1 != hash2


def test_event_serialization_roundtrip():
    """测试事件序列化往返"""
    original = create_combat_damage_event(
        target_id="enemy_1",
        damage_amount=50000,
        damage_type="physical",
        source_id="player_1",
        is_critical=True,
        turn=5,
        timestamp="2024-01-01T00:00:00"
    )
    # 序列化
    data = original.model_dump(mode="json", exclude_none=True)
    # 反序列化
    from xianxia.engine.events.models import GameEvent
    restored = GameEvent(**data)
    assert restored.event_type == original.event_type
    assert restored.payload.damage_amount == 50000
