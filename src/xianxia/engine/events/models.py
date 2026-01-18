"""事件模型 - 完整的 Event 定义"""

from typing import Any, Optional, Union, Annotated
from pydantic import BaseModel, Field, Discriminator
from typing import Literal

from .event_types import EventType
from .payloads import (
    MetaphysicsProfileCreatedPayload,
    MetaphysicsEffectAppliedPayload,
    LocationMovePayload,
    ItemAcquiredPayload,
    ItemConsumedPayload,
    ItemDroppedPayload,
    CombatDamagePayload,
    HealPayload,
    DeathPayload,
    KarmaUpdatePayload,
    ReincarnationPreviewPayload,
    ReincarnationExecutePayload,
    CultivationBreakthroughPayload,
    MeditationCompletePayload,
    ChoiceEventTriggeredPayload,
    ChoiceMadePayload,
    TurnEndPayload,
    GameStartPayload,
    GameEndPayload,
)


class EventMetadata(BaseModel):
    """事件元数据"""
    timestamp: str = Field(default="")
    turn: Optional[int] = None
    sequence_number: Optional[int] = None
    audit_info: Optional[dict[str, Any]] = None  # 用于记录回退策略等审计信息


# 定义所有 Payload 的判别联合 - 基于 kind 字段
EventPayload = Annotated[
    Union[
        MetaphysicsProfileCreatedPayload,
        MetaphysicsEffectAppliedPayload,
        LocationMovePayload,
        ItemAcquiredPayload,
        ItemConsumedPayload,
        ItemDroppedPayload,
        CombatDamagePayload,
        HealPayload,
        DeathPayload,
        KarmaUpdatePayload,
        ReincarnationPreviewPayload,
        ReincarnationExecutePayload,
        CultivationBreakthroughPayload,
        MeditationCompletePayload,
        ChoiceEventTriggeredPayload,
        ChoiceMadePayload,
        TurnEndPayload,
        GameStartPayload,
        GameEndPayload,
    ],
    Field(discriminator="kind")
]


class GameEvent(BaseModel):
    """
    游戏事件 - 强类型事件系统

    使用 Pydantic 的判别联合确保类型安全
    """
    event_type: EventType
    payload: EventPayload
    metadata: EventMetadata = Field(default_factory=EventMetadata)

    model_config = {"populate_by_name": True}


# ==================== 便捷构造函数 ====================

def create_event(
    event_type: EventType,
    payload: EventPayload,
    turn: Optional[int] = None,
    sequence_number: Optional[int] = None,
    audit_info: Optional[dict[str, Any]] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建事件的便捷函数"""
    metadata = EventMetadata(
        timestamp=timestamp or "",
        turn=turn,
        sequence_number=sequence_number,
        audit_info=audit_info
    )
    return GameEvent(
        event_type=event_type,
        payload=payload,
        metadata=metadata
    )


# ==================== 特定事件创建辅助函数 ====================

def create_move_event(
    entity_id: str,
    from_location: str,
    to_location: str,
    turn: Optional[int] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建移动事件"""
    payload = LocationMovePayload(
        entity_id=entity_id,
        from_location=from_location,
        to_location=to_location,
    )
    return create_event(EventType.LOCATION_MOVE, payload, turn=turn, timestamp=timestamp)


def create_item_acquired_event(
    entity_id: str,
    item_id: str,
    quantity: int,
    source: Optional[str] = None,
    turn: Optional[int] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建物品获取事件"""
    payload = ItemAcquiredPayload(
        entity_id=entity_id,
        item_id=item_id,
        quantity=quantity,
        source=source,
    )
    return create_event(EventType.ITEM_ACQUIRED, payload, turn=turn, timestamp=timestamp)


def create_combat_damage_event(
    target_id: str,
    damage_amount: int,
    damage_type: str,
    source_id: Optional[str] = None,
    is_critical: bool = False,
    turn: Optional[int] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建战斗伤害事件"""
    payload = CombatDamagePayload(
        target_id=target_id,
        source_id=source_id,
        damage_amount=damage_amount,
        damage_type=damage_type,
        is_critical=is_critical,
    )
    return create_event(EventType.COMBAT_DAMAGE, payload, turn=turn, timestamp=timestamp)


def create_turn_end_event(turn_count: int) -> GameEvent:
    """创建回合结束事件"""
    payload = TurnEndPayload(
        turn_count=turn_count,
    )
    return create_event(EventType.TURN_END, payload, turn=turn_count)


def create_game_start_event(world_seed: int) -> GameEvent:
    """创建游戏开始事件"""
    payload = GameStartPayload(
        world_seed=world_seed,
    )
    return create_event(EventType.GAME_START, payload)


def create_item_consumed_event(
    entity_id: str,
    item_id: str,
    quantity: int,
    effects: Optional[dict] = None,
    turn: Optional[int] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建物品使用事件"""
    payload = ItemConsumedPayload(
        entity_id=entity_id,
        item_id=item_id,
        quantity=quantity,
        effects=effects,
    )
    return create_event(EventType.ITEM_CONSUMED, payload, turn=turn, timestamp=timestamp)


def create_heal_event(
    target_id: str,
    heal_amount: int,
    heal_type: str,
    source_id: Optional[str] = None,
    turn: Optional[int] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建治疗事件"""
    payload = HealPayload(
        target_id=target_id,
        source_id=source_id,
        heal_amount=heal_amount,
        heal_type=heal_type,
    )
    return create_event(EventType.HEAL, payload, turn=turn, timestamp=timestamp)


def create_meditation_complete_event(
    entity_id: str,
    duration_ticks: int = 1,
    essence_gained: int = 5000,
    turn: Optional[int] = None,
    timestamp: Optional[str] = None,
) -> GameEvent:
    """创建打坐完成事件"""
    payload = MeditationCompletePayload(
        entity_id=entity_id,
        duration_ticks=duration_ticks,
        essence_gained=essence_gained,
    )
    return create_event(EventType.MEDITATION_COMPLETE, payload, turn=turn, timestamp=timestamp)
