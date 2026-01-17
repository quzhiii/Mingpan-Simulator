"""New Life System - Enhanced character creation with reincarnation support

Phase C - New Life Character Creation

Features:
- Create new character with metaphysics profile
- Support reincarnation inheritance
- Save/load character profiles
- Manage multiple save slots
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from ..cli.paths import get_saves_dir, get_cities_csv_path
from ..reincarnation.config import calculate_inherited_stats, INHERITANCE_RATES
from ..metaphysics.solar_time import SolarTimeCorrector
from ..metaphysics.bazi_engine import BaZiEngine
from ..identity_mapper.mapper import IdentityMapper


@dataclass
class CharacterProfile:
    """角色档案"""
    profile_id: str  # 唯一 ID
    created_at: str  # ISO timestamp

    # 出生信息
    birth_datetime: str
    timezone: str
    city: str
    latitude: Optional[int] = None
    longitude: Optional[int] = None
    true_solar_time_iso: Optional[str] = None

    # 命理数据
    bazi_result: Dict[str, Any] = field(default_factory=dict)

    # 身份映射结果
    innate_stats: Dict[str, int] = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)

    # 轮世继承（如果有）
    previous_life_id: Optional[str] = None
    inherited_stats: Dict[str, int] = field(default_factory=dict)
    inherited_karma: Dict[str, int] = field(default_factory=dict)
    memory_retention: bool = False

    # 游戏状态
    world_seed: int = 0
    current_turn: int = 0
    current_realm: str = "mortal"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "profile_id": self.profile_id,
            "created_at": self.created_at,
            "birth_info": {
                "datetime": self.birth_datetime,
                "timezone": self.timezone,
                "city": self.city,
                "latitude": self.latitude,
                "longitude": self.longitude,
                "true_solar_time": self.true_solar_time_iso,
            },
            "bazi": self.bazi_result,
            "innate_stats": self.innate_stats,
            "constraints": self.constraints,
            "reincarnation": {
                "previous_life_id": self.previous_life_id,
                "inherited_stats": self.inherited_stats,
                "inherited_karma": self.inherited_karma,
                "memory_retention": self.memory_retention,
            } if self.previous_life_id else None,
            "game_state": {
                "world_seed": self.world_seed,
                "current_turn": self.current_turn,
                "current_realm": self.current_realm,
            }
        }

    def to_save_dict(self) -> Dict[str, Any]:
        """转换为保存格式（确保所有字段存在）"""
        return {
            "profile_id": self.profile_id,
            "created_at": self.created_at,
            "birth_info": {
                "datetime": self.birth_datetime,
                "timezone": self.timezone,
                "city": self.city,
                "latitude": self.latitude,
                "longitude": self.longitude,
                "true_solar_time": self.true_solar_time_iso,
            },
            "bazi": self.bazi_result,
            "innate_stats": self.innate_stats,
            "constraints": self.constraints,
            "reincarnation": {
                "previous_life_id": self.previous_life_id,
                "inherited_stats": self.inherited_stats,
                "inherited_karma": self.inherited_karma,
                "memory_retention": self.memory_retention,
            },
            "game_state": {
                "world_seed": self.world_seed,
                "current_turn": self.current_turn,
                "current_realm": self.current_realm,
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        """从字典创建"""
        birth_info = data.get("birth_info", {})
        reincarnation = data.get("reincarnation") or {}
        game_state = data.get("game_state", {})

        return cls(
            profile_id=data["profile_id"],
            created_at=data["created_at"],
            birth_datetime=birth_info.get("datetime", ""),
            timezone=birth_info.get("timezone", ""),
            city=birth_info.get("city", ""),
            latitude=birth_info.get("latitude"),
            longitude=birth_info.get("longitude"),
            true_solar_time_iso=birth_info.get("true_solar_time"),
            bazi_result=data.get("bazi", {}),
            innate_stats=data.get("innate_stats", {}),
            constraints=data.get("constraints", []),
            previous_life_id=reincarnation.get("previous_life_id"),
            inherited_stats=reincarnation.get("inherited_stats", {}),
            inherited_karma=reincarnation.get("inherited_karma", {}),
            memory_retention=reincarnation.get("memory_retention", False),
            world_seed=game_state.get("world_seed", 0),
            current_turn=game_state.get("current_turn", 0),
            current_realm=game_state.get("current_realm", "mortal"),
        )


class CharacterManager:
    """
    角色管理器 - 处理角色创建和存档管理
    """

    def __init__(self):
        """初始化角色管理器"""
        self.saves_dir = get_saves_dir()
        self.profiles_dir = self.saves_dir / "profiles"
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

    def generate_profile_id(self, birth_datetime: str, city: str) -> str:
        """生成唯一档案 ID"""
        data = f"{birth_datetime}_{city}_{datetime.now().isoformat()}"
        hash_obj = hashlib.blake2b(data.encode("utf-8"), digest_size=16)
        return hash_obj.hexdigest()

    def create_new_character(
        self,
        birth_datetime: str,
        city: str,
        timezone: str,
        seed: int,
        privacy: bool = True
    ) -> CharacterProfile:
        """
        创建新角色

        Args:
            birth_datetime: 出生时间 ISO 格式
            city: 出生城市
            timezone: 时区
            seed: 世界种子
            privacy: 是否隐私模式

        Returns:
            CharacterProfile 角色档案
        """
        # 1. 真太阳时校正
        corrector = SolarTimeCorrector(str(get_cities_csv_path()))
        true_solar_time_iso, audit = corrector.correct(
            naive_datetime=birth_datetime,
            tz=timezone,
            city=city
        )

        # 2. 八字计算
        bazi_engine = BaZiEngine()
        bazi_result = bazi_engine.calculate(true_solar_time_iso)

        # 3. 身份映射
        mapper = IdentityMapper()
        innate_stats = mapper.map(
            element_vector_ppm=bazi_result['element_vector_ppm'],
            day_master=bazi_result['day_master'],
            dm_strength_ppm=bazi_result['dm_strength_ppm']
        )

        constraints = mapper.get_constraints(
            element_vector_ppm=bazi_result['element_vector_ppm'],
            dm_strength_ppm=bazi_result['dm_strength_ppm']
        )

        # 4. 创建档案
        profile_id = self.generate_profile_id(birth_datetime, city)

        profile = CharacterProfile(
            profile_id=profile_id,
            created_at=datetime.now().isoformat(),
            birth_datetime=birth_datetime,
            timezone=timezone,
            city=city,
            true_solar_time_iso=true_solar_time_iso,
            bazi_result=bazi_result,
            innate_stats=innate_stats,
            constraints=constraints,
            world_seed=seed,
            current_turn=0,
            current_realm="mortal"
        )

        # 5. 保存档案
        self.save_profile(profile)

        return profile

    def create_reincarnated_character(
        self,
        previous_profile: CharacterProfile,
        chosen_realm: str,
        seed: int,
        memory_retention: bool
    ) -> CharacterProfile:
        """
        创建转世角色

        Args:
            previous_profile: 前世档案
            chosen_realm: 选择的转世境界
            seed: 新世界种子
            memory_retention: 是否保留记忆

        Returns:
            CharacterProfile 新角色档案
        """
        from ..reincarnation.config import determine_realm_from_karma, get_inheritance_summary

        # 使用相同的出生信息（轮回者可以选择相同或不同的出生）
        birth_info = {
            "datetime": previous_profile.birth_datetime,
            "timezone": previous_profile.timezone,
            "city": previous_profile.city,
            "latitude": previous_profile.latitude,
            "longitude": previous_profile.longitude,
            "true_solar_time": previous_profile.true_solar_time_iso,
        }

        # 重新计算八字（相同出生时间 = 相同八字）
        bazi_engine = BaZiEngine()
        bazi_result = bazi_engine.calculate(previous_profile.true_solar_time_iso)

        # 计算继承属性
        inherited_stats = calculate_inherited_stats(
            previous_profile.innate_stats,
            previous_profile.innate_stats  # karma from innate stats
        )

        # 获取前世业力（从 karma_vector 如果有的话）
        # 对于简化版，我们使用 innate_stats 中的信息来模拟
        inherited_karma = {}

        # 创建新档案
        new_profile_id = self.generate_profile_id(
            previous_profile.birth_datetime + f"_reincarnation_{seed}",
            previous_profile.city
        )

        profile = CharacterProfile(
            profile_id=new_profile_id,
            created_at=datetime.now().isoformat(),
            **birth_info,
            bazi_result=bazi_result,
            innate_stats=inherited_stats,  # 使用继承的属性
            constraints=[],  # 新生命，新约束
            previous_life_id=previous_profile.profile_id,
            inherited_stats=inherited_stats,
            inherited_karma=inherited_karma,
            memory_retention=memory_retention,
            world_seed=seed,
            current_turn=0,
            current_realm="mortal"
        )

        # 保存档案
        self.save_profile(profile)

        return profile

    def save_profile(self, profile: CharacterProfile) -> None:
        """保存角色档案"""
        profile_path = self.profiles_dir / f"{profile.profile_id}.json"

        with open(profile_path, 'w', encoding='utf-8') as f:
            json.dump(profile.to_save_dict(), f, indent=2, ensure_ascii=False)

        # 同时保存为默认档案（用于 CLI）
        default_path = self.saves_dir / "character_profile.json"
        with open(default_path, 'w', encoding='utf-8') as f:
            json.dump(profile.to_save_dict(), f, indent=2, ensure_ascii=False)

    def load_profile(self, profile_id: Optional[str] = None) -> Optional[CharacterProfile]:
        """
        加载角色档案

        Args:
            profile_id: 档案 ID，如果为 None 则加载默认档案

        Returns:
            CharacterProfile 或 None
        """
        if profile_id is None:
            profile_path = self.saves_dir / "character_profile.json"
        else:
            profile_path = self.profiles_dir / f"{profile_id}.json"

        if not profile_path.exists():
            return None

        with open(profile_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return CharacterProfile.from_dict(data)

    def list_profiles(self) -> List[Dict[str, Any]]:
        """列出所有可用的角色档案"""
        profiles = []

        for profile_file in self.profiles_dir.glob("*.json"):
            try:
                with open(profile_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                profiles.append({
                    "profile_id": data["profile_id"],
                    "created_at": data["created_at"],
                    "city": data["birth_info"]["city"],
                    "realm": data["game_state"]["current_realm"],
                    "turn": data["game_state"]["current_turn"],
                    "is_reincarnation": data.get("reincarnation") is not None,
                })
            except Exception:
                continue

        # 按创建时间排序
        profiles.sort(key=lambda p: p["created_at"], reverse=True)

        return profiles

    def delete_profile(self, profile_id: str) -> bool:
        """
        删除角色档案

        Args:
            profile_id: 档案 ID

        Returns:
            是否成功删除
        """
        profile_path = self.profiles_dir / f"{profile_id}.json"

        if profile_path.exists():
            profile_path.unlink()
            return True

        return False
