"""Choice Engine - Manages player choice events

Phase B - Choice System
Deterministic choice selection based on player state and seed
"""

import random
from pathlib import Path
from typing import List, Dict, Optional, Any
import yaml

from .models import ChoiceEvent, ChoiceOption, ChoiceTrigger
from ..engine.state import WorldState, EntityState
from ..engine.events.models import create_event
from ..engine.events.event_types import EventType
from ..engine.events.payloads import ChoiceEventTriggeredPayload, ChoiceMadePayload


class ChoiceEngine:
    """
    Choice Engine - Manages player choice events

    Features:
    - Load choice events from YAML configuration
    - Trigger eligible events based on player state
    - Validate choice requirements
    - Resolve choice outcomes deterministically
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize Choice Engine

        Args:
            config_path: Path to choice_events.yml file
        """
        if config_path is None:
            # Use package data directory
            from ..cli.paths import get_data_dir
            config_path = get_data_dir() / "choice_events.yml"

        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        self.events: List[ChoiceEvent] = []
        for event_data in config.get("events", []):
            self.events.append(ChoiceEvent.from_dict(event_data))

        # Track triggered events (for one_time events)
        self._triggered_events: set[str] = set()

    def get_eligible_events(
        self,
        state: WorldState,
        rng: random.Random
    ) -> List[ChoiceEvent]:
        """
        Get eligible choice events for current state

        Args:
            state: Current world state
            rng: Random number generator (seeded)

        Returns:
            List of eligible choice events
        """
        player = state.player
        eligible = []

        for event in self.events:
            # Skip if already triggered (for one_time events)
            if event.trigger.one_time and event.id in self._triggered_events:
                continue

            # Check trigger conditions
            if self._check_trigger(event.trigger, player, state):
                eligible.append(event)

        return eligible

    def _check_trigger(
        self,
        trigger: ChoiceTrigger,
        player: EntityState,
        state: WorldState
    ) -> bool:
        """Check if trigger conditions are met"""
        # Turn range check
        current_turn = state.turn_count
        if current_turn < trigger.turn_min or current_turn > trigger.turn_max:
            return False

        # Realm check
        if trigger.required_realms:
            if player.realm not in trigger.required_realms:
                return False

        # Location check
        if trigger.required_locations:
            if player.location not in trigger.required_locations:
                return False

        return True

    def trigger_event(
        self,
        event: ChoiceEvent,
        player_id: str,
        turn: int,
        timestamp: str
    ) -> Any:
        """
        Trigger a choice event

        Args:
            event: The choice event to trigger
            player_id: Player entity ID
            turn: Current turn number
            timestamp: Event timestamp

        Returns:
            ChoiceEventTriggered event
        """
        # Mark as triggered
        if event.trigger.one_time:
            self._triggered_events.add(event.id)

        # Prepare choice options
        choice_options = []
        for option in event.choices:
            choice_options.append({
                "id": option.id,
                "text": option.text,
                "requirements": option.requirements or {},
            })

        payload = ChoiceEventTriggeredPayload(
            entity_id=player_id,
            event_id=event.id,
            choice_options=choice_options
        )

        return create_event(
            EventType.CHOICE_EVENT_TRIGGERED,
            payload,
            turn=turn,
            timestamp=timestamp
        )

    def check_choice_requirements(
        self,
        option: ChoiceOption,
        player: EntityState
    ) -> tuple[bool, str]:
        """
        Check if player meets choice requirements

        Returns:
            (can_choose, error_message)
        """
        reqs = option.requirements or {}

        # Check stat requirements
        for stat, min_ppm in reqs.get("stat_min_ppm", {}).items():
            current_value = player.innate_stats.get(stat, 1000000)
            if current_value < min_ppm:
                return False, f"Requires {stat} >= {min_ppm / 10000:.0f}%"

        # Check item requirements
        if "has_item" in reqs:
            item_id = reqs["has_item"]
            min_qty = reqs.get("min_quantity", 1)
            current_qty = player.inventory.get(item_id, 0)
            if current_qty < min_qty:
                return False, f"Requires {min_qty}x {item_id}"

        return True, ""

    def make_choice(
        self,
        event_id: str,
        choice_id: str,
        player_id: str,
        turn: int,
        timestamp: str
    ) -> Any:
        """
        Create a choice made event

        Args:
            event_id: The choice event ID
            choice_id: The selected choice ID
            player_id: Player entity ID
            turn: Current turn number
            timestamp: Event timestamp

        Returns:
            ChoiceMade event
        """
        # Find the event and choice
        event = next((e for e in self.events if e.id == event_id), None)
        if not event:
            raise ValueError(f"Event not found: {event_id}")

        choice_index = -1
        for i, choice in enumerate(event.choices):
            if choice.id == choice_id:
                choice_index = i
                break

        if choice_index == -1:
            raise ValueError(f"Choice not found: {choice_id} in event {event_id}")

        payload = ChoiceMadePayload(
            entity_id=player_id,
            event_id=event_id,
            choice_id=choice_id,
            choice_index=choice_index
        )

        return create_event(
            EventType.CHOICE_MADE,
            payload,
            turn=turn,
            timestamp=timestamp
        )

    def get_event_by_id(self, event_id: str) -> Optional[ChoiceEvent]:
        """Get choice event by ID"""
        return next((e for e in self.events if e.id == event_id), None)

    def get_choice_outcomes(
        self,
        event_id: str,
        choice_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get outcomes for a specific choice

        Args:
            event_id: The choice event ID
            choice_id: The selected choice ID

        Returns:
            List of outcome dictionaries
        """
        event = self.get_event_by_id(event_id)
        if not event:
            raise ValueError(f"Event not found: {event_id}")

        choice = next((c for c in event.choices if c.id == choice_id), None)
        if not choice:
            raise ValueError(f"Choice not found: {choice_id}")

        return choice.outcomes

    def reset_triggered_events(self) -> None:
        """Clear triggered events log (for testing/replay)"""
        self._triggered_events.clear()

    @property
    def triggered_events(self) -> set[str]:
        """Get set of triggered event IDs"""
        return self._triggered_events.copy()
