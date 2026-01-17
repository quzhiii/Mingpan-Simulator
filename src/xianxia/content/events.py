"""
Content Event System - YAML Event Loader and Weighted Sampler

Handles loading and sampling events from YAML content files.
Uses deterministic weighted sampling with ppm (parts per million) weights.

Manifest Locking System:
- Computes SHA256 hash of each content pack on load
- Stores manifests for replay verification
- Ensures content consistency across runs
"""

import random
from pathlib import Path
from typing import Any, Optional

import yaml

from ..rng import seeded_rng_from_state, normalize_ppm_vector
from .schema import ContentPackManifest, EnabledManifests
from .validator import ContentPackValidator


class ContentEvent:
    """A single content event loaded from YAML."""

    def __init__(self, data: dict[str, Any]):
        self.id = data["id"]
        self.tags = data.get("tags", [])
        self.base_weight_ppm = data.get("base_weight_ppm", 100000)  # Default 10%
        self.text = data["text"]
        self.options = data.get("options", [])
        self.data = data

    def __repr__(self) -> str:
        return f"ContentEvent(id={self.id}, tags={self.tags}, weight={self.base_weight_ppm})"


class ContentEventPool:
    """Pool of content events with deterministic weighted sampling."""

    # Multiplier constants (in ppm)
    TAG_MATCH_MULTIPLIER = 200000  # 2x weight for tag matches
    KARMA_RESONANCE_MULTIPLIER = 150000  # 1.5x for karma-aligned events
    BASE_MULTIPLIER = 100000  # 1.0x (base)

    def __init__(self, events: list[ContentEvent]):
        self.events = events
        self._events_by_tag: dict[str, list[ContentEvent]] = {}
        self._build_tag_index()

    def _build_tag_index(self) -> None:
        """Build index for quick tag-based filtering."""
        for event in self.events:
            for tag in event.tags:
                if tag not in self._events_by_tag:
                    self._events_by_tag[tag] = []
                self._events_by_tag[tag].append(event)

    def get_by_tag(self, tag: str) -> list[ContentEvent]:
        """Get all events with a specific tag."""
        return self._events_by_tag.get(tag, [])

    def get_by_tags(self, tags: list[str], require_all: bool = False) -> list[ContentEvent]:
        """Get events matching tags.

        Args:
            tags: List of tags to match
            require_all: If True, event must have ALL tags. If False, ANY tag matches.

        Returns:
            List of matching events
        """
        if not tags:
            return self.events[:]

        if require_all:
            # Must have all tags
            return [
                e for e in self.events
                if all(tag in e.tags for tag in tags)
            ]
        else:
            # Must have at least one tag
            result = set()
            for tag in tags:
                result.update(self._events_by_tag.get(tag, []))
            return list(result)

    def sample_weighted(
        self,
        rng: random.Random,
        filters: Optional[list[str]] = None,
        karma_dominant: Optional[str] = None,
        base_multiplier_ppm: int = 100000,
        imprint_weight_multipliers: Optional[dict[str, int]] = None
    ) -> Optional[ContentEvent]:
        """Sample an event using deterministic weighted random selection.

        Args:
            rng: Seeded random number generator for determinism
            filters: Optional tag filters (events with these tags get boosted)
            karma_dominant: Dominant karma type (e.g., "virtue", "anger")
            base_multiplier_ppm: Base multiplier in ppm (default 100000 = 1.0x)
            imprint_weight_multipliers: Imprint-based tag weight multipliers (M5-3)

        Returns:
            Selected event or None if no events match
        """
        # Get candidate events
        if filters:
            candidates = self.get_by_tags(filters, require_all=False)
        else:
            candidates = self.events[:]

        if not candidates:
            return None

        # Calculate final weights using ppm-based multipliers
        weights = []
        for event in candidates:
            weight_ppm = event.base_weight_ppm

            # Apply tag matching multiplier
            if filters:
                # Check if event has any of the filter tags
                matching_tags = set(event.tags) & set(filters)
                if matching_tags:
                    # Apply multiplier for each matching tag (additive)
                    for _ in matching_tags:
                        weight_ppm = (weight_ppm * self.TAG_MATCH_MULTIPLIER) // self.BASE_MULTIPLIER

            # Apply karma resonance multiplier
            if karma_dominant:
                # Check if event is aligned with dominant karma
                if karma_dominant in event.tags:
                    weight_ppm = (weight_ppm * self.KARMA_RESONANCE_MULTIPLIER) // self.BASE_MULTIPLIER

            # Apply imprint weight multipliers (M5-3)
            if imprint_weight_multipliers:
                for tag in event.tags:
                    if tag in imprint_weight_multipliers:
                        multiplier = imprint_weight_multipliers[tag]
                        weight_ppm = (weight_ppm * multiplier) // self.BASE_MULTIPLIER

            # Apply base multiplier
            weight_ppm = (weight_ppm * base_multiplier_ppm) // self.BASE_MULTIPLIER

            # Ensure minimum weight
            weight_ppm = max(1, weight_ppm)
            weights.append(weight_ppm)

        total_weight = sum(weights)

        if total_weight == 0:
            # Equal distribution if all weights are zero (fallback)
            return rng.choice(candidates)

        # Deterministic weighted selection using integer arithmetic
        roll = rng.randint(1, total_weight)
        cumulative = 0

        for event, weight in zip(candidates, weights):
            cumulative += weight
            if roll <= cumulative:
                return event

        # Fallback to last candidate (should not reach here if logic is correct)
        return candidates[-1]


class ContentEventLoader:
    """Loads content events from YAML files with manifest locking."""

    def __init__(self, content_dir: Optional[Path] = None):
        """Initialize the loader.

        Args:
            content_dir: Directory containing YAML content files.
                        If None, uses default data/content path.
        """
        if content_dir is None:
            # Use package data directory
            from ..cli.paths import get_data_dir
            content_dir = get_data_dir() / "content"

        self.content_dir = Path(content_dir)
        self._pools: dict[str, ContentEventPool] = {}
        self._manifests: dict[str, ContentPackManifest] = {}
        self._validator = ContentPackValidator()

    def load_file(self, filename: str, validate: bool = False) -> ContentEventPool:
        """Load events from a YAML file with manifest computation.

        Args:
            filename: Name of the YAML file (e.g., "real_world_events.yml")
            validate: Whether to validate the content pack against schema

        Returns:
            ContentEventPool containing loaded events
        """
        filepath = self.content_dir / filename

        if not filepath.exists():
            # Return empty pool if file doesn't exist
            return ContentEventPool([])

        # Validate content pack if requested
        if validate:
            is_valid = self._validator.validate_file(filepath)
            if not is_valid:
                # Log warnings but still load
                for warning in self._validator.warnings:
                    print(f"[WARNING] {warning}")

        # Compute and store manifest
        manifest = self._validator.compute_manifest(filepath)
        self._manifests[filename] = manifest

        # Load events
        with open(filepath, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        events = [
            ContentEvent(event_data)
            for event_data in data.get("events", [])
        ]

        pool = ContentEventPool(events)
        self._pools[filename] = pool

        return pool

    def load_all(self) -> dict[str, ContentEventPool]:
        """Load all YAML files from content directory.

        Returns:
            Dictionary mapping filename -> ContentEventPool
        """
        if not self.content_dir.exists():
            return {}

        self._pools.clear()

        for yml_file in self.content_dir.glob("*.yml"):
            pool = self.load_file(yml_file.name)
            self._pools[yml_file.name] = pool

        return self._pools

    def get_pool(self, filename: str) -> Optional[ContentEventPool]:
        """Get a previously loaded pool by filename.

        Args:
            filename: Name of the YAML file

        Returns:
            ContentEventPool or None if not loaded
        """
        return self._pools.get(filename)

    def get_real_world_pool(self) -> ContentEventPool:
        """Get or load the real world events pool."""
        pool = self.get_pool("real_world_events.yml")
        if pool is None:
            pool = self.load_file("real_world_events.yml")
        return pool

    def get_xianxia_pool(self) -> ContentEventPool:
        """Get or load the xianxia events pool."""
        pool = self.get_pool("xianxia_events.yml")
        if pool is None:
            pool = self.load_file("xianxia_events.yml")
        return pool

    def get_manifest(self, filename: str) -> Optional[ContentPackManifest]:
        """Get manifest for a specific content pack.

        Args:
            filename: Name of the YAML file

        Returns:
            ContentPackManifest or None if not loaded
        """
        return self._manifests.get(filename)

    def get_enabled_manifests(self) -> EnabledManifests:
        """Get all enabled content pack manifests.

        Returns:
            EnabledManifests with combined SHA256 for replay verification
        """
        manifests = list(self._manifests.values())
        return EnabledManifests(packs=manifests)

    def verify_manifests(self, expected: EnabledManifests) -> tuple[bool, list[str]]:
        """Verify current manifests match expected (for replay validation).

        Args:
            expected: Expected manifests from saved game

        Returns:
            (is_valid, error_messages) - True if all manifests match
        """
        current = self.get_enabled_manifests()

        if current.combined_sha256 != expected.combined_sha256:
            errors = []
            current_packs = {p.pack_name: p for p in current.packs}
            expected_packs = {p.pack_name: p for p in expected.packs}

            # Check for missing or different packs
            all_names = set(current_packs.keys()) | set(expected_packs.keys())

            for name in sorted(all_names):
                curr = current_packs.get(name)
                exp = expected_packs.get(name)

                if curr is None:
                    errors.append(f"Missing content pack: {name}")
                elif exp is None:
                    errors.append(f"Unexpected content pack: {name}")
                elif curr.sha256 != exp.sha256:
                    errors.append(
                        f"Content pack mismatch: {name} "
                        f"(current: {curr.sha256[:8]}..., expected: {exp.sha256[:8]}...)"
                    )

            return False, errors

        return True, []


class ContentEventSelector:
    """Selects events based on game state context."""

    def __init__(self, loader: ContentEventLoader):
        self.loader = loader
        # Don't call load_all() here - it modifies internal state
        # The loader should already be initialized with get_content_loader()

    def select_event(
        self,
        chapter: str,  # "real_world" or "xianxia"
        world_seed: int,
        turn: int,
        context: Optional[dict[str, Any]] = None,
        rng: Optional[random.Random] = None
    ) -> Optional[ContentEvent]:
        """Select an event based on game context.

        Args:
            chapter: Current chapter ("real_world" or "xianxia")
            world_seed: Game world seed
            turn: Current turn number
            context: Additional context (realm, health, karma_dominant, imprint_id, etc.)
            rng: Optional RNG (created from seed if None)

        Returns:
            Selected event or None
        """
        if rng is None:
            rng = seeded_rng_from_state(world_seed, turn, "content_selection")

        # Get the appropriate pool
        if chapter == "real_world":
            pool = self.loader.get_real_world_pool()
        elif chapter == "xianxia":
            pool = self.loader.get_xianxia_pool()
        else:
            return None

        ctx = context or {}

        # Build filter tags from context
        filters = self._build_filters(chapter, turn, ctx)

        # Get dominant karma (separate from filters for resonance multiplier)
        karma_dominant = ctx.get("karma_dominant")
        # Remove karma_dominant from filters since it's handled separately
        filters = [f for f in filters if f != karma_dominant]

        # Get imprint weight multipliers (M5-3)
        imprint_id = ctx.get("imprint_id")
        imprint_multipliers = None
        if imprint_id:
            from ..engine.imprints import get_imprint_weight_multipliers
            imprint_multipliers = get_imprint_weight_multipliers(imprint_id)

        # Sample from pool with deterministic ppm-based sampling
        return pool.sample_weighted(
            rng,
            filters=filters,
            karma_dominant=karma_dominant,
            imprint_weight_multipliers=imprint_multipliers
        )

    def _build_filters(
        self,
        chapter: str,
        turn: int,
        context: dict[str, Any]
    ) -> list[str]:
        """Build tag filters from context.

        NOTE: karma_dominant is handled separately in select_event for
        karma resonance multiplier, not included here.
        """
        filters = []

        # Age-based filters for real world
        if chapter == "real_world":
            if turn < 10:
                filters.append("teen")
            elif turn < 30:
                filters.append("young_adult")
            elif turn < 60:
                filters.append("adult")
            else:
                filters.append("elderly")

        # Realm-based filters for xianxia
        if chapter == "xianxia":
            realm = context.get("realm", "mortal")
            if realm == "mortal":
                filters.append("mortal")
            elif realm in ["outer_disciple", "inner_disciple"]:
                filters.append("disciple")
            elif realm in ["zhuji", "jindan"]:
                filters.append("early_realm")
            elif realm in ["yuanying", "huashen"]:
                filters.append("high_realm")

        return filters


# Singleton instance for easy access
_loader_instance: Optional[ContentEventLoader] = None


def get_content_loader() -> ContentEventLoader:
    """Get the global content event loader instance."""
    global _loader_instance
    if _loader_instance is None:
        _loader_instance = ContentEventLoader()
        _loader_instance.load_all()
    return _loader_instance


def select_content_event(
    chapter: str,
    world_seed: int,
    turn: int,
    context: Optional[dict[str, Any]] = None
) -> Optional[ContentEvent]:
    """Convenience function to select a content event.

    Args:
        chapter: "real_world" or "xianxia"
        world_seed: Game world seed
        turn: Current turn
        context: Optional game context

    Returns:
        Selected event or None
    """
    loader = get_content_loader()
    selector = ContentEventSelector(loader)
    return selector.select_event(chapter, world_seed, turn, context)
