from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain.metric.entities import Metric
    from src.domain.metric.value_objects import MetricId


class MetricRepository(Protocol):
    async def save(self, metric: Metric) -> Metric: ...

    async def get_by_key(self, key: str) -> Metric | None: ...

    async def get_by_id(self, metric_id: MetricId) -> Metric | None: ...

    async def get_by_ids(self, ids: Sequence[MetricId]) -> Sequence[Metric]: ...

    async def ensure_exists(self, ids: Sequence[MetricId]) -> None: ...
