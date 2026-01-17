"""Reincarnation Configuration - Death and rebirth system

Phase B - Death, Bardo, and Inheritance

Six Realms (六道):
1. Hell Realm (地狱道) - from anger (嗔)
2. Hungry Ghost Realm (饿鬼道) - from greed (贪)
3. Animal Realm (畜生道) - from ignorance (痴)
4. Asura Realm (阿修罗道) - from jealousy (疑)
5. Heaven Realm (天道) - from pride (慢)
6. Human Realm (人道) - from virtue (善)

Bardo State: Intermediate state between death and rebirth
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from xianxia.rng import seeded_rng_from_string


# Karma to realm mapping
KARMA_TO_REALM = {
    "anger": "hell",
    "greed": "hungry_ghost",
    "ignorance": "animal",
    "jealousy": "asura",
    "pride": "heaven",
    "virtue": "human",
}

# Realm display names
REALM_NAMES = {
    "hell": "Hell Realm (地狱道)",
    "hungry_ghost": "Hungry Ghost Realm (饿鬼道)",
    "animal": "Animal Realm (畜生道)",
    "asura": "Asura Realm (阿修罗道)",
    "heaven": "Heaven Realm (天道)",
    "human": "Human Realm (人道)",
}

# Inheritance rates (ppm) - what carries over to next life
INHERITANCE_RATES = {
    "innate_stats": 200000,      # 20% of innate stats carry over
    "karma_vector": 1000000,     # 100% of karma carries over
    "constraints": 0,             # 0% of constraints (new life, new constraints)
    "realm_memory": 500000,       # 50% chance to remember past life
}


@dataclass
class BardoState:
    """Bardo state (intermediate state between death and rebirth)"""
    turns_remaining: int  # Turns player can choose realm
    suggested_realms: List[str]  # Available realms based on karma
    karma_analysis: Dict[str, int]  # Karma at time of death
    past_life_summary: str  # Summary of past life


# Default bardo duration
DEFAULT_BARDO_DURATION = 3  # Turns


def determine_realm_from_karma(karma_vector: Dict[str, int]) -> str:
    """
    Determine which realm based on dominant karma

    Args:
        karma_vector: Current karma values

    Returns:
        Realm ID (hell/hungry_ghost/animal/asura/heaven/human)
    """
    max_karma = max(karma_vector.values(), default=0)

    # If all karma is low or balanced, default to human
    if max_karma < 500000:  # Less than 50%
        return "human"

    # Find dominant karma
    for karma_type, realm in KARMA_TO_REALM.items():
        if karma_vector.get(karma_type, 0) == max_karma:
            return realm

    return "human"


def get_realm_name(realm: str) -> str:
    """Get display name for realm"""
    return REALM_NAMES.get(realm, realm)


def calculate_inherited_stats(
    old_innate_stats: Dict[str, int],
    old_karma: Dict[str, int],
    inheritance_rates: Optional[Dict[str, int]] = None,
    seed: Optional[int] = None
) -> Dict[str, int]:
    """
    Calculate inherited stats for new life

    Args:
        old_innate_stats: Previous life's innate stats
        old_karma: Previous life's karma
        inheritance_rates: Custom inheritance rates
        seed: Optional seed for deterministic RNG (defaults to hash of stats)

    Returns:
        New innate stats for next life
    """
    if inheritance_rates is None:
        inheritance_rates = INHERITANCE_RATES

    inherited = {}
    rate = inheritance_rates.get("innate_stats", 0)

    for stat, old_value in old_innate_stats.items():
        # Calculate inherited portion
        inherited_value = (old_value * rate) // 1000000

        # Add some random variation (+/- 10%)
        # Use deterministic RNG seeded by stat name and value
        rng_seed = f"{stat}_{old_value}" if seed is None else f"{seed}_{stat}_{old_value}"
        rng = seeded_rng_from_string(rng_seed)
        variation = rng.randint(-100000, 100000)  # +/- 10%

        new_value = max(900000, min(1100000, 1000000 + inherited_value + variation))
        inherited[stat] = new_value

    return inherited


def get_inheritance_summary(old_state) -> str:
    """
    Get summary of what will be inherited

    Args:
        old_state: Previous life's state or DeathContext

    Returns:
        Summary string
    """
    lines = []
    lines.append("=== Inheritance Summary (继承摘要) ===")

    # Handle DeathContext
    if hasattr(old_state, 'innate_stats_at_death'):
        innate_stats = old_state.innate_stats_at_death
        karma = old_state.karma_at_death
        realm = old_state.realm_at_death
    else:
        innate_stats = old_state.innate_stats
        karma = old_state.karma_vector
        realm = old_state.realm

    # Innate stats
    lines.append("\nInnate Stats (先天属性):")
    for stat, value in innate_stats.items():
        lines.append(f"  {stat}: {value / 10000:.1f}%")

    # Karma (fully carried over)
    lines.append("\nKarma (业力):")
    for karma_type, value in karma.items():
        if value > 0:
            lines.append(f"  {karma_type}: {value / 10000:.1f}%")

    # Realm
    lines.append(f"\nPast Realm: {realm}")

    return "\n".join(lines)
