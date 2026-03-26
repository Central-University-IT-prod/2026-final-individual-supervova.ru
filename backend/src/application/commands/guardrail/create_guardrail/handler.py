from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from src.application.commands.guardrail.create_guardrail.mapper import (
    entity_to_output,
    input_to_entity,
)
from src.domain.guardrail.value_objects.observation_window import ObservationWindow
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.guardrail.create_guardrail.dto import (
        CreateGuardrailInput,
        CreateGuardrailOutput,
    )
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class CreateGuardrailUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: CreateGuardrailInput,
    ) -> CreateGuardrailOutput:
        ObservationWindow(window=timedelta(seconds=dto.observation_window_seconds))

        metric_id = MetricId(value=dto.metric_id)

        guardrail = input_to_entity(dto)
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_METRICS)
            await uow.metrics.ensure_exists([metric_id])

            result = await uow.guardrails.save(guardrail)
            await uow.commit()

        return entity_to_output(result)
