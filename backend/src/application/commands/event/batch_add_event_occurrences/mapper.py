from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.event.value_objects.event_occurrence import EventOccurrence

if TYPE_CHECKING:
    from src.application.commands.event.batch_add_event_occurrences.dto import (
        EventOccurrenceItemInput,
    )
    from src.domain.decision.value_objects.decision_id import DecisionId
    from src.domain.event.value_objects.event_type_id import EventTypeId


from src.domain.event.value_objects.occurrence_id import OccurrenceId
from src.domain.event.value_objects.subject_id import SubjectId


def item_to_occurrence(
    item: EventOccurrenceItemInput,
    decision_id: DecisionId,
    event_type_id: EventTypeId,
) -> EventOccurrence:
    return EventOccurrence(
        occurrence_id=OccurrenceId(item.event_id),
        decision_id=decision_id,
        event_type_id=event_type_id,
        event_time=item.event_time,
        subject_id=SubjectId(item.subject_id),
        payload=item.payload,
    )
