"""
Imprint Effects System

M5-3: Applies karmic imprint effects to WorldState.
Imprints provide persistent stat bonuses and event weight modifiers.
"""

from typing import Any, Dict, Optional

from ..content.bridge import KarmicImprint, IMPRINTS


def apply_imprint_to_state(
    base_state: Dict[str, Any],
    imprint_id: str,
    selected_realm: str
) -> Dict[str, Any]:
    """Apply imprint effects to the player state.

    M5-3: Imprint effects are applied when transitioning from bardo to xianxia.

    Args:
        base_state: Original WorldState as dict
        imprint_id: ID of the selected imprint
        selected_realm: Selected realm for reincarnation

    Returns:
        Modified state with imprint effects applied
    """
    # Find the imprint
    imprint = None
    for imp in IMPRINTS:
        if imp.id == imprint_id:
            imprint = imp
            break

    if not imprint:
        raise ValueError(f"Imprint not found: {imprint_id}")

    # Create a copy of the state to modify
    new_state = base_state.copy()
    player = new_state.get("player", {}).copy()

    # Apply stat effects
    effects = imprint.effects
    innate_stats = player.get("innate_stats", {}).copy()

    # Handle different effect types
    for stat_key, value_ppm in effects.items():
        # Convert ppm to integer (already in ppm format)
        value = int(value_ppm)

        if stat_key == "hp_max" or stat_key == "health_max":
            # Increase max HP
            current_max = player.get("max_hp", 100000)
            new_max = current_max + value
            player["max_hp"] = new_max
            player["hp"] = new_max  # Also heal to full
        elif stat_key == "cultivation_speed":
            # Store as innate stat for cultivation
            innate_stats["cultivation_speed"] = innate_stats.get("cultivation_speed", 0) + value
        elif stat_key.startswith("karma_"):
            # Modify karma vector
            karma_type = stat_key.replace("karma_", "")
            karma_vector = player.get("karma_vector", {}).copy()
            karma_vector[karma_type] = karma_vector.get(karma_type, 0) + value
            player["karma_vector"] = karma_vector
        elif stat_key == "combat_power":
            innate_stats["combat_power"] = innate_stats.get("combat_power", 0) + value
        elif stat_key == "intimidation":
            innate_stats["intimidation"] = innate_stats.get("intimidation", 0) + value
        elif stat_key == "enlightenment":
            innate_stats["enlightenment"] = innate_stats.get("enlightenment", 0) + value
        elif stat_key == "healing":
            innate_stats["healing"] = innate_stats.get("healing", 0) + value
        elif stat_key == "space_comprehension":
            innate_stats["space_comprehension"] = innate_stats.get("space_comprehension", 0) + value
        elif stat_key == "escape_chance":
            innate_stats["escape_chance"] = innate_stats.get("escape_chance", 0) + value
        elif stat_key == "survival_chance":
            innate_stats["survival_chance"] = innate_stats.get("survival_chance", 0) + value
        elif stat_key == "fire_affinity":
            innate_stats["fire_affinity"] = innate_stats.get("fire_affinity", 0) + value
        else:
            # Generic stat boost
            innate_stats[stat_key] = innate_stats.get(stat_key, 0) + value

    # Update innate stats
    player["innate_stats"] = innate_stats

    # Set realm
    if selected_realm == "cultivator":
        player["realm"] = "outer_disciple"
    elif selected_realm in ["hell", "hungry_ghost", "animal", "asura", "heaven", "human"]:
        # Keep as mortal for six realms
        player["realm"] = "mortal"
    else:
        player["realm"] = selected_realm

    # Update player in state
    new_state["player"] = player

    # Store imprint info in chapter state
    chapter_state = new_state.get("chapter", {}).copy()
    chapter_state["selected_imprint"] = imprint_id
    chapter_state["selected_realm"] = selected_realm
    new_state["chapter"] = chapter_state

    return new_state


def get_imprint_tags(imprint_id: str) -> list[str]:
    """Get tags to add to event filtering based on imprint.

    Some imprints may boost certain types of events.

    Args:
        imprint_id: ID of the selected imprint

    Returns:
        List of tags to apply for event filtering
    """
    imprint_tags = {
        "virtue_heart": ["virtue", "moral"],
        "warrior_spirit": ["combat", "conflict"],
        "wise_soul": ["cultivation", "enlightenment"],
        "tyrant_wrath": ["danger", "setback"],
        "buddha_heart": ["virtue", "moral", "healing"],
        "demon_ancestor": ["danger", "conflict", "cultivation"],
        "void_walker": ["fortune", "exploration"],
        "phoenix_nirvana": ["survival", "breakthrough"],
    }

    return imprint_tags.get(imprint_id, [])


def get_imprint_weight_multipliers(imprint_id: str) -> Dict[str, int]:
    """Get weight multipliers for event types based on imprint.

    Imprints can boost or reduce certain event weights.
    Multipliers are in ppm (100000 = 1.0x).

    Args:
        imprint_id: ID of the selected imprint

    Returns:
        Dict mapping event tags to weight multipliers (in ppm)
    """
    multipliers = {
        "virtue_heart": {"moral": 150000, "virtue": 150000},
        "warrior_spirit": {"combat": 150000, "conflict": 150000},
        "wise_soul": {"cultivation": 150000, "enlightenment": 150000},
        "tyrant_wrath": {"danger": 130000, "setback": 130000},
        "buddha_heart": {"moral": 200000, "virtue": 200000, "healing": 200000},
        "demon_ancestor": {"danger": 180000, "conflict": 180000, "cultivation": 150000},
        "void_walker": {"fortune": 180000, "exploration": 180000},
        "phoenix_nirvana": {"breakthrough": 200000, "survival": 200000},
    }

    return multipliers.get(imprint_id, {})


def get_imprint_display_name(imprint_id: str, lang: str = "zh") -> str:
    """Get the display name of an imprint.

    Args:
        imprint_id: ID of the imprint
        lang: Language ("zh" or "en")

    Returns:
        Display name string
    """
    for imprint in IMPRINTS:
        if imprint.id == imprint_id:
            return imprint.name

    return imprint_id


def get_imprint_effects_summary(imprint_id: str, lang: str = "zh") -> list[str]:
    """Get a human-readable summary of imprint effects.

    Args:
        imprint_id: ID of the imprint
        lang: Language ("zh" or "en")

    Returns:
        List of effect description strings
    """
    imprint = None
    for imp in IMPRINTS:
        if imp.id == imprint_id:
            imprint = imp
            break

    if not imprint:
        return []

    summary = []
    for stat_key, value_ppm in imprint.effects.items():
        # Convert ppm to readable format
        value = int(value_ppm)
        percentage = value / 1000  # ppm to percentage

        if stat_key == "hp_max":
            summary.append(f"最大生命值 +{percentage}%")
        elif stat_key == "cultivation_speed":
            summary.append(f"修炼速度 +{percentage}%")
        elif stat_key.startswith("karma_"):
            karma_name = stat_key.replace("karma_", "")
            karma_names_zh = {
                "virtue": "善业",
                "anger": "怒业",
                "greed": "贪业",
                "ignorance": "痴业",
                "jealousy": "嫉业",
                "pride": "慢业",
            }
            name = karma_names_zh.get(karma_name, karma_name)
            summary.append(f"{name} +{percentage}%")
        elif stat_key == "combat_power":
            summary.append(f"战斗力 +{percentage}%")
        elif stat_key == "intimidation":
            summary.append(f"威压 +{percentage}%")
        elif stat_key == "enlightenment":
            summary.append(f"悟性 +{percentage}%")
        elif stat_key == "healing":
            summary.append(f"治疗能力 +{percentage}%")
        elif stat_key == "space_comprehension":
            summary.append(f"空间领悟 +{percentage}%")
        elif stat_key == "escape_chance":
            summary.append(f"逃脱几率 +{percentage}%")
        elif stat_key == "survival_chance":
            summary.append(f"生存几率 +{percentage}%")
        elif stat_key == "fire_affinity":
            summary.append(f"火属性亲和 +{percentage}%")
        else:
            summary.append(f"{stat_key} +{percentage}%")

    return summary
