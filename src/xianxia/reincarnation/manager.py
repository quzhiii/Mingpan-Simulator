"""Reincarnation Manager - Handle death and rebirth

Phase B - Death, Bardo, and Inheritance
"""

import random
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

from .config import (
    KARMA_TO_REALM,
    REALM_NAMES,
    INHERITANCE_RATES,
    BardoState,
    DEFAULT_BARDO_DURATION,
    determine_realm_from_karma,
    get_realm_name,
    calculate_inherited_stats,
    get_inheritance_summary,
)


@dataclass
class DeathContext:
    """Context for player death"""
    cause: str  # How the player died
    killer_id: Optional[str]  # Who killed them (if applicable)
    turn: int  # Turn number when died
    realm_at_death: str  # Realm when died
    karma_at_death: Dict[str, int]  # Karma when died
    innate_stats_at_death: Dict[str, int]  # Stats when died


@dataclass
class RebirthResult:
    """Result of reincarnation"""
    new_realm: str  # The realm of the new life
    new_innate_stats: Dict[str, int]  # Inherited stats
    new_karma: Dict[str, int]  # Carried over karma
    body_type: Optional[str]  # Special body type (if any)
    memory_retention: bool  # Whether past life is remembered
    inheritance_summary: str  # Summary of what was inherited


class ReincarnationManager:
    """
    Reincarnation Manager - Handle death and rebirth cycle

    Features:
    - Process death and create bardo state
    - Calculate available realms based on karma
    - Handle realm selection
    - Calculate inheritance
    - Generate new life state
    """

    def __init__(self, bardo_duration: int = DEFAULT_BARDO_DURATION):
        """
        Initialize Reincarnation Manager

        Args:
            bardo_duration: Number of turns player can choose realm
        """
        self.bardo_duration = bardo_duration
        self.bardo_state: Optional[BardoState] = None
        self.death_context: Optional[DeathContext] = None

    def process_death(
        self,
        cause: str,
        killer_id: Optional[str],
        turn: int,
        realm: str,
        karma: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> DeathContext:
        """
        Process player death

        Args:
            cause: Cause of death
            killer_id: Who killed them (if applicable)
            turn: Turn when died
            realm: Realm when died
            karma: Karma when died
            innate_stats: Stats when died

        Returns:
            DeathContext with death information
        """
        context = DeathContext(
            cause=cause,
            killer_id=killer_id,
            turn=turn,
            realm_at_death=realm,
            karma_at_death=karma.copy(),
            innate_stats_at_death=innate_stats.copy()
        )

        self.death_context = context

        # Create bardo state
        suggested_realms = self._get_available_realms(karma)

        self.bardo_state = BardoState(
            turns_remaining=self.bardo_duration,
            suggested_realms=suggested_realms,
            karma_analysis=karma.copy(),
            past_life_summary=self._generate_past_life_summary(context)
        )

        return context

    def _get_available_realms(self, karma: Dict[str, int]) -> List[str]:
        """Get list of available realms based on karma"""
        # Primary realm based on dominant karma
        primary = determine_realm_from_karma(karma)

        # Secondary options (realms with karma > 30%)
        secondary = []
        threshold = 300000  # 30%

        for karma_type, value in karma.items():
            if value >= threshold and karma_type != "virtue":
                realm = KARMA_TO_REALM.get(karma_type)
                if realm and realm not in secondary:
                    secondary.append(realm)

        # Human is always an option (from virtue or default)
        available = list(set([primary] + secondary))

        # Ensure human is in options
        if "human" not in available:
            available.append("human")

        return available

    def _generate_past_life_summary(self, context: DeathContext) -> str:
        """Generate summary of past life"""
        lines = []
        lines.append(f"Died at turn {context.turn}")
        lines.append(f"Realm: {context.realm_at_death}")
        lines.append(f"Cause: {context.cause}")

        # Add karma summary
        total_karma = sum(context.karma_at_death.values())
        lines.append(f"Total Karma: {total_karma / 10000:.1f}%")

        # Add dominant karma
        max_karma_type = max(context.karma_at_death, key=context.karma_at_death.get)
        lines.append(f"Dominant Karma: {max_karma_type}")

        return "\n".join(lines)

    def choose_realm(
        self,
        chosen_realm: str,
        rng: Optional[random.Random] = None
    ) -> RebirthResult:
        """
        Choose a realm for rebirth

        Args:
            chosen_realm: The realm to be reborn into
            rng: Random number generator (for deterministic results)

        Returns:
            RebirthResult with new life information
        """
        if not self.death_context:
            raise RuntimeError("No death context - must process_death first")

        if not self.bardo_state:
            raise RuntimeError("No bardo state - must process_death first")

        if chosen_realm not in self.bardo_state.suggested_realms:
            raise ValueError(f"Realm {chosen_realm} not available. Options: {self.bardo_state.suggested_realms}")

        if rng is None:
            rng = random.Random(self.death_context.turn)  # Seeded with turn number

        # Calculate inheritance
        new_stats = calculate_inherited_stats(
            self.death_context.innate_stats_at_death,
            self.death_context.karma_at_death
        )

        # Karma is fully carried over
        new_karma = self.death_context.karma_at_death.copy()

        # Determine memory retention
        memory_chance = INHERITANCE_RATES.get("realm_memory", 500000)
        memory_retention = rng.random() * 1000000 < memory_chance

        # Determine body type (for special cases)
        body_type = self._determine_body_type(chosen_realm, new_karma, rng)

        # Generate inheritance summary
        inheritance_summary = get_inheritance_summary(self.death_context)

        result = RebirthResult(
            new_realm=chosen_realm,
            new_innate_stats=new_stats,
            new_karma=new_karma,
            body_type=body_type,
            memory_retention=memory_retention,
            inheritance_summary=inheritance_summary
        )

        return result

    def _determine_body_type(
        self,
        realm: str,
        karma: Dict[str, int],
        rng: random.Random
    ) -> Optional[str]:
        """Determine if special body type is granted"""
        if realm == "human":
            # High virtue may grant special body
            virtue = karma.get("virtue", 0)
            if virtue > 800000:  # 80%+ virtue
                return "spiritual_root"  # 灵根
            elif virtue > 600000:  # 60%+ virtue
                return "talented"  # 天才

        elif realm == "heaven":
            return "celestial"  # 天人

        elif realm == "asura":
            return "warrior"  # 武体

        return None

    def format_bardo_display(self) -> str:
        """Format bardo state for display"""
        if not self.bardo_state:
            return "No bardo state"

        lines = []
        lines.append("=" * 50)
        lines.append("BARDO STATE (中阴身状态)")
        lines.append("=" * 50)

        lines.append(f"\nTurns remaining: {self.bardo_state.turns_remaining}")
        lines.append(f"\n{self.bardo_state.past_life_summary}")

        lines.append(f"\nAvailable Realms:")
        for i, realm in enumerate(self.bardo_state.suggested_realms, 1):
            lines.append(f"  {i}. {get_realm_name(realm)}")

        lines.append("\n" + "=" * 50)
        return "\n".join(lines)

    def format_rebirth_display(self, result: RebirthResult) -> str:
        """Format rebirth result for display"""
        lines = []
        lines.append("=" * 50)
        lines.append("REBIRTH (转世)")
        lines.append("=" * 50)

        lines.append(f"\nNew Realm: {get_realm_name(result.new_realm)}")

        if result.body_type:
            lines.append(f"Body Type: {result.body_type}")

        if result.memory_retention:
            lines.append(f"Memory: Past life memories retained")
        else:
            lines.append(f"Memory: Past life forgotten")

        lines.append(f"\n{result.inheritance_summary}")

        lines.append("\n" + "=" * 50)
        return "\n".join(lines)

    def decrement_bardo_turns(self) -> int:
        """Decrement bardo turns remaining"""
        if self.bardo_state:
            self.bardo_state.turns_remaining -= 1
            return self.bardo_state.turns_remaining
        return 0

    @property
    def is_in_bardo(self) -> bool:
        """Check if currently in bardo state"""
        return self.bardo_state is not None and self.bardo_state.turns_remaining > 0

    def clear_bardo(self) -> None:
        """Clear bardo state (after rebirth)"""
        self.bardo_state = None
        self.death_context = None
