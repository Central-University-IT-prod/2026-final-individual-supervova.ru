from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime

    from src.domain.decision.value_objects.decision_id import DecisionId
    from src.domain.event.value_objects.event_type_id import EventTypeId
    from src.domain.event.value_objects.occurrence_id import OccurrenceId
    from src.domain.event.value_objects.subject_id import SubjectId


@dataclass(frozen=True)
class EventOccurrence:
    occurrence_id: OccurrenceId
    decision_id: DecisionId
    event_type_id: EventTypeId
    event_time: datetime
    subject_id: SubjectId
    payload: dict[str, Any] = field(default_factory=dict)
