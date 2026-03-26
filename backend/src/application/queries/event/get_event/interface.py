from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.event.get_event.dto import GetEventOutput
    from src.domain.user.value_objects.user_id import UserId


class GetEventQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        key: str,
    ) -> GetEventOutput: ...
