from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select

from src.application.queries.guardrail.list_guardrails.dto import (
    ListGuardrailsItem,
    ListGuardrailsOutput,
)
from src.domain.user.value_objects.permission import Permission
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel

if TYPE_CHECKING:
    from uuid import UUID

    from src.domain.user.value_objects.user_id import UserId
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresListGuardrailsQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        metric_id: UUID | None = None,
    ) -> ListGuardrailsOutput:
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.VIEW_METRICS)

            count_stmt = select(func.count()).select_from(GuardrailModel)
            if metric_id is not None:
                count_stmt = count_stmt.where(GuardrailModel.metric_id == metric_id)
            total = (await uow.session.scalar(count_stmt)) or 0

            stmt = select(GuardrailModel).order_by(GuardrailModel.created_at.desc()).limit(limit).offset(offset)
            if metric_id is not None:
                stmt = stmt.where(GuardrailModel.metric_id == metric_id)

            result = await uow.session.scalars(stmt)
            models = result.all()

        items = [
            ListGuardrailsItem(
                id=guardrail.id,
                metric_id=guardrail.metric_id,
                threshold=guardrail.threshold,
                observation_window_seconds=guardrail.observation_window_seconds,
                action=guardrail.action,
                scope=guardrail.scope,
                created_at=guardrail.created_at,
                updated_at=guardrail.updated_at,
            )
            for guardrail in models
        ]

        return ListGuardrailsOutput(
            items=items,
            limit=limit,
            offset=offset,
            total=total,
        )
