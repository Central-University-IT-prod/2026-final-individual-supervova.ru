from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class EventIncludedDto:
    id: UUID
    key: str
    name: str
    description: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class EventComputationSettingsDto:
    event_id: UUID
    denominator_event_id: UUID | None = None
    require_events_ids: tuple[UUID, ...] = field(default_factory=tuple)
    percentile_value: float | None = None
    event_field_key: str | None = None
    denominator_event_field_key: str | None = None
