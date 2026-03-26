from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from uuid import UUID

    from src.application.queries.decision.get_decision.dto import GetDecisionOutput


class GetDecisionQueryHandlerInterface(Protocol):
    async def execute(self, decision_id: UUID) -> GetDecisionOutput | None: ...
