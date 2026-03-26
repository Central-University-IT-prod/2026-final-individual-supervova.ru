from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

    from src.domain.report.value_objects.conflict_stats import ConflictStats


class ConflictStatsComputer(Protocol):
    async def compute_conflict_stats(
        self,
        experiment_id: UUID,
        start: datetime,
        end: datetime,
    ) -> ConflictStats | None: ...
