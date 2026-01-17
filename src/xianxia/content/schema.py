"""
Content Pack Schema and Validation

Defines Pydantic models for content pack YAML structure.
All content must conform to this schema to be loaded.
"""

from typing import Literal, Optional
from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator


class EffectType(str, Enum):
    """Types of effects that can be applied."""
    DELTA_STAT = "DELTA_STAT"
    DELTA_KARMA = "DELTA_KARMA"
    ADD_TAG = "ADD_TAG"
    SET_FLAG = "SET_FLAG"
    TRIGGER_EVENT = "TRIGGER_EVENT"
    CHANGE_LOCATION = "CHANGE_LOCATION"
    ADD_ITEM = "ADD_ITEM"
    REMOVE_ITEM = "REMOVE_ITEM"


class Effect(BaseModel):
    """A single effect from choosing an option."""
    type: EffectType
    payload: dict[str, int | str] = Field(default_factory=dict)

    @field_validator("payload")
    def validate_payload_is_int(cls, v):
        """Ensure all numeric values in payload are integers (ppm)."""
        result = {}
        for key, value in v.items():
            if isinstance(value, float):
                # Convert to int (should already be ppm in YAML)
                result[key] = int(value)
            elif isinstance(value, int):
                result[key] = value
            else:
                result[key] = value
        return result

    @field_validator("type", mode="before")
    def validate_type(cls, v):
        """Accept both string and enum."""
        if isinstance(v, str):
            return EffectType(v)
        return v


class Option(BaseModel):
    """A player choice in an event."""
    id: str = Field(..., description="Unique option ID within event")
    text_zh: str = Field(..., description="Chinese text for player")
    text_en: Optional[str] = Field(None, description="English text (fallback to zh)")
    effects: list[Effect] = Field(
        default_factory=list,
        description="Effects of choosing this option"
    )

    @field_validator("effects")
    def validate_effects(cls, v):
        """Ensure 0-3 effects per option."""
        if len(v) > 3:
            raise ValueError("Option cannot have more than 3 effects")
        return v

    @model_validator(mode="after")
    def validate_has_effects_or_trigger(cls, self):
        """At least one option must trigger something or be meaningful."""
        # Options can have no effects (meaningful choice without stat change)
        return self


class ContentPackMeta(BaseModel):
    """Metadata for a content pack."""
    version: str = "1.0"
    name: str
    description: str = ""
    author: str = ""


class ContentEvent(BaseModel):
    """A single content event from YAML."""
    id: str = Field(..., description="Globally unique event ID")
    chapter: Literal["real", "xianxia"] = Field(
        ...,
        description="Which chapter this event belongs to"
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Tags for filtering (e.g., profession, city, wuxing)"
    )
    base_weight_ppm: int = Field(
        ...,
        gt=0,
        description="Base sampling weight in ppm (parts per million)"
    )
    text_zh: str = Field(..., description="Event text in Chinese")
    text_en: Optional[str] = Field(None, description="Event text in English")
    options: list[Option] = Field(
        ...,
        min_length=2,
        max_length=3,
        description="Player choices (2-3 options)"
    )

    @field_validator("id")
    def validate_id_format(cls, v):
        """Event ID must follow naming convention."""
        if not v or len(v) < 3:
            raise ValueError("Event ID must be at least 3 characters")
        if not v.replace("_", "").isalnum():
            raise ValueError("Event ID must be alphanumeric with underscores")
        return v

    @model_validator(mode="after")
    def validate_text_presence(cls, self):
        """At least one text must be present."""
        if not self.text_zh and not self.text_en:
            raise ValueError("Event must have at least text_zh or text_en")
        return self

    @model_validator(mode="after")
    def validate_options_have_text(cls, self):
        """Each option must have text_zh or text_en."""
        for opt in self.options:
            if not opt.text_zh and not opt.text_en:
                raise ValueError(f"Option {opt.id} must have text_zh or text_en")
        return self

    def get_display_text(self, lang: str = "zh") -> str:
        """Get display text for a language."""
        if lang == "en" and self.text_en:
            return self.text_en
        return self.text_zh or self.text_en or ""


class ContentPack(BaseModel):
    """A complete content pack (YAML file structure)."""
    meta: Optional[ContentPackMeta] = None
    events: list[ContentEvent]

    @model_validator(mode="after")
    def validate_unique_ids(cls, self):
        """All event IDs must be unique within pack."""
        ids = [e.id for e in self.events]
        if len(ids) != len(set(ids)):
            duplicates = [id for id in ids if ids.count(id) > 1]
            raise ValueError(f"Duplicate event IDs found: {set(duplicates)}")
        return self

    def get_event_by_id(self, event_id: str) -> Optional[ContentEvent]:
        """Get event by ID."""
        for event in self.events:
            if event.id == event_id:
                return event
        return None


class ContentPackManifest(BaseModel):
    """Manifest for a content pack (for replay consistency)."""
    pack_name: str
    version: str
    sha256: str
    event_count: int
    total_weight_ppm: int


class EnabledManifests(BaseModel):
    """Collection of enabled content pack manifests."""
    packs: list[ContentPackManifest] = Field(default_factory=list)
    combined_sha256: str = ""

    @model_validator(mode="after")
    def compute_combined_hash(cls, self):
        """Compute combined hash from all pack hashes."""
        import hashlib
        if not self.packs:
            self.combined_sha256 = ""
        else:
            # Sort by pack_name for determinism
            sorted_packs = sorted(self.packs, key=lambda p: p.pack_name)
            hash_input = "|".join([f"{p.pack_name}:{p.version}:{p.sha256}" for p in sorted_packs])
            self.combined_sha256 = hashlib.sha256(hash_input.encode()).hexdigest()
        return self
