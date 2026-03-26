from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.domain.guardrail.value_objects.guardrail_id import GuardrailId
from src.domain.user.value_objects.permission import Permission

if TYPE_CHECKING:
    from src.application.commands.guardrail.archive_guardrail.dto import ArchiveGuardrailInput
    from src.application.interfaces.uow import UnitOfWork
    from src.domain.user.value_objects.user_id import UserId


class ArchiveGuardrailUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
    ) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        dto: ArchiveGuardrailInput,
    ) -> None:
        guardrail_id = GuardrailId(value=dto.guardrail_id)
        async with self._uow as uow:
            await uow.users.ensure_permission(initiator_id, Permission.MANAGE_METRICS)
            guardrail = await uow.guardrails.get_by_id(guardrail_id)
            if guardrail is None or guardrail.is_archived:
                msg = f"Guardrail with id {dto.guardrail_id} not found or already archived"
                raise GuardrailNotFoundError(msg)

            guardrail.archive()
            await uow.guardrails.save(guardrail)
            await uow.commit()
