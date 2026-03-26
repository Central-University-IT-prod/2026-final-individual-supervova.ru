from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class EventOccurrenceItemInput:
    decision_id: UUID
    event_type_key: str
    event_id: UUID
    event_time: datetime
    subject_id: UUID
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BatchAddEventOccurrencesInput:
    occurrences: list[EventOccurrenceItemInput]


class RejectionReason(StrEnum):
    UNKNOWN_DECISION_ID = "UNKNOWN_DECISION_ID"
    UNKNOWN_EVENT_TYPE = "UNKNOWN_EVENT_TYPE"
    VALIDATION_ERROR = "VALIDATION_ERROR"


@dataclass(frozen=True)
class RejectedOccurrenceError:
    index: int
    event_id: UUID
    reason: RejectionReason
    message: str | None = None


@dataclass(frozen=True)
class BatchAddEventOccurrencesOutput:
    accepted_count: int
    duplicated_count: int
    rejected_count: int
    errors: list[RejectedOccurrenceError] = field(default_factory=list)
