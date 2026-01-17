"""核心状态模型 - 使用整数避免 float 进入 WorldState"""

from pydantic import BaseModel, Field
from typing import Optional, Dict

from .chapter import ChapterState


class EntityState(BaseModel):
    """实体状态（玩家/NPC）"""
    entity_id: str
    name: str
    location: str = "origin"

    # 资源（全部使用 int，单位为 ppm 或 1/1000）
    hp: int = Field(default=100000, ge=0)  # 生命值，单位 1/1000
    max_hp: int = Field(default=100000, ge=1)  # 最大生命值
    essence: int = Field(default=50000, ge=0)  # 精气，单位 1/1000
    max_essence: int = Field(default=50000, ge=1)

    # 先天属性（全部 int，由命理系统生成）
    innate_stats: Dict[str, int] = Field(default_factory=dict)
    constraints: list[str] = Field(default_factory=list)

    # 境界（简化版，Phase 1.5 用字符串表示）
    realm: str = "mortal"

    # 背包（物品ID -> 数量）
    inventory: Dict[str, int] = Field(default_factory=dict)

    # 业力向量（六维，单位 ppm）
    karma_vector: Dict[str, int] = Field(default_factory=lambda: {
        "anger": 0,      # 嗔 - 地狱道
        "greed": 0,      # 贪 - 饿鬼道
        "ignorance": 0,  # 痴 - 畜生道
        "jealousy": 0,   # 疑 - 阿修罗道
        "pride": 0,      # 慢 - 天道
        "virtue": 0,     # 善 - 人道
    })


class Clock(BaseModel):
    """游戏时钟（简化版）"""
    year: int = 1
    month: int = 1
    day: int = 1
    hour: int = 0


class WorldState(BaseModel):
    """世界状态 - 唯一真理来源（Single Source of Truth）"""
    world_seed: int
    turn_count: int = 0
    clock: Clock = Field(default_factory=Clock)
    player: EntityState
    npcs: Dict[str, EntityState] = Field(default_factory=dict)

    # 章节状态（M5-1: 章节状态机）
    chapter: ChapterState = Field(default_factory=ChapterState)

    # 命理档案（不可变，Phase 1.5）
    metaphysics_profile: Optional[Dict] = None

    # 内容包清单（M4-2: manifest 锁定系统）
    enabled_manifests: Optional[Dict] = None
