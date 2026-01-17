"""
Content Pack Validator

Validates YAML content packs against schema requirements.
Provides clear error messages for debugging.
"""

import hashlib
from pathlib import Path
from typing import Optional

from .schema import ContentPack, ContentPackManifest, ContentPackMeta, EffectType


class ContentValidationError(Exception):
    """Validation error with location info."""

    def __init__(self, message: str, file: Optional[str] = None, line: Optional[int] = None):
        self.message = message
        self.file = file
        self.line = line
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        if self.file:
            loc = f"{self.file}"
            if self.line:
                loc += f":{self.line}"
            return f"[{loc}] {self.message}"
        return self.message


class ContentPackValidator:
    """Validates content pack YAML files."""

    def __init__(self):
        self.errors: list[ContentValidationError] = []
        self.warnings: list[str] = []

    def validate_file(self, yaml_path: Path) -> bool:
        """Validate a YAML content pack file.

        Args:
            yaml_path: Path to YAML file

        Returns:
            True if validation passes
        """
        self.errors.clear()
        self.warnings.clear()

        try:
            import yaml
            with open(yaml_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data:
                self.errors.append(ContentValidationError(
                    f"Empty or invalid YAML file",
                    file=str(yaml_path)
                ))
                return False

            # Validate against schema
            try:
                pack = ContentPack(**data)
            except Exception as e:
                self.errors.append(ContentValidationError(
                    f"Schema validation failed: {str(e)}",
                    file=str(yaml_path)
                ))
                return False

            # Additional validations
            self._validate_unique_ids(pack, yaml_path)
            self._validate_weights(pack, yaml_path)
            self._validate_effects(pack, yaml_path)
            self._validate_text_presence(pack, yaml_path)

            return len(self.errors) == 0

        except FileNotFoundError:
            self.errors.append(ContentValidationError(
                f"File not found: {yaml_path}",
                file=str(yaml_path)
            ))
            return False
        except Exception as e:
            self.errors.append(ContentValidationError(
                f"Failed to load YAML: {str(e)}",
                file=str(yaml_path)
            ))
            return False

    def _validate_unique_ids(self, pack: ContentPack, yaml_path: Path):
        """Check that all event IDs are unique."""
        ids = [e.id for e in pack.events]
        seen = set()
        duplicates = []

        for event_id in ids:
            if event_id in seen:
                duplicates.append(event_id)
            seen.add(event_id)

        if duplicates:
            self.errors.append(ContentValidationError(
                f"Duplicate event IDs: {', '.join(set(duplicates))}",
                file=str(yaml_path)
            ))

    def _validate_weights(self, pack: ContentPack, yaml_path: Path):
        """Validate event weights."""
        for event in pack.events:
            if event.base_weight_ppm <= 0:
                self.errors.append(ContentValidationError(
                    f"Event {event.id}: base_weight_ppm must be > 0, got {event.base_weight_ppm}",
                    file=str(yaml_path)
                ))
            if event.base_weight_ppm > 1000000:
                self.warnings.append(
                    f"{yaml_path}: Event {event.id}: base_weight_ppm > 1000000 (100%), "
                    f"this is unusual"
                )

    def _validate_effects(self, pack: ContentPack, yaml_path: Path):
        """Validate effect structure."""
        valid_types = {e.value for e in EffectType}

        for event in pack.events:
            for opt_idx, option in enumerate(event.options):
                for effect_idx, effect in enumerate(option.effects):
                    # Validate effect type
                    if effect.type not in valid_types:
                        self.errors.append(ContentValidationError(
                            f"Event {event.id}, Option {option.id}: "
                            f"Invalid effect type '{effect.type}', "
                            f"must be one of {valid_types}",
                            file=str(yaml_path)
                        ))

                    # Validate payload values are integers
                    for key, value in effect.payload.items():
                        if isinstance(value, float):
                            self.warnings.append(
                                f"{yaml_path}: Event {event.id}, Option {option.id}, "
                                f"Effect {effect_idx}: Payload value '{key}' is float, "
                                f"should be int (ppm)"
                            )

    def _validate_text_presence(self, pack: ContentPack, yaml_path: Path):
        """Ensure events have required text."""
        for event in pack.events:
            if not event.text_zh and not event.text_en:
                self.errors.append(ContentValidationError(
                    f"Event {event.id}: Must have text_zh or text_en",
                    file=str(yaml_path)
                ))

            for opt in event.options:
                if not opt.text_zh and not opt.text_en:
                    self.errors.append(ContentValidationError(
                        f"Event {event.id}, Option {option.id}: "
                        f"Must have text_zh or text_en",
                        file=str(yaml_path)
                    ))

    def compute_manifest(self, yaml_path: Path) -> ContentPackManifest:
        """Compute manifest for a content pack file.

        Args:
            yaml_path: Path to YAML file

        Returns:
            ContentPackManifest with sha256
        """
        # Read file bytes
        with open(yaml_path, 'rb') as f:
            content_bytes = f.read()

        # Compute sha256
        sha256_hash = hashlib.sha256(content_bytes).hexdigest()

        # Load to get event count and total weight
        import yaml
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # Extract events data (handle both legacy and new formats)
        events = data.get("events", [])

        # Count events and sum weights
        event_count = len(events)
        total_weight = 0

        for event in events:
            # Handle both formats: base_weight_ppm or weight
            weight = event.get("base_weight_ppm") or event.get("weight", 100000)
            total_weight += int(weight)

        # Get metadata
        meta = data.get("meta", {})
        pack_name = meta.get("name", yaml_path.stem)
        version = meta.get("version", "1.0")

        return ContentPackManifest(
            pack_name=pack_name,
            version=version,
            sha256=sha256_hash,
            event_count=event_count,
            total_weight_ppm=total_weight
        )


def validate_content_pack(yaml_path: Path) -> tuple[bool, list[str], list[str]]:
    """
    Validate a content pack file.

    Args:
        yaml_path: Path to YAML file

    Returns:
        (is_valid, errors, warnings)
    """
    validator = ContentPackValidator()
    is_valid = validator.validate_file(yaml_path)

    errors = [str(e) for e in validator.errors]
    warnings = [str(w) for w in validator.warnings]

    return is_valid, errors, warnings
