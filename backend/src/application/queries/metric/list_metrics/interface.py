from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.metric.list_metrics.dto import ListMetricsOutput
    from src.domain.user.value_objects.user_id import UserId


class ListMetricsQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        limit: int,
        offset: int,
    ) -> ListMetricsOutput: ...
