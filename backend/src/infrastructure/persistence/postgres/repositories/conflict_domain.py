from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.domain.conflict_domain.exceptions import ConflictDomainNotFoundError
from src.infrastructure.persistence.postgres.mappers.conflict_domain import (
    conflict_domain_entity_to_model,
)
from src.infrastructure.persistence.postgres.models.conflict_domain import ConflictDomainModel

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.conflict_domain.entities import ConflictDomain
    from src.domain.conflict_domain.value_objects.conflict_domain_id import ConflictDomainId


class SqlAlchemyConflictDomainRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, domain: ConflictDomain) -> None:
        model = conflict_domain_entity_to_model(domain)
        await self._session.merge(model)

    async def ensure_exists(self, ids: Sequence[ConflictDomainId]) -> None:
        if not ids:
            return
        raw_ids = [cid.value for cid in ids]
        stmt = select(ConflictDomainModel.id).where(ConflictDomainModel.id.in_(raw_ids))
        result = await self._session.scalars(stmt)
        found_ids = set(result.all())
        for cid in ids:
            if cid.value not in found_ids:
                msg = f"Conflict domain with id {cid.value} not found"
                raise ConflictDomainNotFoundError(msg)
