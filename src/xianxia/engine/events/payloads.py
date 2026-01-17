"""事件 Payload 定义 - 使用 Pydantic 判别联合"""

from typing import Literal, Optional, Dict, Any
from pydantic import BaseModel, Field


# ==================== 基础 Payload ====================

class BasePayload(BaseModel):
    """所有 Payload 的基类"""
    # 使用 kind 字段作为判别器
    kind: str


# ==================== 命理系统 Payload ====================

class MetaphysicsProfileCreatedPayload(BaseModel):
    """命理档案创建事件"""
    kind: Literal["METAPHYSICS_PROFILE_CREATED"] = "METAPHYSICS_PROFILE_CREATED"
    profile_id: str
    birth_datetime: str  # ISO 8601 格式
    timezone: str
    city: Optional[str] = None
    latitude: Optional[int] = None  # 纬度 * 1e6
    longitude: Optional[int] = None  # 经度 * 1e6
    true_solar_time_iso: str
    bazi_data: Dict[str, Any]


class MetaphysicsEffectAppliedPayload(BaseModel):
    """命理效果应用事件"""
    kind: Literal["METAPHYSICS_EFFECT_APPLIED"] = "METAPHYSICS_EFFECT_APPLIED"
    target_entity_id: str
    innate_stats: Dict[str, int]  # 先天属性
    constraints: list[str]  # 先天约束


# ==================== 移动 Payload ====================

class LocationMovePayload(BaseModel):
    """位置移动事件"""
    kind: Literal["LOCATION_MOVE"] = "LOCATION_MOVE"
    entity_id: str
    from_location: str
    to_location: str
    reason: Optional[str] = None


# ==================== 物品 Payload ====================

class ItemAcquiredPayload(BaseModel):
    """物品获取事件"""
    kind: Literal["ITEM_ACQUIRED"] = "ITEM_ACQUIRED"
    entity_id: str
    item_id: str
    quantity: int = Field(gt=0)
    source: Optional[str] = None  # 来源（loot/reward/trade等）


class ItemConsumedPayload(BaseModel):
    """物品使用事件"""
    kind: Literal["ITEM_CONSUMED"] = "ITEM_CONSUMED"
    entity_id: str
    item_id: str
    quantity: int = Field(gt=0)
    effects: Optional[Dict[str, Any]] = None


class ItemDroppedPayload(BaseModel):
    """物品丢弃事件"""
    kind: Literal["ITEM_DROPPED"] = "ITEM_DROPPED"
    entity_id: str
    item_id: str
    quantity: int = Field(gt=0)
    location: str


# ==================== 战斗和生命值 Payload ====================

class CombatDamagePayload(BaseModel):
    """战斗伤害事件"""
    kind: Literal["COMBAT_DAMAGE"] = "COMBAT_DAMAGE"
    target_id: str
    source_id: Optional[str] = None  # 伤害来源，可为空（环境伤害等）
    damage_amount: int = Field(gt=0)  # 伤害值（单位 1/1000）
    damage_type: str  # 伤害类型（物理/法术/毒素等）
    is_critical: bool = False


class HealPayload(BaseModel):
    """治疗事件"""
    kind: Literal["HEAL"] = "HEAL"
    target_id: str
    source_id: Optional[str] = None  # 治疗来源
    heal_amount: int = Field(gt=0)  # 治疗值（单位 1/1000）
    heal_type: str  # 治疗类型（自然/药物/法术等）


class DeathPayload(BaseModel):
    """死亡事件"""
    kind: Literal["DEATH"] = "DEATH"
    entity_id: str
    cause: str  # 死因
    killer_id: Optional[str] = None


# ==================== 业力 Payload ====================

class KarmaUpdatePayload(BaseModel):
    """业力更新事件"""
    kind: Literal["KARMA_UPDATE"] = "KARMA_UPDATE"
    entity_id: str
    karma_delta: Dict[str, int]  # 六维业力变化
    reason: Optional[str] = None


# ==================== 轮回 Payload ====================

class ReincarnationPreviewPayload(BaseModel):
    """轮回预览事件"""
    kind: Literal["REINCARNATION_PREVIEW"] = "REINCARNATION_PREVIEW"
    entity_id: str
    karmic_analysis: Dict[str, int]  # 业力分析结果
    suggested_realm: str  # 建议转世道


class ReincarnationExecutePayload(BaseModel):
    """执行轮回事件"""
    kind: Literal["REINCARNATION_EXECUTE"] = "REINCARNATION_EXECUTE"
    entity_id: str
    new_realm: str  # 转世后的道（六道之一）
    new_body_type: Optional[str] = None  # 新的身体类型
    preserved_karma: int  # 保留的业力值


# ==================== 修炼 Payload ====================

class CultivationBreakthroughPayload(BaseModel):
    """修炼突破事件"""
    kind: Literal["CULTIVATION_BREAKTHROUGH"] = "CULTIVATION_BREAKTHROUGH"
    entity_id: str
    old_realm: str
    new_realm: str
    breakthrough_type: str  # 突破类型（normal/forced/heavenly等）


class MeditationCompletePayload(BaseModel):
    """打坐完成事件"""
    kind: Literal["MEDITATION_COMPLETE"] = "MEDITATION_COMPLETE"
    entity_id: str
    duration_ticks: int  # 持续回合数
    essence_gained: int  # 获得的精气（单位 1/1000）


# ==================== 抉择系统 Payload ====================

class ChoiceEventTriggeredPayload(BaseModel):
    """抉择事件触发"""
    kind: Literal["CHOICE_EVENT_TRIGGERED"] = "CHOICE_EVENT_TRIGGERED"
    entity_id: str
    event_id: str  # 事件配置 ID
    choice_options: list[dict]  # 可选择的选项列表


class ChoiceMadePayload(BaseModel):
    """玩家做出抉择"""
    kind: Literal["CHOICE_MADE"] = "CHOICE_MADE"
    entity_id: str
    event_id: str  # 事件配置 ID
    choice_id: str  # 选择的选项 ID
    choice_index: int  # 选择的选项索引


# ==================== 通用 Payload ====================

class TurnEndPayload(BaseModel):
    """回合结束事件"""
    kind: Literal["TURN_END"] = "TURN_END"
    turn_count: int


class GameStartPayload(BaseModel):
    """游戏开始事件"""
    kind: Literal["GAME_START"] = "GAME_START"
    world_seed: int


class GameEndPayload(BaseModel):
    """游戏结束事件"""
    kind: Literal["GAME_END"] = "GAME_END"
    reason: str
    final_state_hash: str
