"""测试回放和 StateHash 一致性"""

import pytest
from xianxia.engine.state import WorldState, EntityState, Clock
from xianxia.engine.hashing import compute_state_hash
from xianxia.engine.queue import EventQueue, process_events
from xianxia.engine.events.models import (
    create_move_event,
    create_item_acquired_event,
    create_combat_damage_event,
    create_turn_end_event,
    create_game_start_event,
)
from xianxia.engine.events.event_types import EventType


def _create_initial_state(seed: int = 12345) -> WorldState:
    """创建初始状态"""
    return WorldState(
        world_seed=seed,
        turn_count=0,
        player=EntityState(
            entity_id="player_1",
            name="TestPlayer",
            hp=100000,
            max_hp=100000,
        )
    )


def test_single_move_event():
    """测试单个移动事件"""
    state = _create_initial_state()
    event = create_move_event("player_1", "origin", "forest", turn=1, timestamp="2024-01-01T00:00:00")

    queue = EventQueue()
    queue.enqueue(event)
    new_state, event_log = queue.process(state)

    assert new_state.player.location == "forest"
    assert len(event_log) == 1
    assert event_log[0].event_type == EventType.LOCATION_MOVE


def test_item_acquired_event():
    """测试物品获取事件"""
    state = _create_initial_state()
    event = create_item_acquired_event(
        "player_1",
        "sword",
        1,
        source="loot",
        turn=1,
        timestamp="2024-01-01T00:00:00"
    )

    queue = EventQueue()
    queue.enqueue(event)
    new_state, _ = queue.process(state)

    assert new_state.player.inventory.get("sword") == 1


def test_combat_damage_event():
    """测试战斗伤害事件"""
    state = _create_initial_state()
    event = create_combat_damage_event(
        "player_1",
        30000,  # 30 damage
        "physical",
        source_id="enemy_1",
        turn=1,
        timestamp="2024-01-01T00:00:00"
    )

    queue = EventQueue()
    queue.enqueue(event)
    new_state, event_log = queue.process(state)

    assert new_state.player.hp == 70000  # 100000 - 30000
    assert len(event_log) == 1


def test_multiple_events():
    """测试多个事件的顺序处理"""
    state = _create_initial_state()

    events = [
        create_move_event("player_1", "origin", "forest", turn=1, timestamp="2024-01-01T00:00:00"),
        create_item_acquired_event("player_1", "herb", 5, source="gather", turn=1, timestamp="2024-01-01T00:00:01"),
        create_turn_end_event(1),
    ]

    queue = EventQueue()
    queue.extend(events)
    new_state, event_log = queue.process(state)

    assert new_state.player.location == "forest"
    assert new_state.player.inventory.get("herb") == 5
    assert len(event_log) == 3


def test_replay_produces_same_hash():
    """测试回放产生相同的 StateHash"""
    # 第一次运行
    state1 = _create_initial_state(12345)
    events = [
        create_move_event("player_1", "origin", "forest", turn=1, timestamp="2024-01-01T00:00:00"),
        create_item_acquired_event("player_1", "sword", 1, turn=2, timestamp="2024-01-01T00:01:00"),
        create_combat_damage_event("player_1", 20000, "physical", turn=3, timestamp="2024-01-01T00:02:00"),
    ]

    queue1 = EventQueue()
    queue1.extend(events)
    final_state1, _ = queue1.process(state1)
    hash1 = compute_state_hash(final_state1)

    # 第二次运行（回放）
    state2 = _create_initial_state(12345)
    queue2 = EventQueue()
    queue2.extend(events)
    final_state2, _ = queue2.process(state2)
    hash2 = compute_state_hash(final_state2)

    # 哈希应该完全一致
    assert hash1 == hash2, f"Hash mismatch: {hash1} != {hash2}"


def test_replay_from_event_log():
    """测试从事件日志回放"""
    # 原始运行
    state = _create_initial_state(12345)
    events = [
        create_move_event("player_1", "origin", "cave", turn=1, timestamp="2024-01-01T00:00:00"),
        create_item_acquired_event("player_1", "gem", 3, turn=1, timestamp="2024-01-01T00:00:01"),
    ]

    final_state, event_log = process_events(state, events)
    original_hash = compute_state_hash(final_state)

    # 回放（不调用任何 LLM）
    replay_state = _create_initial_state(12345)
    replay_final, _ = process_events(replay_state, event_log)
    replay_hash = compute_state_hash(replay_final)

    assert original_hash == replay_hash


def test_combat_damage_triggers_death_at_zero_hp():
    """测试 HP 归零时触发死亡事件"""
    state = _create_initial_state()
    # 设置较低的 HP
    state_data = state.model_dump(mode="json", exclude_none=True)
    state_data["player"]["hp"] = 10000  # 10 HP
    state = WorldState(**state_data)

    # 造成超过 HP 的伤害
    damage_event = create_combat_damage_event(
        "player_1",
        15000,  # 15 damage
        "physical",
        source_id="enemy_1",
        turn=1,
        timestamp="2024-01-01T00:00:00"
    )

    queue = EventQueue()
    queue.enqueue(damage_event)
    new_state, event_log = queue.process(state)

    # 应该有两个事件：伤害 + 死亡
    assert len(event_log) == 2
    assert event_log[0].event_type == EventType.COMBAT_DAMAGE
    assert event_log[1].event_type == EventType.DEATH
    assert new_state.player.hp == 0
    assert new_state.player.realm == "deceased"


def test_queue_clear():
    """测试队列清空"""
    queue = EventQueue()
    queue.enqueue(create_move_event("p1", "a", "b", turn=1))
    assert queue.size == 1

    queue.clear()
    assert queue.size == 0
    assert queue.is_empty


def test_loop_guard():
    """测试循环保护（通过计数器）"""
    queue = EventQueue()

    # 模拟处理大量事件 - 超过 MAX_TOTAL_EVENTS
    state = _create_initial_state()
    for i in range(EventQueue.MAX_TOTAL_EVENTS + 10):
        queue.enqueue(create_turn_end_event(i))

    with pytest.raises(RuntimeError, match="Loop guard triggered"):
        queue.process(state)

    assert queue.loop_guard_triggered
