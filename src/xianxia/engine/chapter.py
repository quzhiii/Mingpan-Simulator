"""
Chapter System - State Machine for Game Chapters

Manages chapter transitions between real world, bardo (intermediate state),
and xianxia (cultivation world).
"""

from enum import Enum
from typing import Optional, Tuple

from pydantic import BaseModel, Field


class Chapter(str, Enum):
    """Game chapters."""
    REAL_WORLD = "real_world"
    BARDO = "bardo"
    XIANXIA = "xianxia"
    ENDING = "ending"


class ChapterTransitionError(Exception):
    """Error when chapter transition is invalid."""

    def __init__(self, message: str, from_chapter: Chapter, to_chapter: Chapter):
        self.from_chapter = from_chapter
        self.to_chapter = to_chapter
        super().__init__(message)


class ChapterState(BaseModel):
    """Chapter state information."""

    current: Chapter = Field(default=Chapter.REAL_WORLD, description="Current chapter")
    turn_in_chapter: int = Field(default=0, description="Turns spent in current chapter")
    transition_reason: Optional[str] = Field(None, description="Reason for last transition")

    # Bardo-specific state
    bardo_turns_remaining: int = Field(default=0, description="Turns remaining in bardo")
    selected_realm: Optional[str] = Field(None, description="Selected realm after bardo")
    selected_imprint: Optional[str] = Field(None, description="Selected karmic imprint")

    class Config:
        use_enum_values = True


class ChapterStateMachine:
    """State machine for managing chapter transitions."""

    # Valid transitions
    VALID_TRANSITIONS = {
        Chapter.REAL_WORLD: {Chapter.BARDO, Chapter.ENDING},
        Chapter.BARDO: {Chapter.XIANXIA, Chapter.REAL_WORLD, Chapter.ENDING},
        Chapter.XIANXIA: {Chapter.ENDING},
        Chapter.ENDING: set(),  # Ending is terminal
    }

    # Trigger conditions for real -> bardo transition
    VIRTUE_AWAKENING_THRESHOLD = 800000  # 80% virtue

    @staticmethod
    def can_transition(from_chapter: Chapter, to_chapter: Chapter) -> bool:
        """Check if transition is valid.

        Args:
            from_chapter: Current chapter
            to_chapter: Target chapter

        Returns:
            True if transition is allowed
        """
        valid_targets = ChapterStateMachine.VALID_TRANSITIONS.get(from_chapter, set())
        return to_chapter in valid_targets

    @staticmethod
    def check_death_trigger(hp: int, max_hp: int) -> bool:
        """Check if death trigger condition is met.

        Args:
            hp: Current HP
            max_hp: Maximum HP

        Returns:
            True if HP <= 0 (death trigger)
        """
        return hp <= 0

    @staticmethod
    def check_virtue_awakening(karma_vector: dict[str, int]) -> bool:
        """Check if virtue awakening trigger is met.

        Args:
            karma_vector: Karma vector with virtue key

        Returns:
            True if virtue > 80%
        """
        virtue = karma_vector.get("virtue", 0)
        return virtue >= ChapterStateMachine.VIRTUE_AWAKENING_THRESHOLD

    @staticmethod
    def check_bardo_entry_conditions(hp: int, max_hp: int, karma_vector: dict[str, int]) -> Tuple[bool, str]:
        """Check if conditions for entering bardo are met.

        Args:
            hp: Current HP
            max_hp: Maximum HP
            karma_vector: Karma vector

        Returns:
            (should_enter, reason) tuple
        """
        # Check death trigger
        if ChapterStateMachine.check_death_trigger(hp, max_hp):
            return True, "death"

        # Check virtue awakening
        if ChapterStateMachine.check_virtue_awakening(karma_vector):
            return True, "virtue_awakening"

        return False, ""

    @staticmethod
    def validate_transition(
        current_chapter: Chapter,
        target_chapter: Chapter,
        hp: int = 100000,
        max_hp: int = 100000,
        karma_vector: Optional[dict[str, int]] = None
    ) -> Tuple[bool, Optional[str]]:
        """Validate a chapter transition with context-specific checks.

        Args:
            current_chapter: Current chapter
            target_chapter: Target chapter
            hp: Current HP (for death trigger)
            max_hp: Maximum HP
            karma_vector: Karma vector (for virtue awakening)

        Returns:
            (is_valid, error_message) tuple
        """
        # Check if transition is valid in state machine
        if not ChapterStateMachine.can_transition(current_chapter, target_chapter):
            return False, f"Cannot transition from {current_chapter} to {target_chapter}"

        # Context-specific validation
        if current_chapter == Chapter.REAL_WORLD and target_chapter == Chapter.BARDO:
            # Must meet trigger conditions
            should_enter, reason = ChapterStateMachine.check_bardo_entry_conditions(
                hp, max_hp, karma_vector or {}
            )
            if not should_enter:
                return False, f"Bardo entry conditions not met (need death or virtue > 80%)"

        return True, None

    @staticmethod
    def create_bardo_state() -> ChapterState:
        """Create initial bardo state.

        Returns:
            ChapterState configured for bardo
        """
        return ChapterState(
            current=Chapter.BARDO,
            turn_in_chapter=0,
            bardo_turns_remaining=3,  # 3 turns to choose
            transition_reason="enter_bardo"
        )

    @staticmethod
    def create_xianxia_state(
        selected_realm: str,
        selected_imprint: str
    ) -> ChapterState:
        """Create initial xianxia state after bardo.

        Args:
            selected_realm: Selected realm (e.g., "outer_disciple")
            selected_imprint: Selected karmic imprint ID

        Returns:
            ChapterState configured for xianxia
        """
        return ChapterState(
            current=Chapter.XIANXIA,
            turn_in_chapter=0,
            selected_realm=selected_realm,
            selected_imprint=selected_imprint,
            transition_reason="reincarnation"
        )


def get_chapter_display_name(chapter: Chapter, lang: str = "zh") -> str:
    """Get display name for a chapter.

    Args:
        chapter: Chapter enum value
        lang: Language ("zh" or "en")

    Returns:
        Display name string
    """
    names = {
        Chapter.REAL_WORLD: {"zh": "现实世界", "en": "Real World"},
        Chapter.BARDO: {"zh": "中阴身", "en": "Bardo"},
        Chapter.XIANXIA: {"zh": "修仙世界", "en": "Xianxia World"},
        Chapter.ENDING: {"zh": "结局", "en": "Ending"},
    }
    return names.get(chapter, {}).get(lang, chapter.value)
