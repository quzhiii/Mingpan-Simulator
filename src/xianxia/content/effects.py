"""
Effect Hints System

Generates human-readable hints for event effects to display in the UI.
Converts raw effect data into preview strings like "sanity +10%".
"""

from typing import Any, Optional


# Display names for stats (Chinese and English)
STAT_NAMES = {
    # Stats
    "hp": {"zh": "生命", "en": "HP"},
    "sanity": {"zh": "理智", "en": "Sanity"},
    "time": {"zh": "时间", "en": "Time"},
    "money": {"zh": "金钱", "en": "Money"},
    "cultivation": {"zh": "修为", "en": "Cultivation"},
    "spirit": {"zh": "灵力", "en": "Spirit"},

    # Karma types
    "karma_virtue": {"zh": "善业", "en": "Virtue"},
    "karma_anger": {"zh": "怒业", "en": "Anger"},
    "karma_greed": {"zh": "贪业", "en": "Greed"},
    "karma_ignorance": {"zh": "痴业", "en": "Ignorance"},
    "karma_jealousy": {"zh": "嫉业", "en": "Jealousy"},
    "karma_pride": {"zh": "慢业", "en": "Pride"},
}

# Display names for effect types
EFFECT_TYPE_NAMES = {
    "ADD_TAG": {"zh": "获得标签", "en": "Add Tag"},
    "SET_FLAG": {"zh": "设置标记", "en": "Set Flag"},
    "TRIGGER_EVENT": {"zh": "触发事件", "en": "Trigger Event"},
    "CHANGE_LOCATION": {"zh": "移动地点", "en": "Move"},
    "ADD_ITEM": {"zh": "获得物品", "en": "Get Item"},
    "REMOVE_ITEM": {"zh": "失去物品", "en": "Lose Item"},
}


def ppm_to_percentage(ppm: int) -> str:
    """Convert ppm (parts per million) to percentage string.

    Args:
        ppm: Value in parts per million

    Returns:
        Formatted percentage string (e.g., "+10%", "-5%")
    """
    percentage = ppm / 10000  # Convert to percentage
    if percentage >= 0:
        return f"+{percentage:.0f}%"
    else:
        return f"{percentage:.0f}%"


def format_delta_stat_hint(stat: str, delta: int, lang: str = "zh") -> str:
    """Format a stat change hint.

    Args:
        stat: Stat name (e.g., "sanity", "hp")
        delta: Change amount in ppm
        lang: Language ("zh" or "en")

    Returns:
        Formatted hint string
    """
    names = STAT_NAMES.get(stat, {})
    display_name = names.get(lang, stat)

    # For display, convert ppm to a more readable number
    # Stats use ppm directly (e.g., 100000 = 100%)
    if abs(delta) >= 100000:
        # Show as percentage for large changes
        percentage = delta / 1000  # ppm to per-mille, displayed as percentage
        return f"{display_name} {ppm_to_percentage(delta)}"
    else:
        # Show as raw number for small changes
        sign = "+" if delta >= 0 else ""
        return f"{display_name} {sign}{delta // 100}"


def format_delta_karma_hint(karma_type: str, delta: int, lang: str = "zh") -> str:
    """Format a karma change hint.

    Args:
        karma_type: Karma type (e.g., "karma_virtue")
        delta: Change amount in ppm
        lang: Language ("zh" or "en")

    Returns:
        Formatted hint string
    """
    names = STAT_NAMES.get(karma_type, {})
    display_name = names.get(lang, karma_type.replace("karma_", ""))

    return f"{display_name} {ppm_to_percentage(delta)}"


def format_effect_hint(effect: dict[str, Any], lang: str = "zh") -> Optional[str]:
    """Format a single effect into a human-readable hint.

    Args:
        effect: Effect dictionary with keys:
            - type: Effect type (e.g., "delta_stat", "delta_karma", "add_tag")
            - stat/karma_type: Target stat or karma type
            - delta: Change amount (for delta effects)
            - tag/flag/item/etc: Other payload values
        lang: Language ("zh" or "en")

    Returns:
        Formatted hint string or None if effect type is unknown
    """
    # Handle legacy format where type might not be explicit
    effect_type = effect.get("type")

    # Try to infer type from content if not specified
    if effect_type is None:
        if "stat" in effect:
            effect_type = "DELTA_STAT"
        elif "karma_type" in effect:
            effect_type = "DELTA_KARMA"
        elif "tag" in effect:
            effect_type = "ADD_TAG"
        else:
            return None

    effect_type_upper = effect_type.upper()

    # Handle different effect types
    if effect_type_upper == "DELTA_STAT":
        stat = effect.get("stat", "")
        delta = effect.get("delta", 0)
        return format_delta_stat_hint(stat, delta, lang)

    elif effect_type_upper == "DELTA_KARMA":
        karma_type = effect.get("karma_type", "")
        delta = effect.get("delta", 0)
        return format_delta_karma_hint(karma_type, delta, lang)

    elif effect_type_upper == "ADD_TAG":
        tag = effect.get("tag", "")
        names = EFFECT_TYPE_NAMES["ADD_TAG"]
        return f"{names[lang]}: {tag}"

    elif effect_type_upper == "SET_FLAG":
        flag = effect.get("flag", "")
        names = EFFECT_TYPE_NAMES["SET_FLAG"]
        return f"{names[lang]}: {flag}"

    elif effect_type_upper == "TRIGGER_EVENT":
        event_id = effect.get("event_id", "")
        names = EFFECT_TYPE_NAMES["TRIGGER_EVENT"]
        return f"{names[lang]}: {event_id}"

    elif effect_type_upper == "CHANGE_LOCATION":
        location = effect.get("location", "")
        names = EFFECT_TYPE_NAMES["CHANGE_LOCATION"]
        return f"{names[lang]}: {location}"

    elif effect_type_upper == "ADD_ITEM":
        item = effect.get("item", "")
        count = effect.get("count", 1)
        names = EFFECT_TYPE_NAMES["ADD_ITEM"]
        return f"{names[lang]}: {item} x{count}"

    elif effect_type_upper == "REMOVE_ITEM":
        item = effect.get("item", "")
        count = effect.get("count", 1)
        names = EFFECT_TYPE_NAMES["REMOVE_ITEM"]
        return f"{names[lang]}: {item} x{count}"

    return None


def get_effect_hints(effects: list[dict[str, Any]], lang: str = "zh") -> list[str]:
    """Get all effect hints for a list of effects.

    Args:
        effects: List of effect dictionaries
        lang: Language ("zh" or "en")

    Returns:
        List of formatted hint strings
    """
    hints = []
    for effect in effects:
        hint = format_effect_hint(effect, lang)
        if hint:
            hints.append(hint)
    return hints


def get_option_hints(option: dict[str, Any], lang: str = "zh") -> list[str]:
    """Get effect hints for an option.

    Args:
        option: Option dictionary with "effects" key
        lang: Language ("zh" or "en")

    Returns:
        List of formatted hint strings
    """
    effects = option.get("effects", [])
    return get_effect_hints(effects, lang)
