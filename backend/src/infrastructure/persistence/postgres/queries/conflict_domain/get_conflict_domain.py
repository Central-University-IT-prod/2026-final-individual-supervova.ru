from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.application.queries.conflict_domain.get_conflict_domain.dto import (
    GetConflictDomainOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.conflict_domain import (
    ConflictDomainModel,
)

if TYPE_CHECKING:
    from uuid import UUID

    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetConflictDomainQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        conflict_domain_id: UUID,
    ) -> GetConflictDomainOutput | None:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EXPERIMENTS)

            stmt = select(ConflictDomainModel).where(ConflictDomainModel.id == conflict_domain_id)
            result = await uow.session.scalars(stmt)
            model = result.first()

        if model is None:
            return None

        return GetConflictDomainOutput(
            conflict_domain_id=model.id,
            name=model.name,
            policy=model.policy,
            description=model.description,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
