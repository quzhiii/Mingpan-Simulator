"""Realm Manager - Handle cultivation realm advancement

Phase B - Growth and Breakthrough
"""

import random
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

from .config import (
    REALM_LEVELS,
    REALM_NAMES,
    REALM_SUBLEVELS,
    RealmThresholds,
    DEFAULT_THRESHOLDS,
    get_realm_name,
    get_realm_level,
    get_next_realm,
    can_advance_to_realm,
    calculate_breakthrough_success_rate,
)


@dataclass
class CultivationProgress:
    """Cultivation progress tracker"""
    current_realm: str
    sublevel: str
    essence: int
    max_essence: int
    progress_to_next: int  # Progress toward next sublevel/breakthrough (ppm)
    required_for_next: int  # Required essence for next milestone


@dataclass
class BreakthroughResult:
    """Result of breakthrough attempt"""
    success: bool
    new_realm: Optional[str]
    new_sublevel: Optional[str]
    message: str
    essence_cost: int


class RealmManager:
    """
    Realm Manager - Handle cultivation and breakthrough

    Features:
    - Track cultivation progress
    - Handle breakthrough attempts
    - Manage realm advancement
    - Calculate cultivation bonuses
    """

    def __init__(self, thresholds: Optional[RealmThresholds] = None):
        """
        Initialize Realm Manager

        Args:
            thresholds: Realm advancement thresholds
        """
        self.thresholds = thresholds or DEFAULT_THRESHOLDS

    def get_progress(
        self,
        realm: str,
        sublevel: str,
        essence: int,
        max_essence: int
    ) -> CultivationProgress:
        """
        Get cultivation progress

        Args:
            realm: Current realm
            sublevel: Current sublevel
            essence: Current essence
            max_essence: Maximum essence

        Returns:
            CultivationProgress with current state
        """
        sublevels = REALM_SUBLEVELS.get(realm, ["none"])
        current_index = sublevels.index(sublevel) if sublevel in sublevels else 0

        # Calculate required essence for next milestone
        if realm == "mortal":
            # Need to reach qi_condensation
            required = 100000  # 10% essence to start cultivation
        else:
            # Essence needed for next sublevel or breakthrough
            required = max_essence * 8 // 10  # 80% of max

        # Progress is current essence vs required
        progress = min(essence, required)

        return CultivationProgress(
            current_realm=realm,
            sublevel=sublevel,
            essence=essence,
            max_essence=max_essence,
            progress_to_next=progress,
            required_for_next=required,
        )

    def attempt_breakthrough(
        self,
        realm: str,
        sublevel: str,
        innate_stats: Dict[str, int],
        essence: int,
        rng: random.Random,
        force: bool = False
    ) -> BreakthroughResult:
        """
        Attempt realm breakthrough

        Args:
            realm: Current realm
            sublevel: Current sublevel
            innate_stats: Player's innate stats
            essence: Current essence
            rng: Random number generator (seeded)
            force: Force breakthrough (ignore success rate)

        Returns:
            BreakthroughResult with outcome
        """
        next_realm = get_next_realm(realm)

        if not next_realm:
            return BreakthroughResult(
                success=False,
                new_realm=None,
                new_sublevel=None,
                message="Already at highest realm",
                essence_cost=0,
            )

        # Check requirements
        can_advance, error_msg = can_advance_to_realm(
            realm, next_realm, innate_stats, essence, self.thresholds
        )

        if not can_advance:
            return BreakthroughResult(
                success=False,
                new_realm=None,
                new_sublevel=None,
                message=error_msg,
                essence_cost=0,
            )

        # Calculate success rate
        success_rate = calculate_breakthrough_success_rate(
            realm, sublevel, essence, self.thresholds
        )

        # Determine success
        success = force or (rng.random() * 1000000 < success_rate)

        if success:
            # Calculate essence cost
            if next_realm == "qi_condensation":
                cost = 50000
            elif next_realm == "foundation_establishment":
                cost = self.thresholds.qi_to_foundation_essence_ppm
            elif next_realm == "core_formation":
                cost = self.thresholds.foundation_to_core_essence_ppm
            else:
                cost = self.thresholds.core_to_nascent_essence_ppm

            return BreakthroughResult(
                success=True,
                new_realm=next_realm,
                new_sublevel="early",  # Start at early sublevel
                message=f"Successfully broke through to {get_realm_name(next_realm)}!",
                essence_cost=cost,
            )
        else:
            return BreakthroughResult(
                success=False,
                new_realm=None,
                new_sublevel=None,
                message=f"Breakthrough failed (success rate: {success_rate / 10000:.0f}%)",
                essence_cost=essence // 10,  # Lose 10% essence on failure
            )

    def advance_sublevel(
        self,
        realm: str,
        current_sublevel: str,
        essence: int
    ) -> Tuple[bool, str, int]:
        """
        Advance to next sublevel

        Args:
            realm: Current realm
            current_sublevel: Current sublevel
            essence: Current essence

        Returns:
            (success, new_sublevel, essence_cost)
        """
        sublevels = REALM_SUBLEVELS.get(realm, ["none"])
        current_index = sublevels.index(current_sublevel) if current_sublevel in sublevels else 0

        if current_index >= len(sublevels) - 1:
            return False, current_sublevel, 0

        # Essence cost for sublevel advancement
        cost = 20000  # 2% essence

        if essence < cost:
            return False, current_sublevel, 0

        new_sublevel = sublevels[current_index + 1]
        return True, new_sublevel, cost

    def calculate_realm_bonuses(self, realm: str, sublevel: str) -> Dict[str, int]:
        """
        Calculate stat bonuses from realm

        Args:
            realm: Current realm
            sublevel: Current sublevel

        Returns:
            Dictionary of stat bonuses (in ppm)
        """
        bonuses = {}

        if realm == "mortal":
            return bonuses

        # Base realm bonus
        level = get_realm_level(realm)
        base_bonus = level * 100000  # +10% per realm level

        # Sublevel bonus
        sublevel_bonus = 0
        if sublevel == "middle":
            sublevel_bonus = 20000  # +2%
        elif sublevel == "late":
            sublevel_bonus = 40000  # +4%
        elif sublevel == "peak":
            sublevel_bonus = 60000  # +6%

        # Apply to all stats
        for stat in ["constitution", "spirit", "strength", "agility", "perception"]:
            bonuses[stat] = base_bonus + sublevel_bonus

        # Realm-specific bonuses
        if realm == "qi_condensation":
            bonuses["essence"] = 50000  # +5% max essence
        elif realm == "foundation_establishment":
            bonuses["essence"] = 100000  # +10% max essence
        elif realm == "core_formation":
            bonuses["essence"] = 200000  # +20% max essence
        elif realm == "nascent_soul":
            bonuses["essence"] = 400000  # +40% max essence

        return bonuses

    def format_realm_display(
        self,
        realm: str,
        sublevel: str,
        progress: Optional[CultivationProgress] = None
    ) -> str:
        """
        Format realm information for display

        Args:
            realm: Current realm
            sublevel: Current sublevel
            progress: Optional cultivation progress

        Returns:
            Formatted string for display
        """
        lines = []
        lines.append("=" * 50)
        lines.append("REALM STATUS (境界状态)")
        lines.append("=" * 50)

        lines.append(f"\nRealm: {get_realm_name(realm)}")
        lines.append(f"Sublevel: {sublevel.capitalize()}")

        if progress:
            lines.append(f"\nEssence: {progress.essence / 1000:.0f} / {progress.max_essence / 1000:.0f}")
            progress_pct = (progress.progress_to_next / progress.required_for_next * 100) if progress.required_for_next > 0 else 0
            lines.append(f"Progress to next: {progress_pct:.1f}%")

        # Show bonuses
        bonuses = self.calculate_realm_bonuses(realm, sublevel)
        if bonuses:
            lines.append("\nRealm Bonuses:")
            for stat, bonus in bonuses.items():
                if stat == "essence":
                    lines.append(f"  Max Essence: +{bonus / 10000:.1f}%")
                else:
                    lines.append(f"  {stat.capitalize()}: +{bonus / 10000:.1f}%")

        # Next breakthrough info
        next_realm = get_next_realm(realm)
        if next_realm:
            success_rate = calculate_breakthrough_success_rate(realm, sublevel, progress.essence if progress else 0, self.thresholds)
            lines.append(f"\nNext Realm: {get_realm_name(next_realm)}")
            lines.append(f"Breakthrough Success Rate: {success_rate / 10000:.0f}%")

        lines.append("=" * 50)
        return "\n".join(lines)
