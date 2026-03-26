from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain.event.entities import Event
    from src.domain.event.value_objects.event_type_check_result import EventTypeCheckResult
    from src.domain.event.value_objects.event_type_id import EventTypeId


class EventRepository(Protocol):
    async def save(self, event: Event) -> Event: ...

    async def get_by_id(self, event_id: EventTypeId) -> Event | None: ...

    async def get_by_key(self, key: str) -> Event | None: ...

    async def get_by_keys(self, keys: Sequence[str]) -> list[Event]: ...

    async def validate(self, event_ids: Sequence[EventTypeId]) -> EventTypeCheckResult: ...
