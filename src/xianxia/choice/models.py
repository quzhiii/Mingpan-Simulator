"""Choice Models - Data structures for choice events

Phase B - Choice System
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class ChoiceTrigger:
    """Trigger conditions for a choice event"""
    turn_min: int = 1
    turn_max: int = 999
    required_realms: List[str] = field(default_factory=list)
    required_locations: List[str] = field(default_factory=list)
    one_time: bool = True

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChoiceTrigger":
        trigger_data = data.get("trigger", {})
        return cls(
            turn_min=trigger_data.get("turn_min", 1),
            turn_max=trigger_data.get("turn_max", 999),
            required_realms=trigger_data.get("required_realms", []),
            required_locations=trigger_data.get("required_locations", []),
            one_time=trigger_data.get("one_time", True),
        )


@dataclass
class ChoiceOption:
    """A single choice option"""
    id: str
    text: str
    requirements: Optional[Dict[str, Any]] = None
    outcomes: List[Dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChoiceOption":
        return cls(
            id=data["id"],
            text=data["text"],
            requirements=data.get("requirements"),
            outcomes=data.get("outcomes", []),
        )


@dataclass
class ChoiceEvent:
    """A choice event that can be triggered"""
    id: str
    name: str
    description: str
    trigger: ChoiceTrigger
    choices: List[ChoiceOption]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChoiceEvent":
        trigger = ChoiceTrigger.from_dict(data)
        choices = [ChoiceOption.from_dict(c) for c in data.get("choices", [])]
        return cls(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            trigger=trigger,
            choices=choices,
        )
