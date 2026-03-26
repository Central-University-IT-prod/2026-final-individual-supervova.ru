from __future__ import annotations

from typing import Protocol


class MetricRefresher(Protocol):
    async def refresh_metrics_for_running_experiments(self) -> None: ...
