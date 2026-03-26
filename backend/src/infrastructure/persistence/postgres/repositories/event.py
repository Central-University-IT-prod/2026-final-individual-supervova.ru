from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.domain.event.value_objects.event_type_check_result import EventTypeCheckResult
from src.infrastructure.persistence.postgres.mappers.event import (
    event_entity_to_model,
    event_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.event import EventModel

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.event.entities import Event
    from src.domain.event.value_objects.event_type_id import EventTypeId


class SqlAlchemyEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, event: Event) -> Event:
        model = event_entity_to_model(event)
        merged = await self._session.merge(model)
        return event_model_to_entity(merged)

    async def get_by_id(self, event_id: EventTypeId) -> Event | None:
        result = await self._session.scalar(
            select(EventModel).where(EventModel.id == event_id.value),
        )
        return event_model_to_entity(result) if result else None

    async def get_by_key(self, key: str) -> Event | None:
        result = await self._session.scalar(
            select(EventModel).where(EventModel.key == key),
        )
        return event_model_to_entity(result) if result else None

    async def get_by_keys(self, keys: Sequence[str]) -> list[Event]:
        if not keys:
            return []
        result = await self._session.scalars(
            select(EventModel).where(EventModel.key.in_(keys)),
        )
        return [event_model_to_entity(m) for m in result.all()]

    async def validate(self, event_ids: Sequence[EventTypeId]) -> EventTypeCheckResult:
        if not event_ids:
            return EventTypeCheckResult(ok_ids=(), archived_ids=(), not_found_ids=())
        raw_ids = [eid.value for eid in event_ids]
        stmt = select(EventModel.id, EventModel.is_archived).where(EventModel.id.in_(raw_ids))
        result = await self._session.execute(stmt)
        rows = result.all()
        found_map = {row.id: row.is_archived for row in rows}
        ok: list[EventTypeId] = []
        archived: list[EventTypeId] = []
        not_found: list[EventTypeId] = []
        for eid in event_ids:
            if eid.value not in found_map:
                not_found.append(eid)
            elif found_map[eid.value]:
                archived.append(eid)
            else:
                ok.append(eid)
        return EventTypeCheckResult(
            ok_ids=tuple(ok),
            archived_ids=tuple(archived),
            not_found_ids=tuple(not_found),
        )
