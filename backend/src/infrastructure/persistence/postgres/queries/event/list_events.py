from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.application.queries.event.list_events.dto import (
    ListEventsItem,
    ListEventsOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.event import EventModel

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresListEventsQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        *,
        include_archived: bool = False,
    ) -> ListEventsOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EVENT_TYPES)

            count_stmt = select(func.count()).select_from(EventModel)
            if not include_archived:
                count_stmt = count_stmt.where(EventModel.is_archived.is_(False))
            total = (await uow.session.scalar(count_stmt)) or 0

            stmt = select(EventModel).order_by(EventModel.created_at.desc()).limit(limit).offset(offset)
            if not include_archived:
                stmt = stmt.where(EventModel.is_archived.is_(False))

            result = await uow.session.scalars(stmt)
            models = result.all()

        items = [
            ListEventsItem(
                id=event_model.id,
                key=event_model.key,
                name=event_model.name,
                description=event_model.description,
                is_archived=event_model.is_archived,
                required_params=event_model.required_params or [],
                created_at=event_model.created_at,
                updated_at=event_model.updated_at,
            )
            for event_model in models
        ]

        return ListEventsOutput(
            items=items,
            limit=limit,
            offset=offset,
            total=total,
        )
