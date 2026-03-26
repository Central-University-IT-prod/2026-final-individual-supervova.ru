from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select

from src.application.queries.guardrail.get_guardrail.dto import GetGuardrailOutput
from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel

if TYPE_CHECKING:
    from uuid import UUID

    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetGuardrailQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        guardrail_id: UUID,
    ) -> GetGuardrailOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_METRICS)

            stmt = select(GuardrailModel).where(GuardrailModel.id == guardrail_id)
            result = await uow.session.scalars(stmt)
            model = result.first()

        if model is None:
            msg = f"Guardrail with id '{guardrail_id}' not found"
            raise GuardrailNotFoundError(msg)

        return GetGuardrailOutput(
            id=model.id,
            metric_id=model.metric_id,
            threshold=model.threshold,
            observation_window_seconds=model.observation_window_seconds,
            action=model.action,
            scope=model.scope,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
