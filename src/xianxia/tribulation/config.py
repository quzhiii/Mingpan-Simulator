"""Tribulation Configuration - Phase C

Loads and provides access to tribulation event configurations.
"""

import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

from .models import (
    TribulationEvent,
    TribulationCategory,
    TribulationTrigger,
    TribulationOutcome,
    RecoveryAction,
    RecoveryInfo,
    ResolutionOption,
    ResolutionInfo,
    TribulationMilestone,
    MilestoneReward,
    OutcomeType,
    RewardType,
)


@dataclass
class CategoryConfig:
    """Configuration for a tribulation category"""
    name: str
    base_weight_ppm: int
    description: str


@dataclass
class KarmaModifier:
    """Karma-based modifiers for tribulation"""
    high_virtue: Optional[Dict[str, int]] = None
    low_virtue: Optional[Dict[str, int]] = None
    high_perseverance: Optional[Dict[str, int]] = None
    high_family_love: Optional[Dict[str, int]] = None


def _parse_trigger(data: Dict[str, Any]) -> TribulationTrigger:
    """Parse trigger configuration"""
    trigger_data = data.get("trigger", {})
    return TribulationTrigger(
        turn_min=trigger_data.get("turn_min", 1),
        turn_max=trigger_data.get("turn_max", 999),
        required_realms=trigger_data.get("required_realms", ["mortal"]),
        one_time=trigger_data.get("one_time", False),
        karma_threshold=trigger_data.get("karma_threshold"),
        random_chance_ppm=trigger_data.get("random_chance_ppm", 0),
        stat_requirements=trigger_data.get("stat_requirements"),
    )


def _parse_outcome(data: Dict[str, Any]) -> TribulationOutcome:
    """Parse outcome configuration"""
    return TribulationOutcome(
        type=OutcomeType(data["type"]),
        stat=data.get("stat"),
        amount_ppm=data.get("amount_ppm"),
        amount=data.get("amount"),
        values=data.get("values"),
        feature=data.get("feature"),
        reward_type=RewardType(data["reward_type"]) if data.get("reward_type") else None,
        value=data.get("value"),
        time_cost=data.get("time_cost"),
        requires_item=data.get("requires_item"),
        min_quantity=data.get("min_quantity"),
        min_gold=data.get("min_gold"),
        recovery_bonus_ppm=data.get("recovery_bonus_ppm"),
    )


def _parse_recovery(data: Optional[Dict[str, Any]]) -> Optional[RecoveryInfo]:
    """Parse recovery configuration"""
    if not data:
        return None

    recovery_data = data.get("recovery", {})
    if not recovery_data:
        return None

    actions = []
    for action_data in recovery_data.get("recovery_actions", []):
        actions.append(RecoveryAction(
            id=action_data["id"],
            name=action_data["name"],
            recovery_bonus_ppm=action_data["recovery_bonus_ppm"],
            time_cost=action_data.get("time_cost", 0),
            requires_item=action_data.get("requires_item"),
            requires_realm_min=action_data.get("requires_realm_min"),
            cost_gold=action_data.get("cost_gold"),
        ))

    return RecoveryInfo(
        possible=recovery_data.get("possible", True),
        base_recovery_rate_ppm=recovery_data.get("base_recovery_rate_ppm", 500000),
        recovery_actions=actions,
    )


def _parse_resolution(data: Dict[str, Any]) -> Optional[ResolutionInfo]:
    """Parse resolution configuration"""
    resolution_data = data.get("resolution")
    if not resolution_data:
        return None

    options = []
    for option_data in resolution_data.get("options", []):
        outcomes = [_parse_outcome(o) for o in option_data.get("outcomes", [])]
        options.append(ResolutionOption(
            id=option_data["id"],
            name=option_data["name"],
            outcomes=outcomes,
            requirements=option_data.get("requirements"),
        ))

    return ResolutionInfo(options=options)


def _parse_milestone_reward(data: Dict[str, Any]) -> MilestoneReward:
    """Parse milestone reward configuration"""
    return MilestoneReward(
        type=OutcomeType(data["type"]),
        stat=data.get("stat"),
        amount_ppm=data.get("amount_ppm"),
        values=data.get("values"),
        feature=data.get("feature"),
        title=data.get("title"),
        value=data.get("value"),
        value_ppm=data.get("value_ppm"),
    )


def load_tribulation_config(
    config_path: Optional[Path] = None
) -> tuple[
    Dict[str, TribulationEvent],
    Dict[str, CategoryConfig],
    KarmaModifier,
    List[TribulationMilestone],
]:
    """
    Load tribulation configuration from YAML file.

    Args:
        config_path: Path to tribulation_events.yml

    Returns:
        Tuple of (events dict, categories dict, karma modifiers, milestones list)
    """
    if config_path is None:
        # Try to find the config file relative to this module
        module_dir = Path(__file__).parent.parent.parent.parent
        config_path = module_dir / "data" / "tribulation_events.yml"

    with open(config_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    # Parse categories
    categories = {}
    for cat_id, cat_data in data.get("categories", {}).items():
        categories[cat_id] = CategoryConfig(
            name=cat_data["name"],
            base_weight_ppm=cat_data["base_weight_ppm"],
            description=cat_data["description"],
        )

    # Parse karma modifiers
    karma_mod_data = data.get("karma_modifiers", {})
    karma_modifiers = KarmaModifier(
        high_virtue=karma_mod_data.get("high_virtue"),
        low_virtue=karma_mod_data.get("low_virtue"),
        high_perseverance=karma_mod_data.get("high_perseverance"),
        high_family_love=karma_mod_data.get("high_family_love"),
    )

    # Parse events
    events = {}
    for event_data in data.get("events", []):
        trigger = _parse_trigger(event_data)
        outcomes = [_parse_outcome(o) for o in event_data.get("outcomes", [])]
        recovery = _parse_recovery(event_data)
        resolution = _parse_resolution(event_data)

        events[event_data["id"]] = TribulationEvent(
            id=event_data["id"],
            name=event_data["name"],
            category=TribulationCategory(event_data["category"]),
            description=event_data["description"],
            trigger=trigger,
            outcomes=outcomes,
            recovery=recovery,
            resolution=resolution,
        )

    # Parse milestones
    milestones = []
    for milestone_data in data.get("milestones", []):
        rewards = [_parse_milestone_reward(r) for r in milestone_data.get("rewards", [])]
        milestones.append(TribulationMilestone(
            id=milestone_data["id"],
            name=milestone_data["name"],
            description=milestone_data["description"],
            required_count=milestone_data["required_count"],
            rewards=rewards,
        ))

    return events, categories, karma_modifiers, milestones


# Module-level cache for lazy loading
_events_cache: Optional[Dict[str, TribulationEvent]] = None
_categories_cache: Optional[Dict[str, CategoryConfig]] = None
_karma_modifiers_cache: Optional[KarmaModifier] = None
_milestones_cache: Optional[List[TribulationMilestone]] = None


def get_tribulation_events() -> Dict[str, TribulationEvent]:
    """Get all tribulation events (cached)"""
    global _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache
    if _events_cache is None:
        _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache = load_tribulation_config()
    return _events_cache


def get_categories() -> Dict[str, CategoryConfig]:
    """Get all tribulation categories (cached)"""
    global _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache
    if _categories_cache is None:
        _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache = load_tribulation_config()
    return _categories_cache


def get_karma_modifiers() -> KarmaModifier:
    """Get karma modifiers (cached)"""
    global _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache
    if _karma_modifiers_cache is None:
        _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache = load_tribulation_config()
    return _karma_modifiers_cache


def get_milestones() -> List[TribulationMilestone]:
    """Get all tribulation milestones (cached)"""
    global _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache
    if _milestones_cache is None:
        _events_cache, _categories_cache, _karma_modifiers_cache, _milestones_cache = load_tribulation_config()
    return _milestones_cache


def get_event_by_id(event_id: str) -> Optional[TribulationEvent]:
    """Get a specific tribulation event by ID"""
    return get_tribulation_events().get(event_id)


def get_events_by_category(category: TribulationCategory) -> List[TribulationEvent]:
    """Get all events in a specific category"""
    events = get_tribulation_events()
    return [e for e in events.values() if e.category == category]
