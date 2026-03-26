from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.domain.common.exceptions import IsArchivedError
from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.infrastructure.persistence.postgres.mappers.guardrail import (
    guardrail_entity_to_model,
    guardrail_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.guardrail.entities.guardrail import Guardrail
    from src.domain.guardrail.value_objects.guardrail_id import GuardrailId


class SqlAlchemyGuardrailRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, guardrail: Guardrail) -> Guardrail:
        model = guardrail_entity_to_model(guardrail)
        merged = await self._session.merge(model)
        return guardrail_model_to_entity(merged)

    async def get_by_id(self, guardrail_id: GuardrailId) -> Guardrail | None:
        result = await self._session.scalar(
            select(GuardrailModel).where(GuardrailModel.id == guardrail_id.value),
        )
        return guardrail_model_to_entity(result) if result else None

    async def ensure_active(self, ids: Sequence[GuardrailId]) -> None:
        if not ids:
            return
        raw_ids = [gid.value for gid in ids]
        stmt = select(GuardrailModel.id, GuardrailModel.is_archived).where(
            GuardrailModel.id.in_(raw_ids),
        )
        result = await self._session.execute(stmt)
        rows = {row.id: row.is_archived for row in result.all()}

        not_found = [gid for gid in ids if gid.value not in rows]
        if not_found:
            values = [gid.value for gid in not_found]
            msg = f"Guardrails not found: {values}"
            raise GuardrailNotFoundError(msg)

        archived = [gid for gid in ids if rows.get(gid.value)]
        if archived:
            values = [gid.value for gid in archived]
            msg = f"Guardrails are archived: {values}"
            raise IsArchivedError(msg, archived_values=values)
