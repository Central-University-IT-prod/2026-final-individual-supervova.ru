from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime
    from decimal import Decimal
    from uuid import UUID

    from src.domain.metric.entities import Metric
    from src.domain.metric.value_objects.metric_id import MetricId

AGGREGATED_VARIANT_KEY = "ALL"


class MetricComputer(Protocol):
    async def compute_for_period(
        self,
        metrics: Sequence[Metric],
        start: datetime,
        end: datetime,
        experiment_id: UUID | None = None,
        group_by_variant: bool = True,
    ) -> dict[str, dict[str, dict[MetricId, Decimal | None]]]: ...

    async def compute_for_guardrail(
        self,
        metrics: Sequence[Metric],
        start: datetime,
        end: datetime,
        experiment_id: UUID | None = None,
        group_by_variant: bool = True,
    ) -> dict[str, dict[str, dict[MetricId, Decimal | None]]]: ...
