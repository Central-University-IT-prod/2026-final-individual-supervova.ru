from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.metric.get_metric.dto import GetMetricOutput
    from src.domain.user.value_objects.user_id import UserId


class GetMetricQueryHandlerInterface(Protocol):
    async def execute(
        self,
        initiator_id: UserId,
        key: str,
    ) -> GetMetricOutput: ...
