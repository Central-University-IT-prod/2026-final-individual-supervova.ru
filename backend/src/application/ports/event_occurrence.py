from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID

    from src.domain.event.value_objects.event_occurrence import EventOccurrence


@dataclass(frozen=True)
class WriteResult:
    accepted_count: int
    duplicated_count: int


class EventOccurrenceWriter(Protocol):
    async def filter_new(self, occurrence_ids: Sequence[UUID]) -> set[UUID]: ...

    async def add_batch(self, occurrences: Sequence[EventOccurrence]) -> WriteResult: ...
