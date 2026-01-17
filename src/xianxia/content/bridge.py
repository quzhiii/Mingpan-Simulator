"""
Reincarnation Bridge - Connects real world death to xianxia rebirth

Handles:
- Two paths to reincarnation (death OR awakening)
- Karmic imprint selection (3 choices, deterministic)
- Chapter transition (real world -> bardo -> xianxia)

M5-2: Deterministic imprint generation using seed + state + manifest
"""

from dataclasses import dataclass
from typing import Optional
from enum import Enum

from ..rng import seeded_rng_from_state
from ..engine.chapter import Chapter


class ReincarnationPath(Enum):
    """Path to reincarnation."""
    DEATH = "death"  # Natural death leads to bardo
    AWAKENING = "awakening"  # Spiritual awakening during lifetime


@dataclass
class KarmicImprint:
    """A karmic imprint that the player can carry to the next life."""
    id: str
    name: str
    description: str
    effects: dict  # Stat modifications for next life
    karma_requirement: dict  # Required karma to select
    rarity: str = "common"  # common, rare, legendary


# Available imprints (8 total: 2 common, 2 rare, 4 legendary)
IMPRINTS = [
    # Common (2)
    KarmicImprint(
        id="virtue_heart",
        name="善心印记",
        description="善良的本质让你在修仙路上更容易获得正果。",
        effects={"karma_virtue": 100000, "cultivation_speed": 20000},
        karma_requirement={"virtue": 500000},
        rarity="common"
    ),
    KarmicImprint(
        id="warrior_spirit",
        name="武魂印记",
        description="不屈的武者之魂，战斗中更具优势。",
        effects={"combat_power": 50000, "hp_max": 100000},
        karma_requirement={"anger": 400000},
        rarity="common"
    ),
    # Rare (2)
    KarmicImprint(
        id="wise_soul",
        name="慧根印记",
        description="天资聪颖，悟性过人。",
        effects={"cultivation_speed": 50000, "enlightenment": 30000},
        karma_requirement={"virtue": 400000, "pride": 300000},
        rarity="rare"
    ),
    KarmicImprint(
        id="tyrant_wrath",
        name="霸体印记",
        description="霸道之气，威压四方。",
        effects={"intimidation": 80000, "karma_anger": 50000},
        karma_requirement={"anger": 600000, "greed": 400000},
        rarity="rare"
    ),
    # Legendary (4)
    KarmicImprint(
        id="buddha_heart",
        name="佛心印记",
        description="慈悲为怀，普度众生。",
        effects={"karma_virtue": 200000, "healing": 100000},
        karma_requirement={"virtue": 800000},
        rarity="legendary"
    ),
    KarmicImprint(
        id="demon_ancestor",
        name="魔祖印记",
        description="魔道传承，威震三界。",
        effects={"cultivation_speed": 100000, "karma_anger": 150000},
        karma_requirement={"anger": 700000, "greed": 600000},
        rarity="legendary"
    ),
    KarmicImprint(
        id="void_walker",
        name="虚空印记",
        description="感悟虚空之道，玄妙莫测。",
        effects={"space_comprehension": 150000, "escape_chance": 100000},
        karma_requirement={"virtue": 300000, "ignorance": 500000},
        rarity="legendary"
    ),
    KarmicImprint(
        id="phoenix_nirvana",
        name="涅槃印记",
        description="浴火重生，不死不灭。",
        effects={"survival_chance": 200000, "fire_affinity": 100000},
        karma_requirement={"virtue": 600000},
        rarity="legendary"
    ),
]


class ReincarnationBridge:
    """Handles the transition from real world to xianxia world."""

    def __init__(self, world_seed: int):
        self.world_seed = world_seed
        self._rng = seeded_rng_from_state(world_seed, 0, "bridge_init")
        self._selected_imprint: Optional[KarmicImprint] = None
        # Legacy compatibility
        self._current_chapter = Chapter.REAL_WORLD
        self._bardo_turns_remaining = 0
        self._death_context: Optional[dict] = None

    def check_death_trigger(
        self,
        hp: int,
        turn: int,
        karma_vector: dict
    ) -> bool:
        """Check if death should trigger reincarnation.

        Args:
            hp: Current HP
            turn: Current turn
            karma_vector: Current karma values

        Returns:
            True if reincarnation should trigger
        """
        # Death trigger: HP <= 0
        if hp <= 0:
            return True

        # Awakening trigger: special event (high virtue requirement)
        if karma_vector.get("virtue", 0) > 800000:
            # Small chance each turn after turn 20
            if turn > 20:
                rng = seeded_rng_from_state(self.world_seed, turn, "awakening_check")
                return rng.randint(1, 1000) <= 10  # 1% chance per turn

        return False

    def get_trigger_path(self, hp: int) -> str:
        """Determine which path triggered reincarnation."""
        if hp <= 0:
            return ReincarnationPath.DEATH
        return ReincarnationPath.AWAKENING

    def get_available_realms(self, karma_vector: dict) -> list[dict]:
        """Get available realms based on karma.

        Args:
            karma_vector: Current karma values

        Returns:
            List of available realms with info
        """
        from ..reincarnation.config import KARMA_TO_REALM, REALM_NAMES

        # Find dominant karma
        max_karma = max(karma_vector.values(), default=0)
        available = []

        for karma_type, value in karma_vector.items():
            if value == max_karma and value > 300000:
                realm_id = KARMA_TO_REALM.get(karma_type, "human")
                available.append({
                    "id": realm_id,
                    "name": REALM_NAMES.get(realm_id, realm_id),
                    "from_karma": karma_type,
                    "value": value
                })

        # Always add human as fallback
        if not any(r["id"] == "human" for r in available):
            available.append({
                "id": "human",
                "name": REALM_NAMES["human"],
                "from_karma": "virtue",
                "value": karma_vector.get("virtue", 0)
            })

        # Special: cultivator option (requires awakening)
        available.append({
            "id": "cultivator",
            "name": "修仙者（平行世界）",
            "from_karma": "special",
            "value": 0,
            "is_special": True
        })

        return available

    def enter_bardo(self, death_context: dict) -> dict:
        """Enter the bardo state between death and rebirth (legacy method).

        Args:
            death_context: Information about the death/awakening

        Returns:
            Bardo state information
        """
        self._death_context = death_context
        self._current_chapter = Chapter.BARDO
        self._bardo_turns_remaining = 3  # 3 turns in bardo

        return {
            "chapter": Chapter.BARDO,
            "turns_remaining": self._bardo_turns_remaining,
            "death_context": death_context,
            "message": self._get_bardo_intro_message(death_context)
        }

    def _get_bardo_intro_message(self, death_context: dict) -> str:
        """Get the introductory message for bardo state."""
        path = death_context.get("path", ReincarnationPath.DEATH)

        if path == ReincarnationPath.DEATH or path == "death":
            return """
            === 中阴身 ===

            你的意识从肉体中解脱，漂浮在一片虚空中。
            这是中阴身状态——生与死之间的中间状态。

            前方显现出六道轮转的光芒，每一道光代表一种可能的来世。
            你可以选择跟随哪道光芒，也可以凭借业力强行开辟新的道路。

            距离转世还有 3 个回合...
            """
        else:  # AWAKENING
            return """
            === 觉悟时刻 ===

            在一次顿悟中，你看到了凡人生命的局限。
            修仙之路向你展现，这是超越生死的机会。

            你可以选择放下凡尘，踏上求道之路。
            也可以继续凡人的生活，等待来世的机缘。

            距离选择还有 3 个回合...
            """

    def get_current_chapter(self) -> Chapter:
        """Get the current chapter."""
        return self._current_chapter

    def is_in_bardo(self) -> bool:
        """Check if currently in bardo state."""
        return self._current_chapter == Chapter.BARDO

    def advance_bardo_turn(self) -> Optional[dict]:
        """Advance one turn in bardo state.

        Returns:
            None if still in bardo, transition info if bardo ends
        """
        if not self.is_in_bardo():
            return None

        self._bardo_turns_remaining -= 1

        if self._bardo_turns_remaining <= 0:
            # Bardo ending, must choose now
            return {
                "bardo_ending": True,
                "message": "转世的时刻到了，你必须做出选择！"
            }

        return {
            "turns_remaining": self._bardo_turns_remaining,
            "message": f"距离转世还有 {self._bardo_turns_remaining} 个回合..."
        }

    def get_available_imprints(
        self,
        karma_vector: dict,
        turn: int = 0,
        manifest_sha256: Optional[str] = None
    ) -> list[KarmicImprint]:
        """Get available imprints based on karma requirements (deterministic).

        M5-2: Deterministic imprint generation using f(seed, state, manifest)

        Args:
            karma_vector: Current karma values
            turn: Current turn number (for determinism, defaults to 0 for backward compatibility)
            manifest_sha256: Content manifest hash (for determinism)

        Returns:
            List of exactly 3 available imprints (guaranteed 1 common)
        """
        # Step 1: Filter imprints by karma requirements
        available = []

        for imprint in IMPRINTS:
            # Check karma requirements
            meets_requirement = True
            for karma_type, required_value in imprint.karma_requirement.items():
                if karma_vector.get(karma_type, 0) < required_value:
                    meets_requirement = False
                    break

            if meets_requirement:
                available.append(imprint)

        # Step 2: Separate by rarity
        legendary = [im for im in available if im.rarity == "legendary"]
        rare = [im for im in available if im.rarity == "rare"]
        common = [im for im in available if im.rarity == "common"]

        # Step 3: Deterministic selection using seed + turn + manifest
        # Create RNG for deterministic selection
        rng_seed = self.world_seed + turn
        if manifest_sha256:
            # Incorporate manifest hash into seed (take first 8 chars as hex)
            hash_part = int(manifest_sha256[:8], 16)
            rng_seed ^= hash_part
        rng = seeded_rng_from_state(rng_seed, turn, "imprint_selection")

        selected = []

        # Select 1 legendary if available (50% chance)
        if legendary and rng.randint(1, 100) <= 50:
            selected.append(legendary[rng.randint(0, len(legendary) - 1)])

        # Select 1 rare if available (70% chance)
        if rare and len(selected) < 3:
            if rng.randint(1, 100) <= 70:
                selected.append(rare[rng.randint(0, len(rare) - 1)])

        # Fill with common (guaranteed at least 1)
        if len(selected) < 3:
            # Add common imprints until we have 3
            remaining_slots = 3 - len(selected)
            # Use the common imprints in deterministic order
            for imprint in common:
                if len(selected) >= 3:
                    break
                if imprint not in selected:
                    selected.append(imprint)

        # If still less than 3 (no common available), add from any available
        if len(selected) < 3:
            for imprint in available:
                if len(selected) >= 3:
                    break
                if imprint not in selected:
                    selected.append(imprint)

        # If still less than 3 (very low karma), add all common imprints regardless
        while len(selected) < 3:
            for imprint in IMPRINTS:
                if imprint.rarity == "common" and imprint not in selected:
                    selected.append(imprint)
                    break
            else:
                break

        return selected[:3]

    def select_imprint(self, imprint_id: str) -> KarmicImprint:
        """Select an imprint for the next life.

        Args:
            imprint_id: ID of the selected imprint

        Returns:
            The selected imprint
        """
        for imprint in IMPRINTS:
            if imprint.id == imprint_id:
                self._selected_imprint = imprint
                return imprint

        raise ValueError(f"Imprint not found: {imprint_id}")

    def transition_to_xianxia(self, realm: str, imprint_id: str) -> dict:
        """Transition from bardo to xianxia world.

        Args:
            realm: Selected realm/rebirth destination
            imprint_id: Selected imprint ID

        Returns:
            New game state for xianxia chapter
        """
        imprint = self.select_imprint(imprint_id)
        self._current_chapter = Chapter.XIANXIA
        self._bardo_turns_remaining = 0

        return {
            "chapter": Chapter.XIANXIA,
            "realm": realm,
            "imprint": {
                "id": imprint.id,
                "name": imprint.name,
                "effects": imprint.effects
            },
            "world_seed": self.world_seed,
            "message": f"""
            === 轮回转世 ===

            你带着{imprint.name}踏入了新的世界。
            这是平行时空中的修仙世界...

            前世因果已结，来世修仙之路正式开启！
            """
        }


def create_reincarnation_bridge(world_seed: int) -> ReincarnationBridge:
    """Factory function to create a reincarnation bridge.

    Args:
        world_seed: The game world seed

    Returns:
        ReincarnationBridge instance
    """
    return ReincarnationBridge(world_seed)


# Chapter transition messages for UI
CHAPTER_TRANSITIONS = {
    "real_world_to_bardo": {
        "title": "中阴身",
        "subtitle": "生死之间的中间状态",
        "overlay": True,
        "animation": "fade_to_black",
        "duration_ms": 2000
    },
    "bardo_to_xianxia": {
        "title": "轮回转世",
        "subtitle": "踏入修仙世界",
        "overlay": True,
        "animation": "seal_stamp",
        "duration_ms": 3000
    },
    "real_world_to_xianxia_direct": {
        "title": "觉悟",
        "subtitle": "踏入修仙之路",
        "overlay": True,
        "animation": "golden_light",
        "duration_ms": 2500
    }
}
