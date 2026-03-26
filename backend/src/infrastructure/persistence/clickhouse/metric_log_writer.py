from __future__ import annotations

from typing import TYPE_CHECKING

from asynch.cursors import DictCursor

from src.application.ports.metric_log_writer import MetricLogWriter

if TYPE_CHECKING:
    from collections.abc import Sequence

    from asynch.connection import Connection

    from src.application.ports.metric_log_writer import MetricLogEntry


class ClickHouseMetricLogWriter(MetricLogWriter):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def write(self, entries: Sequence[MetricLogEntry]) -> None:
        if not entries:
            return

        query = "INSERT INTO metric_log (experiment_id, variant_id, metric_id, value, computed_at) VALUES"
        params = [
            {
                "experiment_id": str(entry.experiment_id),
                "variant_id": str(entry.variant_id) if entry.variant_id else None,
                "metric_id": str(entry.metric_id),
                "value": float(entry.value) if entry.value is not None else None,
                "computed_at": entry.computed_at,
            }
            for entry in entries
        ]

        async with self._connection.cursor(cursor=DictCursor) as cursor:
            await cursor.execute(query, params)
