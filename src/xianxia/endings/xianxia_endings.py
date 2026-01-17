"""
Xianxia Phase Endings - M5-4

Phase endings that can be reached within 5-10 turns in xianxia chapter.
"""

from enum import Enum
from typing import Optional
from dataclasses import dataclass


class XianxiaEndingType(str, Enum):
    """Types of endings in xianxia chapter."""
    EARLY_DEATH = "early_death"  # Died within 5 turns
    CULTIVATION_FAILURE = "cultivation_failure"  # Failed to breakthrough
    BREAKTHROUGH_ZHUJI = "breakthrough_zhuji"  # Reached Zhuji (Foundation Establishment)
    BREAKTHROUGH_JINDAN = "breakthrough_jindan"  # Reached Jindan (Core Formation)
    BREAKTHROUGH_YUANYING = "breakthrough_yuanying"  # Reached Yuanying (Nascent Soul)
    ASCENSION = "ascension"  # Ascended to immortal realm
    DEMONIC_PATH = "demonic_path"  # Chose dark cultivation
    RENUNCIATION = "renunciation"  # Gave up cultivation


@dataclass
class XianxiaEnding:
    """A xianxia phase ending."""
    ending_type: XianxiaEndingType
    name: str
    description_zh: str
    description_en: str
    min_turns: int  # Minimum turns to reach this ending
    max_turns: int  # Maximum turns to reach this ending
    conditions: dict  # Conditions to trigger this ending


# Xianxia phase endings (reachable in 5-10 turns)
XIANXIA_ENDINGS = [
    # Negative endings
    XianxiaEnding(
        ending_type=XianxiaEndingType.EARLY_DEATH,
        name="早夭",
        description_zh="修仙之路凶险异常，你在初期就不幸陨落。也许是机缘未到，来世再续仙缘。",
        description_en="The path of cultivation is treacherous. You fell early in your journey. Perhaps your fortune has not yet arrived.",
        min_turns=1,
        max_turns=5,
        conditions={"hp": 0, "realm": "outer_disciple"}
    ),
    XianxiaEnding(
        ending_type=XianxiaEndingType.CULTIVATION_FAILURE,
        name="修仙失败",
        description_zh="多年苦修却毫无突破，你心灰意冷，最终选择回归凡尘。",
        description_en="After years of cultivation with no breakthrough, you became discouraged and chose to return to the mortal world.",
        min_turns=5,
        max_turns=10,
        conditions={"turn_without_breakthrough": 10, "max_realm": "outer_disciple"}
    ),

    # Positive endings (breakthrough)
    XianxiaEnding(
        ending_type=XianxiaEndingType.BREAKTHROUGH_ZHUJI,
        name="筑基有成",
        description_zh="你成功筑基，踏入修仙大道！从此辟谷不食，寿元大增。",
        description_en="You successfully established your foundation! You no longer need food and your lifespan has greatly increased.",
        min_turns=5,
        max_turns=10,
        conditions={"realm": "zhuji", "breakthrough_count": 1}
    ),
    XianxiaEnding(
        ending_type=XianxiaEndingType.BREAKTHROUGH_JINDAN,
        name="金丹大道",
        description_zh="你凝结金丹，成为一方高手！内丹已成，法力滔天。",
        description_en="You condensed your core and became a master! Your internal core is formed, with immense magical power.",
        min_turns=7,
        max_turns=10,
        conditions={"realm": "jindan", "breakthrough_count": 2}
    ),
    XianxiaEnding(
        ending_type=XianxiaEndingType.BREAKTHROUGH_YUANYING,
        name="元婴老祖",
        description_zh="你凝聚元婴，成就老祖之位！一念之间，千里之外取人首级。",
        description_en="You formed your Nascent Soul and became an elder! With a single thought, you can take heads from thousands of miles away.",
        min_turns=9,
        max_turns=10,
        conditions={"realm": "yuanying", "breakthrough_count": 3}
    ),

    # Special endings
    XianxiaEnding(
        ending_type=XianxiaEndingType.ASCENSION,
        name="飞升成仙",
        description_zh="天道认可，白日飞升！你肉身成圣，位列仙班，逍遥于天地之间。",
        description_en="Recognized by the Heavenly Dao, you ascended in broad daylight! Your body became holy, ranked among immortals.",
        min_turns=10,
        max_turns=10,
        conditions={"realm": "huashen", "ascension_triggered": True}
    ),
    XianxiaEnding(
        ending_type=XianxiaEndingType.DEMONIC_PATH,
        name="魔道求索",
        description_zh="你选择走魔道，以杀证道，虽然实力大增，但心魔深种。",
        description_en="You chose the demonic path, proving the way through killing. Your power grew greatly, but inner demons took deep root.",
        min_turns=5,
        max_turns=10,
        conditions={"karma_anger": 700000, "cultivation_method": "demonic"}
    ),
    XianxiaEnding(
        ending_type=XianxiaEndingType.RENUNCIATION,
        name="看破红尘",
        description_zh="在修仙过程中，你领悟了更高层次的道理，选择放下执念，回归平静。",
        description_en="During cultivation, you realized a higher truth and chose to let go of attachments, returning to peace.",
        min_turns=5,
        max_turns=10,
        conditions={"karma_virtue": 800000, "renunciation_choice": True}
    ),
]


def check_xianxia_ending(
    turn: int,
    realm: str,
    hp: int,
    karma_vector: dict,
    breakthrough_count: int = 0,
    cultivation_method: str = "normal",
    renunciation_choice: bool = False
) -> Optional[XianxiaEnding]:
    """Check if any xianxia ending is triggered.

    Args:
        turn: Current turn in xianxia chapter
        realm: Current cultivation realm
        hp: Current HP
        karma_vector: Current karma values
        breakthrough_count: Number of breakthroughs achieved
        cultivation_method: Type of cultivation (normal/demonic)
        renunciation_choice: Whether player chose to renounce

    Returns:
        XianxiaEnding if triggered, None otherwise
    """
    # Check early death
    if hp <= 0 and turn <= 5:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.EARLY_DEATH:
                return ending

    # Check cultivation failure
    if turn >= 10 and realm in ["outer_disciple", "inner_disciple"]:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.CULTIVATION_FAILURE:
                return ending

    # Check breakthrough endings
    realm_levels = {
        "outer_disciple": 0,
        "inner_disciple": 0,
        "zhuji": 1,
        "jindan": 2,
        "yuanying": 3,
        "huashen": 4,
    }

    current_level = realm_levels.get(realm, 0)

    if current_level >= 1 and turn >= 5:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.BREAKTHROUGH_ZHUJI:
                return ending

    if current_level >= 2 and turn >= 7:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.BREAKTHROUGH_JINDAN:
                return ending

    if current_level >= 3 and turn >= 9:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.BREAKTHROUGH_YUANYING:
                return ending

    if current_level >= 4 and turn >= 10:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.ASCENSION:
                return ending

    # Check special endings
    if karma_vector.get("anger", 0) >= 700000 and cultivation_method == "demonic":
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.DEMONIC_PATH:
                return ending

    if karma_vector.get("virtue", 0) >= 800000 and renunciation_choice:
        for ending in XIANXIA_ENDINGS:
            if ending.ending_type == XianxiaEndingType.RENUNCIATION:
                return ending

    return None


def get_ending_description(ending_type: XianxiaEndingType, lang: str = "zh") -> str:
    """Get the description for an ending type.

    Args:
        ending_type: Type of ending
        lang: Language ("zh" or "en")

    Returns:
        Description string
    """
    for ending in XIANXIA_ENDINGS:
        if ending.ending_type == ending_type:
            return ending.description_zh if lang == "zh" else ending.description_en
    return ""


def get_ending_name(ending_type: XianxiaEndingType, lang: str = "zh") -> str:
    """Get the name for an ending type.

    Args:
        ending_type: Type of ending
        lang: Language ("zh" or "en")

    Returns:
        Name string
    """
    for ending in XIANXIA_ENDINGS:
        if ending.ending_type == ending_type:
            return ending.name
    return ending_type.value
