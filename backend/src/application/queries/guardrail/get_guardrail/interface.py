from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID

    from src.application.queries.guardrail.get_guardrail.dto import GetGuardrailOutput
    from src.domain.user.value_objects.user_id import UserId


class GetGuardrailQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        guardrail_id: UUID,
    ) -> GetGuardrailOutput: ...
