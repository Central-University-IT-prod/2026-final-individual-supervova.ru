from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.event.list_events.dto import ListEventsOutput
    from src.domain.user.value_objects.user_id import UserId


class ListEventsQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
        *,
        include_archived: bool = False,
    ) -> ListEventsOutput: ...
