from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from src.domain.common.base import BaseEntity
from src.domain.common.value_objects.value_type import ValueType
from src.domain.event.exceptions import InvalidEventTypeDataError

if TYPE_CHECKING:
    from src.domain.event.value_objects.event_type_id import EventTypeId

EVENT_TYPE_KEY_REGEX = re.compile(r"^[a-z][a-z0-9_]{3,128}$")

_TYPE_CHECK_MAP: dict[ValueType, type | tuple[type, ...]] = {
    ValueType.STRING: str,
    ValueType.INTEGER: int,
    ValueType.DECIMAL: (Decimal, int, float),
    ValueType.BOOLEAN: bool,
}


@dataclass(frozen=True)
class EventParamSpec:
    name: str
    value_type: ValueType


@dataclass
class Event(BaseEntity):
    id: EventTypeId | None
    key: str
    name: str
    description: str | None = None
    is_archived: bool = False
    required_params: list[EventParamSpec] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._validate_key()
        self._validate_name(self.name)

    def _validate_key(self) -> None:
        if not re.fullmatch(EVENT_TYPE_KEY_REGEX, self.key):
            msg = (
                "Event type key must start with a lowercase letter, "
                "contain only lowercase letters, digits and underscores, "
                "and be between 3 and 128 characters long (inclusive)"
            )
            raise InvalidEventTypeDataError(msg)

    def _validate_name(self, name: str) -> None:
        if not name or not name.strip():
            msg = "Event type name must not be empty"
            raise InvalidEventTypeDataError(msg)

    def validate_payload(self, payload: dict[str, Any]) -> list[str]:
        errors: list[str] = []
        for param in self.required_params:
            if param.name not in payload:
                errors.append(f"Missing required param: '{param.name}'")
                continue
            value = payload[param.name]
            expected = _TYPE_CHECK_MAP.get(param.value_type)
            if expected is None:
                continue
            if param.value_type == ValueType.BOOLEAN:
                if not isinstance(value, bool):
                    errors.append(
                        f"Param '{param.name}': expected {param.value_type.value}, got {type(value).__name__}"
                    )
            elif not isinstance(value, expected):
                errors.append(f"Param '{param.name}': expected {param.value_type.value}, got {type(value).__name__}")
        return errors

    def set_name(self, name: str) -> None:
        self._validate_name(name)
        self.name = name.strip()
        self._touch()

    def set_description(self, description: str | None) -> None:
        self.description = description
        self._touch()

    def set_is_archived(self, is_archived: bool) -> None:
        self.is_archived = is_archived
        self._touch()

    def set_required_params(self, params: list[EventParamSpec]) -> None:
        self.required_params = params
        self._touch()

    def archive(self) -> None:
        self.set_is_archived(True)
