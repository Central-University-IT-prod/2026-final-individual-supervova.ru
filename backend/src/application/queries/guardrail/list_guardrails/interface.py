from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID

    from src.application.queries.guardrail.list_guardrails.dto import ListGuardrailsOutput
    from src.domain.user.value_objects.user_id import UserId


class ListGuardrailsQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        metric_id: UUID | None = None,
    ) -> ListGuardrailsOutput: ...
