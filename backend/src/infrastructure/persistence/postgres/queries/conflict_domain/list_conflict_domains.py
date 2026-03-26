from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.application.queries.conflict_domain.list_conflict_domains.dto import (
    ListConflictDomainsItem,
    ListConflictDomainsOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.conflict_domain import (
    ConflictDomainModel,
)

if TYPE_CHECKING:
    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresListConflictDomainsQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
    ) -> ListConflictDomainsOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_EXPERIMENTS)

            count_stmt = select(func.count()).select_from(ConflictDomainModel)
            total = (await uow.session.scalar(count_stmt)) or 0

            stmt = (
                select(ConflictDomainModel).order_by(ConflictDomainModel.created_at.desc()).limit(limit).offset(offset)
            )
            result = await uow.session.scalars(stmt)
            models = result.all()

        items = [
            ListConflictDomainsItem(
                conflict_domain_id=str(domain.id),
                name=domain.name,
                policy=domain.policy,
                description=domain.description,
            )
            for domain in models
        ]

        return ListConflictDomainsOutput(
            items=items,
            total=total,
        )
