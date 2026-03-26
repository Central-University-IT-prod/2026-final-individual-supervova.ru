from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.event.value_objects.event_type_id import EventTypeId


@dataclass(frozen=True)
class EventComputationSettings:
    event_id: EventTypeId
    denominator_event_id: EventTypeId | None = None
    require_events_ids: set[EventTypeId] = field(default_factory=set)
    percentile_value: float | None = None
    event_field_key: str | None = None
    denominator_event_field_key: str | None = None
