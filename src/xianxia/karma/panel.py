"""Karma Panel - Display and analyze karma state

Phase B - Karma System
"""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

from .config import (
    SIX_KARMAS,
    KARMA_NAMES,
    KARMA_TO_REALM,
    REALM_NAMES,
    KarmaWeights,
    DEFAULT_WEIGHTS,
    get_karma_display_name,
    get_realm_from_karma,
    get_realm_name,
)


@dataclass
class KarmaEntry:
    """Single karma entry with analysis"""
    karma_type: str
    value: int
    display_name: str
    associated_realm: str
    percentile: float  # Relative to max (0.0 - 1.0)
    is_dominant: bool


@dataclass
class KarmaAnalysis:
    """Complete karma analysis"""
    entries: List[KarmaEntry]
    dominant_karma: str  # Highest karma type
    dominant_realm: str  # Associated realm
    total_karma: int  # Sum of all karma
    average_karma: float  # Average karma
    balance_score: float  # How balanced (0.0 = very skewed, 1.0 = balanced)
    recommended_path: str  # Based on karma state


class KarmaPanel:
    """
    Karma Panel - Display and analyze karma state

    Features:
    - Display karma levels with visual indicators
    - Calculate dominant karma and recommended realm
    - Provide karma balance analysis
    - Show karma synergies and conflicts
    """

    def __init__(self, weights: Optional[KarmaWeights] = None):
        """
        Initialize Karma Panel

        Args:
            weights: Karma weight configuration
        """
        self.weights = weights or DEFAULT_WEIGHTS

    def analyze_karma(self, karma_vector: Dict[str, int]) -> KarmaAnalysis:
        """
        Analyze karma state

        Args:
            karma_vector: Current karma values

        Returns:
            KarmaAnalysis with complete analysis
        """
        entries = []
        max_value = max((karma_vector.get(k, 0) for k in SIX_KARMAS), default=1)
        if max_value == 0:
            max_value = 1

        for karma_type in SIX_KARMAS:
            value = karma_vector.get(karma_type, 0)
            display_name = get_karma_display_name(karma_type)
            realm = get_realm_from_karma(karma_type) or "unknown"
            percentile = value / max_value if max_value > 0 else 0.0

            entries.append(KarmaEntry(
                karma_type=karma_type,
                value=value,
                display_name=display_name,
                associated_realm=realm,
                percentile=percentile,
                is_dominant=False,  # Will be set later
            ))

        # Find dominant karma
        max_value = max((e.value for e in entries), default=0)
        if max_value == 0:
            # All karma is zero, no dominant
            dominant_entry = None
        else:
            dominant_entry = max(entries, key=lambda e: e.value, default=None)

        if dominant_entry:
            dominant_entry.is_dominant = True

        # Calculate statistics
        total_karma = sum(e.value for e in entries)
        average_karma = total_karma / len(entries) if entries else 0.0

        # Calculate balance score (0-1, higher = more balanced)
        if max_value > 0:
            variance = sum((e.value - average_karma) ** 2 for e in entries) / len(entries)
            std_dev = variance ** 0.5
            balance_score = max(0.0, 1.0 - (std_dev / max_value))
        else:
            balance_score = 1.0

        # Determine recommended path
        recommended_path = self._get_recommended_path(entries, dominant_entry)

        return KarmaAnalysis(
            entries=entries,
            dominant_karma=dominant_entry.karma_type if dominant_entry else "none",
            dominant_realm=dominant_entry.associated_realm if dominant_entry else "none",
            total_karma=total_karma,
            average_karma=average_karma,
            balance_score=balance_score,
            recommended_path=recommended_path,
        )

    def _get_recommended_path(self, entries: List[KarmaEntry], dominant: Optional[KarmaEntry]) -> str:
        """Get recommended cultivation path based on karma"""
        if not dominant or dominant.value < self.weights.significant_threshold_ppm:
            return "human"  # Default to human realm if no strong karma

        # Map dominant karma to realm
        realm = KARMA_TO_REALM.get(dominant.karma_type, "human")

        # Special recommendations based on karma combinations
        if dominant.karma_type == "virtue":
            return "human_cultivation"  # Human realm - best for cultivation
        elif dominant.karma_type == "pride":
            return "heavenly_path"  # Heaven realm - fast but risky
        elif dominant.karma_type == "anger":
            return "hell_tribulation"  # Hell realm - need redemption
        elif dominant.karma_type == "greed":
            return "ghost_purification"  # Hungry ghost - need detachment
        elif dominant.karma_type == "ignorance":
            return "animal_awakening"  # Animal realm - need wisdom
        elif dominant.karma_type == "jealousy":
            return "asura_conflict"  # Asura realm - need harmony

        return realm

    def format_karma_display(self, analysis: KarmaAnalysis, verbose: bool = False) -> str:
        """
        Format karma analysis for display

        Args:
            analysis: Karma analysis result
            verbose: Show detailed information

        Returns:
            Formatted string for display
        """
        lines = []
        lines.append("=" * 50)
        lines.append("KARMA PANEL (业力面板)")
        lines.append("=" * 50)

        # Display karma entries
        lines.append("\nKarma Levels:")
        for entry in analysis.entries:
            dominant_mark = " [DOMINANT]" if entry.is_dominant else ""
            value_str = f"{entry.value / 10000:.1f}%"
            bar = self._create_karma_bar(entry.percentile)

            lines.append(f"  {entry.display_name}: {value_str} {bar}{dominant_mark}")

        # Statistics
        lines.append(f"\nTotal Karma: {analysis.total_karma / 10000:.1f}%")
        lines.append(f"Average Karma: {analysis.average_karma / 10000:.1f}%")
        lines.append(f"Balance Score: {analysis.balance_score * 100:.1f}%")

        # Dominant and recommendation
        lines.append(f"\nDominant Karma: {get_karma_display_name(analysis.dominant_karma)}")
        lines.append(f"Dominant Realm: {get_realm_name(analysis.dominant_realm)}")
        lines.append(f"Recommended Path: {analysis.recommended_path}")

        if verbose:
            lines.append("\n" + "-" * 50)
            lines.append("Detailed Analysis:")
            for entry in analysis.entries:
                if entry.value >= self.weights.significant_threshold_ppm:
                    lines.append(f"  - High {entry.display_name}: May influence events")

        lines.append("=" * 50)
        return "\n".join(lines)

    def _create_karma_bar(self, percentile: float, width: int = 20) -> str:
        """Create visual karma bar"""
        filled = int(percentile * width)
        empty = width - filled
        return "[" + "=" * filled + " " * empty + "]"

    def get_karma_modifier(
        self,
        karma_vector: Dict[str, int],
        event_type: str,
        base_weight: int = 1000000
    ) -> int:
        """
        Calculate karma modifier for event triggering or choice availability

        Args:
            karma_vector: Current karma values
            event_type: Type of event/choice
            base_weight: Base weight in ppm

        Returns:
            Modified weight in ppm
        """
        analysis = self.analyze_karma(karma_vector)
        modifier = base_weight

        # Apply karma influence based on dominant karma
        dominant = analysis.dominant_karma
        dominant_value = analysis.entries[next(
            i for i, e in enumerate(analysis.entries) if e.karma_type == dominant
        )].value if dominant in SIX_KARMAS else 0

        # Karma influences event triggering
        if dominant_value >= self.weights.significant_threshold_ppm:
            karma_influence = int(base_weight * self.weights.event_trigger_weight_ppm / 1000000)
            modifier += karma_influence

        return max(0, min(2000000, modifier))  # Clamp between 0% and 200%

    def check_karma_requirement(
        self,
        karma_vector: Dict[str, int],
        required_karma: Dict[str, int]
    ) -> Tuple[bool, str]:
        """
        Check if karma meets requirements

        Args:
            karma_vector: Current karma values
            required_karma: Required minimum karma values

        Returns:
            (meets_requirement, error_message)
        """
        for karma_type, min_value in required_karma.items():
            current = karma_vector.get(karma_type, 0)
            if current < min_value:
                display_name = get_karma_display_name(karma_type)
                return False, f"Requires {display_name} >= {min_value / 10000:.1f}%"

        return True, ""
