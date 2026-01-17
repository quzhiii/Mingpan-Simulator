"""Tribulation Manager - Phase C

Manages tribulation events for mortals, including triggering,
outcome processing, recovery, and milestone tracking.
"""

import random
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

from .models import (
    TribulationEvent,
    TribulationResult,
    ActiveTribulation,
    TribulationHistory,
    TribulationOutcome,
    TribulationMilestone,
    RecoveryAction,
    ResolutionOption,
    OutcomeType,
    TribulationCategory,
)
from .config import (
    get_tribulation_events,
    get_categories,
    get_karma_modifiers,
    get_milestones,
    CategoryConfig,
    KarmaModifier,
)


class TribulationManager:
    """
    Manages tribulation events that mortals face.

    Tribulations are challenging events that test character,
    grant karma changes, and provide opportunities for growth.
    """

    def __init__(self, seed: Optional[int] = None):
        """
        Initialize tribulation manager.

        Args:
            seed: Random seed for deterministic behavior
        """
        self._rng = random.Random(seed)
        self._events = get_tribulation_events()
        self._categories = get_categories()
        self._karma_modifiers = get_karma_modifiers()
        self._milestones = get_milestones()

        # Track history
        self._triggered_events: set = set()  # Events that have been triggered (one_time)
        self._history = TribulationHistory()

    @property
    def history(self) -> TribulationHistory:
        """Get tribulation history"""
        return self._history

    def get_eligible_events(
        self,
        turn: int,
        realm: str,
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> List[TribulationEvent]:
        """
        Get all tribulation events eligible for triggering this turn.

        Args:
            turn: Current turn number
            realm: Current cultivation realm
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            List of eligible tribulation events
        """
        eligible = []

        for event in self._events.values():
            trigger = event.trigger

            # Check realm
            if realm not in trigger.required_realms:
                continue

            # Check turn range
            if not (trigger.turn_min <= turn <= trigger.turn_max):
                continue

            # Check one-time
            if trigger.one_time and event.id in self._triggered_events:
                continue

            # Check karma threshold (if specified)
            if trigger.karma_threshold:
                meets_threshold = True
                for karma_name, threshold_ppm in trigger.karma_threshold.items():
                    if karma_vector.get(karma_name, 0) >= threshold_ppm:
                        meets_threshold = False
                        break
                if not meets_threshold:
                    continue

            # Check stat requirements (if specified)
            if trigger.stat_requirements:
                meets_reqs = True
                for stat_name, min_ppm in trigger.stat_requirements.items():
                    if innate_stats.get(stat_name, 1000000) < min_ppm:
                        meets_reqs = False
                        break
                if not meets_reqs:
                    continue

            # Check random chance (if specified)
            if trigger.random_chance_ppm > 0:
                roll = self._rng.randint(0, 999999)
                if roll >= trigger.random_chance_ppm:
                    continue

            eligible.append(event)

        return eligible

    def get_category_weights(
        self,
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> Dict[str, int]:
        """
        Calculate category weights based on karma and stats.

        Args:
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            Dictionary mapping category IDs to weight in ppm
        """
        weights = {}

        for cat_id, config in self._categories.items():
            weight = config.base_weight_ppm

            # Apply karma modifiers
            if self._karma_modifiers.low_virtue:
                virtue = karma_vector.get("virtue", 500000)
                if virtue < 300000:  # Below 30%
                    multiplier = self._karma_modifiers.low_virtue.get(
                        "hardship_frequency_multiplier_ppm", 1000000
                    )
                    weight = (weight * multiplier) // 1000000

            # Reduce family crises if high family_love
            if self._karma_modifiers.high_family_love:
                family_love = karma_vector.get("family_love", 0)
                if family_love >= 600000:  # Above 60%
                    reduction = self._karma_modifiers.high_family_love.get(
                        "family_crisis_frequency_reduction_ppm", 0
                    )
                    if cat_id == "family_crisis":
                        weight = max(0, weight + reduction)

            weights[cat_id] = weight

        return weights

    def select_event(
        self,
        eligible_events: List[TribulationEvent],
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> Optional[TribulationEvent]:
        """
        Select an event from eligible events using weighted random selection.

        Args:
            eligible_events: List of eligible events
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            Selected event or None if no events eligible
        """
        if not eligible_events:
            return None

        # Group events by category
        events_by_category: Dict[str, List[TribulationEvent]] = {}
        for event in eligible_events:
            cat_id = event.category.value
            if cat_id not in events_by_category:
                events_by_category[cat_id] = []
            events_by_category[cat_id].append(event)

        # Get category weights
        category_weights = self.get_category_weights(karma_vector, innate_stats)

        # Calculate total weight
        total_weight = sum(category_weights.get(cat_id, 0) for cat_id in events_by_category.keys())

        if total_weight == 0:
            # Fallback to equal weighting
            return self._rng.choice(eligible_events)

        # Weighted selection of category
        roll = self._rng.randint(0, total_weight - 1)
        cumulative = 0
        selected_category = None

        for cat_id, events in events_by_category.items():
            weight = category_weights.get(cat_id, 0)
            if cumulative <= roll < cumulative + weight:
                selected_category = cat_id
                break
            cumulative += weight

        if selected_category is None:
            selected_category = self._rng.choice(list(events_by_category.keys()))

        # Random event from selected category
        category_events = events_by_category[selected_category]
        return self._rng.choice(category_events)

    def trigger_event(
        self,
        event: TribulationEvent,
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> TribulationResult:
        """
        Trigger a tribulation event and apply outcomes.

        Args:
            event: The tribulation event to trigger
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            TribulationResult with outcomes and options
        """
        # Mark as triggered if one-time
        if event.trigger.one_time:
            self._triggered_events.add(event.id)

        # Create active tribulation
        active = ActiveTribulation(
            event_id=event.id,
            turn_triggered=0,  # Will be set by caller
        )

        # Apply outcomes (with possible modifications based on karma)
        applied_outcomes = self._apply_outcomes(
            event.outcomes,
            karma_vector,
            innate_stats
        )
        active.outcomes_applied = applied_outcomes

        # Add to history
        self._history.total_tribulations += 1
        cat_id = event.category.value
        self._history.by_category[cat_id] = self._history.by_category.get(cat_id, 0) + 1
        self._history.active_tribulations.append(active)

        # Build result
        result = TribulationResult(
            event=event,
            triggered=True,
            outcomes=applied_outcomes,
        )

        # Check for recovery options
        if event.recovery and event.recovery.possible:
            result.recovery_options = event.recovery.recovery_actions
            result.requires_player_choice = True

        # Check for resolution options
        if event.resolution and event.resolution.options:
            result.resolution_options = event.resolution.options
            result.requires_player_choice = True

        return result

    def _apply_outcomes(
        self,
        outcomes: List[TribulationOutcome],
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> List[TribulationOutcome]:
        """
        Apply tribulation outcomes with karma-based modifications.

        Args:
            outcomes: List of outcomes to apply
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            List of applied outcomes (potentially modified)
        """
        applied = []

        for outcome in outcomes:
            # Create a copy that we can modify
            modified_outcome = outcome

            # Apply karma modifiers
            if outcome.type == OutcomeType.STAT_CHANGE and outcome.amount_ppm and outcome.amount_ppm < 0:
                # Reduce stat loss if high perseverance
                if self._karma_modifiers.high_perseverance:
                    perseverance = karma_vector.get("perseverance", 0)
                    if perseverance >= 700000:  # Above 70%
                        reduction = self._karma_modifiers.high_perseverance.get(
                            "stat_loss_reduction_ppm", 0
                        )
                        # Reduce the loss (make it less negative)
                        modified_amount = outcome.amount_ppm * (1000000 + reduction) // 1000000
                        # Create new outcome with modified amount
                        from dataclasses import replace
                        modified_outcome = replace(outcome, amount_ppm=modified_amount)

            applied.append(modified_outcome)

        return applied

    def choose_recovery_action(
        self,
        event_id: str,
        action_id: str,
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> Tuple[bool, List[TribulationOutcome]]:
        """
        Process a recovery action choice.

        Args:
            event_id: ID of the tribulation event
            action_id: ID of the chosen recovery action
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            Tuple of (success, additional_outcomes)
        """
        event = self._events.get(event_id)
        if not event or not event.recovery:
            return False, []

        # Find the recovery action
        action = None
        for a in event.recovery.recovery_actions:
            if a.id == action_id:
                action = a
                break

        if not action:
            return False, []

        # Calculate recovery chance
        base_chance = event.recovery.base_recovery_rate_ppm
        total_chance = base_chance + action.recovery_bonus_ppm

        # Apply high virtue bonus
        if self._karma_modifiers.high_virtue:
            virtue = karma_vector.get("virtue", 0)
            if virtue >= 700000:
                bonus = self._karma_modifiers.high_virtue.get("recovery_rate_bonus_ppm", 0)
                total_chance += bonus

        # Roll for recovery
        roll = self._rng.randint(0, 999999)
        success = roll < total_chance

        # Update active tribulation
        for active in self._history.active_tribulations:
            if active.event_id == event_id:
                active.recovery_attempted = True
                if success:
                    active.resolved = True
                    self._history.survived_count += 1
                break

        # Generate additional outcomes based on success/failure
        additional_outcomes = []
        if success:
            # Recovery successful - reverse some stat damage
            for outcome in event.outcomes:
                if outcome.type == OutcomeType.STAT_CHANGE and outcome.amount_ppm and outcome.amount_ppm < 0:
                    # Recover 50% of the loss
                    recovery_amount = -outcome.amount_ppm // 2
                    from dataclasses import replace
                    additional_outcomes.append(replace(outcome, amount_ppm=recovery_amount))

        return success, additional_outcomes

    def choose_resolution(
        self,
        event_id: str,
        resolution_id: str,
        karma_vector: Dict[str, int],
        innate_stats: Dict[str, int]
    ) -> List[TribulationOutcome]:
        """
        Process a resolution choice.

        Args:
            event_id: ID of the tribulation event
            resolution_id: ID of the chosen resolution
            karma_vector: Current karma values
            innate_stats: Current innate stats

        Returns:
            List of outcomes from the resolution
        """
        event = self._events.get(event_id)
        if not event or not event.resolution:
            return []

        # Find the resolution option
        option = None
        for opt in event.resolution.options:
            if opt.id == resolution_id:
                option = opt
                break

        if not option:
            return []

        # Update active tribulation
        for active in self._history.active_tribulations:
            if active.event_id == event_id:
                active.resolved = True
                active.resolution_choice = resolution_id
                self._history.resolved_count += 1
                self._history.survived_count += 1
                break

        return option.outcomes

    def check_milestones(self) -> List[TribulationMilestone]:
        """
        Check if any milestones have been achieved.

        Returns:
            List of newly achieved milestones
        """
        newly_achieved = []

        for milestone in self._milestones:
            if milestone.id in self._history.milestones_achieved:
                continue

            if self._history.total_tribulations >= milestone.required_count:
                self._history.milestones_achieved.append(milestone.id)
                newly_achieved.append(milestone)

        return newly_achieved

    def get_active_tribulations(self) -> List[ActiveTribulation]:
        """Get all currently active (unresolved) tribulations"""
        return [t for t in self._history.active_tribulations if not t.resolved]

    def resolve_all_for_reincarnation(self) -> TribulationHistory:
        """
        Resolve all active tribulations (for reincarnation).

        Returns:
            Final tribulation history
        """
        for active in self._history.active_tribulations:
            if not active.resolved:
                # Unresolved tribulations carry karmic weight
                active.resolved = True  # Mark resolved but not survived
                # Could add penalty here

        return self._history

    def reset(self) -> None:
        """Reset manager state (for new game)"""
        self._triggered_events.clear()
        self._history = TribulationHistory()

    def get_tribulation_summary(self) -> Dict[str, Any]:
        """
        Get a summary of tribulation history.

        Returns:
            Dictionary with tribulation statistics
        """
        return {
            "total_tribulations": self._history.total_tribulations,
            "survived": self._history.survived_count,
            "resolved": self._history.resolved_count,
            "by_category": self._history.by_category.copy(),
            "milestones": self._history.milestones_achieved.copy(),
            "active_count": len(self.get_active_tribulations()),
        }
