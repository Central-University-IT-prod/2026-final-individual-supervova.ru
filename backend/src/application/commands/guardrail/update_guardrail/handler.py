from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from src.application.commands.guardrail.update_guardrail.mapper import entity_to_output
from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.guardrail.value_objects.observation_window import ObservationWindow
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.guardrail.update_guardrail.dto import (
        UpdateGuardrailInput,
        UpdateGuardrailOutput,
    )
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class UpdateGuardrailUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: UpdateGuardrailInput,
    ) -> UpdateGuardrailOutput:
        guardrail_id = GuardrailId(value=dto.guardrail_id)
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_METRICS)
            guardrail = await uow.guardrails.get_by_id(guardrail_id)
            if guardrail is None or guardrail.is_archived:
                msg = f"Guardrail with id {dto.guardrail_id} not found"
                raise GuardrailNotFoundError(msg)

            if dto.threshold is not None:
                guardrail.update_threshold(dto.threshold)

            if dto.observation_window_seconds is not None:
                ow = ObservationWindow(window=timedelta(seconds=dto.observation_window_seconds))
                guardrail.update_observation_window(ow)

            if dto.action is not None:
                guardrail.update_action(dto.action)

            result = await uow.guardrails.save(guardrail)
            await uow.commit()

        return entity_to_output(result)
