"""投影器 - 纯函数，将事件应用到状态"""

from typing import Tuple, List
from .state import WorldState, EntityState
from .events.models import GameEvent
from .events.event_types import EventType
from .events.payloads import (
    LocationMovePayload,
    ItemAcquiredPayload,
    ItemConsumedPayload,
    ItemDroppedPayload,
    CombatDamagePayload,
    HealPayload,
    DeathPayload,
    KarmaUpdatePayload,
    MetaphysicsEffectAppliedPayload,
    ChoiceEventTriggeredPayload,
    ChoiceMadePayload,
    TurnEndPayload,
    MeditationCompletePayload,
)


class ProjectionError(Exception):
    """投影错误"""
    pass


def apply_event(state: WorldState, event: GameEvent) -> Tuple[WorldState, List[GameEvent]]:
    """
    将单个事件应用到状态 - 纯函数

    返回: (新状态, 触发的新事件列表)
    """
    event_type = event.event_type
    payload = event.payload

    # 根据事件类型分发
    if event_type == EventType.LOCATION_MOVE:
        return _apply_location_move(state, payload)
    elif event_type == EventType.ITEM_ACQUIRED:
        return _apply_item_acquired(state, payload)
    elif event_type == EventType.ITEM_CONSUMED:
        return _apply_item_consumed(state, payload)
    elif event_type == EventType.ITEM_DROPPED:
        return _apply_item_dropped(state, payload)
    elif event_type == EventType.COMBAT_DAMAGE:
        return _apply_combat_damage(state, payload, event)
    elif event_type == EventType.HEAL:
        return _apply_heal(state, payload)
    elif event_type == EventType.DEATH:
        return _apply_death(state, payload)
    elif event_type == EventType.KARMA_UPDATE:
        return _apply_karma_update(state, payload)
    elif event_type == EventType.METAPHYSICS_EFFECT_APPLIED:
        return _apply_metaphysics_effect(state, payload)
    elif event_type == EventType.CHOICE_EVENT_TRIGGERED:
        return _apply_choice_event_triggered(state, payload)
    elif event_type == EventType.CHOICE_MADE:
        return _apply_choice_made(state, payload, event)
    elif event_type == EventType.TURN_END:
        return _apply_turn_end(state, payload)
    elif event_type == EventType.MEDITATION_COMPLETE:
        return _apply_meditation_complete(state, payload)
    else:
        # 其他事件类型不修改状态（如 GAME_START 等）
        return state, []


def _get_entity(state: WorldState, entity_id: str) -> EntityState:
    """获取实体"""
    if entity_id == state.player.entity_id:
        return state.player
    elif entity_id in state.npcs:
        return state.npcs[entity_id]
    else:
        raise ProjectionError(f"Entity not found: {entity_id}")


def _update_entity(state: WorldState, entity_id: str, new_entity: EntityState) -> WorldState:
    """更新实体 - 返回新状态"""
    data = state.model_dump(mode="json", exclude_none=True)

    if entity_id == state.player.entity_id:
        data["player"] = new_entity.model_dump(mode="json", exclude_none=True)
    elif entity_id in state.npcs:
        data["npcs"][entity_id] = new_entity.model_dump(mode="json", exclude_none=True)
    else:
        raise ProjectionError(f"Entity not found: {entity_id}")

    return WorldState(**data)


# ==================== 事件处理器 ====================

def _apply_location_move(state: WorldState, payload: LocationMovePayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理位置移动"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)
    new_entity_data["location"] = payload.to_location
    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []


def _apply_item_acquired(state: WorldState, payload: ItemAcquiredPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理物品获取"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 更新背包
    inventory = new_entity_data.get("inventory", {})
    current_qty = inventory.get(payload.item_id, 0)
    inventory[payload.item_id] = current_qty + payload.quantity
    new_entity_data["inventory"] = inventory

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []


def _apply_item_consumed(state: WorldState, payload: ItemConsumedPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理物品使用"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 检查背包
    inventory = new_entity_data.get("inventory", {})
    current_qty = inventory.get(payload.item_id, 0)
    if current_qty < payload.quantity:
        raise ProjectionError(f"Not enough items: {payload.item_id}")

    # 更新背包
    new_qty = current_qty - payload.quantity
    if new_qty > 0:
        inventory[payload.item_id] = new_qty
    else:
        del inventory[payload.item_id]
    new_entity_data["inventory"] = inventory

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []


def _apply_item_dropped(state: WorldState, payload: ItemDroppedPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理物品丢弃"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 检查背包
    inventory = new_entity_data.get("inventory", {})
    current_qty = inventory.get(payload.item_id, 0)
    if current_qty < payload.quantity:
        raise ProjectionError(f"Not enough items: {payload.item_id}")

    # 更新背包
    new_qty = current_qty - payload.quantity
    if new_qty > 0:
        inventory[payload.item_id] = new_qty
    else:
        del inventory[payload.item_id]
    new_entity_data["inventory"] = inventory

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []


def _apply_combat_damage(state: WorldState, payload: CombatDamagePayload, original_event: GameEvent) -> Tuple[WorldState, List[GameEvent]]:
    """处理战斗伤害"""
    entity = _get_entity(state, payload.target_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 扣除 HP
    current_hp = new_entity_data.get("hp", 0)
    new_hp = max(0, current_hp - payload.damage_amount)
    new_entity_data["hp"] = new_hp

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.target_id, new_entity)

    # 检查死亡
    emitted_events = []
    if new_hp == 0:
        from .events.models import DeathPayload, create_event
        death_payload = DeathPayload(
            entity_id=payload.target_id,
            cause="combat_damage",
            killer_id=payload.source_id,
        )
        death_event = create_event(
            EventType.DEATH,
            death_payload,
            turn=original_event.metadata.turn,
            timestamp=original_event.metadata.timestamp,
        )
        emitted_events.append(death_event)

    return new_state, emitted_events


def _apply_heal(state: WorldState, payload: HealPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理治疗"""
    entity = _get_entity(state, payload.target_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 增加 HP
    current_hp = new_entity_data.get("hp", 0)
    max_hp = new_entity_data.get("max_hp", 100000)
    new_hp = min(max_hp, current_hp + payload.heal_amount)
    new_entity_data["hp"] = new_hp

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.target_id, new_entity)
    return new_state, []


def _apply_death(state: WorldState, payload: DeathPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理死亡"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)
    new_entity_data["hp"] = 0
    new_entity_data["realm"] = "deceased"

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []


def _apply_karma_update(state: WorldState, payload: KarmaUpdatePayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理业力更新"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 更新业力向量
    karma_vector = new_entity_data.get("karma_vector", {})
    for key, delta in payload.karma_delta.items():
        current = karma_vector.get(key, 0)
        karma_vector[key] = max(0, current + delta)
    new_entity_data["karma_vector"] = karma_vector

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []


def _apply_metaphysics_effect(state: WorldState, payload: MetaphysicsEffectAppliedPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理命理效果应用"""
    entity = _get_entity(state, payload.target_entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 设置先天属性
    new_entity_data["innate_stats"] = payload.innate_stats

    # 添加约束
    constraints = new_entity_data.get("constraints", [])
    constraints.extend(payload.constraints)
    new_entity_data["constraints"] = constraints

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.target_entity_id, new_entity)
    return new_state, []


def _apply_choice_event_triggered(state: WorldState, payload: ChoiceEventTriggeredPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理抉择事件触发（不修改状态，仅记录）"""
    # Choice events are handled by the CLI/layer above
    # This event just signals that a choice is available
    return state, []


def _apply_choice_made(state: WorldState, payload: ChoiceMadePayload, original_event: GameEvent) -> Tuple[WorldState, List[GameEvent]]:
    """处理玩家做出的抉择（生成结果事件）"""
    # Load choice engine to get outcomes
    from ..choice.engine import ChoiceEngine

    engine = ChoiceEngine()

    try:
        outcomes = engine.get_choice_outcomes(payload.event_id, payload.choice_id)
    except ValueError:
        # Event or choice not found - no changes
        return state, []

    # Apply outcomes
    emitted_events = []
    current_state = state

    for outcome in outcomes:
        outcome_type = outcome.get("type")

        if outcome_type == "karma_change":
            # Create karma update event
            from .events.models import KarmaUpdatePayload, create_event
            karma_payload = KarmaUpdatePayload(
                entity_id=payload.entity_id,
                karma_delta=outcome.get("values", {}),
                reason=f"choice:{payload.event_id}:{payload.choice_id}"
            )
            karma_event = create_event(
                EventType.KARMA_UPDATE,
                karma_payload,
                turn=original_event.metadata.turn,
                timestamp=original_event.metadata.timestamp
            )
            emitted_events.append(karma_event)

        elif outcome_type == "add_item":
            from .events.models import ItemAcquiredPayload, create_event
            item_payload = ItemAcquiredPayload(
                entity_id=payload.entity_id,
                item_id=outcome.get("item_id"),
                quantity=outcome.get("quantity", 1),
                source="choice_reward"
            )
            item_event = create_event(
                EventType.ITEM_ACQUIRED,
                item_payload,
                turn=original_event.metadata.turn,
                timestamp=original_event.metadata.timestamp
            )
            emitted_events.append(item_event)

        elif outcome_type == "remove_item":
            from .events.models import ItemConsumedPayload, create_event
            remove_payload = ItemConsumedPayload(
                entity_id=payload.entity_id,
                item_id=outcome.get("item_id"),
                quantity=outcome.get("quantity", 1),
                effects={"reason": "choice_cost"}
            )
            remove_event = create_event(
                EventType.ITEM_CONSUMED,
                remove_payload,
                turn=original_event.metadata.turn,
                timestamp=original_event.metadata.timestamp
            )
            emitted_events.append(remove_event)

        elif outcome_type == "hp_change":
            amount = outcome.get("amount_ppm", 0)
            if amount < 0:
                # Damage
                from .events.models import CombatDamagePayload, create_event
                damage_payload = CombatDamagePayload(
                    target_id=payload.entity_id,
                    source_id=None,
                    damage_amount=abs(amount),
                    damage_type="choice_consequence",
                    is_critical=False
                )
                damage_event = create_event(
                    EventType.COMBAT_DAMAGE,
                    damage_payload,
                    turn=original_event.metadata.turn,
                    timestamp=original_event.metadata.timestamp
                )
                emitted_events.append(damage_event)
            else:
                # Heal
                from .events.models import HealPayload, create_event
                heal_payload = HealPayload(
                    target_id=payload.entity_id,
                    source_id=None,
                    heal_amount=amount,
                    heal_type="choice_reward"
                )
                heal_event = create_event(
                    EventType.HEAL,
                    heal_payload,
                    turn=original_event.metadata.turn,
                    timestamp=original_event.metadata.timestamp
                )
                emitted_events.append(heal_event)

        elif outcome_type == "stat_boost":
            # Modify innate stats (requires special handling)
            entity = _get_entity(current_state, payload.entity_id)
            new_entity_data = entity.model_dump(mode="json", exclude_none=True)
            stat_name = outcome.get("stat")
            amount = outcome.get("amount_ppm", 0)

            if stat_name and amount:
                innate_stats = new_entity_data.get("innate_stats", {})
                current = innate_stats.get(stat_name, 1000000)
                innate_stats[stat_name] = current + amount
                new_entity_data["innate_stats"] = innate_stats

                new_entity = EntityState(**new_entity_data)
                current_state = _update_entity(current_state, payload.entity_id, new_entity)

        elif outcome_type == "unlock_location":
            # Add to unlocked locations (stored in constraints or special field)
            entity = _get_entity(current_state, payload.entity_id)
            new_entity_data = entity.model_dump(mode="json", exclude_none=True)

            # Use constraints to store unlocked locations
            location = outcome.get("location")
            if location:
                constraints = new_entity_data.get("constraints", [])
                constraint_key = f"unlocked_{location}"
                if constraint_key not in constraints:
                    constraints.append(constraint_key)
                new_entity_data["constraints"] = constraints

                new_entity = EntityState(**new_entity_data)
                current_state = _update_entity(current_state, payload.entity_id, new_entity)

    return current_state, emitted_events


def _apply_turn_end(state: WorldState, payload: TurnEndPayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理回合结束 - 增加回合计数并推进时间"""
    # 创建新状态数据
    state_data = state.model_dump(mode="json", exclude_none=True)

    # 增加回合计数
    state_data["turn_count"] = state.turn_count + 1

    # 推进时间（每回合 +1 小时，溢出进位）
    clock_data = state_data["clock"].copy()
    clock_data["hour"] = clock_data["hour"] + 1

    # 处理时间溢出进位
    if clock_data["hour"] >= 24:
        clock_data["hour"] = 0
        clock_data["day"] = clock_data["day"] + 1

        if clock_data["day"] > 30:  # 简化：每月30天
            clock_data["day"] = 1
            clock_data["month"] = clock_data["month"] + 1

            if clock_data["month"] > 12:
                clock_data["month"] = 1
                clock_data["year"] = clock_data["year"] + 1

    state_data["clock"] = clock_data

    return WorldState(**state_data), []


def _apply_meditation_complete(state: WorldState, payload: MeditationCompletePayload) -> Tuple[WorldState, List[GameEvent]]:
    """处理打坐完成 - 增加精气"""
    entity = _get_entity(state, payload.entity_id)
    new_entity_data = entity.model_dump(mode="json", exclude_none=True)

    # 增加精气（不超过最大值）
    current_essence = new_entity_data.get("essence", 0)
    max_essence = new_entity_data.get("max_essence", 50000)
    new_essence = min(max_essence, current_essence + payload.essence_gained)
    new_entity_data["essence"] = new_essence

    new_entity = EntityState(**new_entity_data)
    new_state = _update_entity(state, payload.entity_id, new_entity)
    return new_state, []
