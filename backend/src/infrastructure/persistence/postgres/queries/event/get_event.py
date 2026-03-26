from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.application.queries.event.get_event.dto import GetEventOutput
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.event import EventModel

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetEventQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        key: str,
    ) -> GetEventOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EVENT_TYPES)

            stmt = select(EventModel).where(EventModel.key == key)
            result = await uow.session.scalars(stmt)
            model = result.first()

        if model is None:
            msg = f"Event with key '{key}' not found"
            raise EventTypeNotFoundError(msg)

        return GetEventOutput(
            id=model.id,
            key=model.key,
            name=model.name,
            description=model.description,
            is_archived=model.is_archived,
            required_params=model.required_params or [],
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
