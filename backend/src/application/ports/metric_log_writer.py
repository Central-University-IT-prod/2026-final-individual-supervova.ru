from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime
    from decimal import Decimal
    from uuid import UUID


@dataclass(frozen=True)
class MetricLogEntry:
    experiment_id: UUID
    variant_id: UUID | None
    metric_id: UUID
    value: Decimal | None
    computed_at: datetime


class MetricLogWriter(Protocol):
    async def write(self, entries: Sequence[MetricLogEntry]) -> None: ...


class MetricLogReader(Protocol):
    async def read_latest(
        self,
        experiment_id: UUID,
        metric_ids: Sequence[UUID],
    ) -> list[MetricLogEntry]:
        """Return the latest metric_log entries for experiment.

        Return the latest metric_log entry for each (metric_id, variant_id) pair
        within the given experiment. This includes both variant-specific rows
        (variant_id IS NOT NULL) and experiment-wide rows (variant_id IS NULL).
        """
        ...

    async def read_history(
        self,
        experiment_id: UUID,
        metric_ids: Sequence[UUID],
    ) -> list[MetricLogEntry]:
        """Return all metric_log entries for experiment ordered by computed_at.

        Used for building time-series graphs of metric dynamics.
        """
        ...
