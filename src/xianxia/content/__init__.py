"""Content Event System

Loads and manages game events from YAML content files.
Provides weighted sampling, deterministic event selection, and manifest locking.
"""

from .effects import (
    format_delta_karma_hint,
    format_delta_stat_hint,
    format_effect_hint,
    get_effect_hints,
    get_option_hints,
    ppm_to_percentage,
)
from .events import (
    ContentEvent,
    ContentEventPool,
    ContentEventLoader,
    ContentEventSelector,
    get_content_loader,
    select_content_event,
)
from .schema import (
    ContentPack,
    ContentPackMeta,
    ContentPackManifest,
    ContentEvent as SchemaContentEvent,
    Effect,
    EffectType,
    EnabledManifests,
    Option,
)
from .validator import (
    ContentValidationError,
    ContentPackValidator,
    validate_content_pack,
)

__all__ = [
    # Event system
    "ContentEvent",
    "ContentEventPool",
    "ContentEventLoader",
    "ContentEventSelector",
    "get_content_loader",
    "select_content_event",
    # Schema
    "ContentPack",
    "ContentPackMeta",
    "ContentPackManifest",
    "Effect",
    "EffectType",
    "EnabledManifests",
    "Option",
    "SchemaContentEvent",
    # Validation
    "ContentValidationError",
    "ContentPackValidator",
    "validate_content_pack",
    # Effect hints
    "format_delta_karma_hint",
    "format_delta_stat_hint",
    "format_effect_hint",
    "get_effect_hints",
    "get_option_hints",
    "ppm_to_percentage",
]
