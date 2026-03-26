from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from asynch.cursors import DictCursor

from src.application.ports.metric_log_writer import MetricLogEntry, MetricLogReader

if TYPE_CHECKING:
    from collections.abc import Sequence

    from asynch.connection import Connection


class ClickHouseMetricLogReader(MetricLogReader):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def read_latest(
        self,
        experiment_id: UUID,
        metric_ids: Sequence[UUID],
    ) -> list[MetricLogEntry]:
        if not metric_ids:
            return []

        metric_ids_csv = ", ".join(f"'{metric_id}'" for metric_id in metric_ids)

        query = (
            "SELECT experiment_id, variant_id, metric_id, value, computed_at"  # noqa: S608
            " FROM metric_log"
            f" WHERE experiment_id = '{experiment_id!s}'"
            f" AND metric_id IN ({metric_ids_csv})"
            " ORDER BY computed_at DESC"
            " LIMIT 1 BY metric_id, variant_id"
        )

        async with self._connection.cursor(cursor=DictCursor) as cursor:
            await cursor.execute(query)
            rows = await cursor.fetchall()

        if not rows:
            return []

        return [self._row_to_entry(dict(row)) for row in rows]

    async def read_history(
        self,
        experiment_id: UUID,
        metric_ids: Sequence[UUID],
    ) -> list[MetricLogEntry]:
        if not metric_ids:
            return []

        metric_ids_csv = ", ".join(f"'{metric_id}'" for metric_id in metric_ids)

        query = (
            "SELECT experiment_id, variant_id, metric_id, value, computed_at"  # noqa: S608
            " FROM metric_log"
            f" WHERE experiment_id = '{experiment_id!s}'"
            f" AND metric_id IN ({metric_ids_csv})"
            " ORDER BY computed_at ASC"
        )

        async with self._connection.cursor(cursor=DictCursor) as cursor:
            await cursor.execute(query)
            rows = await cursor.fetchall()

        if not rows:
            return []

        return [self._row_to_entry(dict(row)) for row in rows]

    @staticmethod
    def _row_to_entry(row: dict[str, object]) -> MetricLogEntry:
        variant_id_raw = row["variant_id"]
        value_raw = row["value"]
        computed_at_raw = row["computed_at"]

        return MetricLogEntry(
            experiment_id=UUID(str(row["experiment_id"])),
            variant_id=UUID(str(variant_id_raw)) if variant_id_raw is not None else None,
            metric_id=UUID(str(row["metric_id"])),
            value=Decimal(str(value_raw)) if value_raw is not None else None,
            computed_at=computed_at_raw,  # type: ignore[arg-type]
        )
