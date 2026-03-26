from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from asynch.cursors import DictCursor

from src.application.ports.metric_computer import AGGREGATED_VARIANT_KEY, MetricComputer
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.infrastructure.persistence.clickhouse.query_builder import (
    EventMetricQueryBuilder,
    SubjectMetricQueryBuilder,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime
    from uuid import UUID

    from asynch.connection import Connection

    from src.domain.metric.entities import Metric
    from src.domain.metric.value_objects.metric_id import MetricId


class ClickHouseMetricComputer(MetricComputer):
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def compute_for_period(
        self,
        metrics: Sequence[Metric],
        start: datetime,
        end: datetime,
        experiment_id: UUID | None = None,
        group_by_variant: bool = True,
    ) -> dict[str, dict[str, dict[MetricId, Decimal | None]]]:
        return await self._execute_metrics(metrics, start, end, experiment_id, group_by_variant)

    async def compute_for_guardrail(
        self,
        metrics: Sequence[Metric],
        start: datetime,
        end: datetime,
        experiment_id: UUID | None = None,
        group_by_variant: bool = True,
    ) -> dict[str, dict[str, dict[MetricId, Decimal | None]]]:
        return await self._execute_metrics(metrics, start, end, experiment_id, group_by_variant)

    async def _execute_metrics(
        self,
        metrics: Sequence[Metric],
        start: datetime,
        end: datetime,
        experiment_id: UUID | None = None,
        group_by_variant: bool = True,
    ) -> dict[str, dict[str, dict[MetricId, Decimal | None]]]:
        subject_builder = SubjectMetricQueryBuilder()
        event_builder = EventMetricQueryBuilder()

        subject_builder.set_experiment_id(experiment_id)
        event_builder.set_experiment_id(experiment_id)

        for metric in metrics:
            if metric.aggregation_unit == AggregationUnit.SUBJECT:
                subject_builder.add_metric(metric)
            else:
                event_builder.add_metric(metric)

        subject_builder.set_time_window(start, end)
        event_builder.set_time_window(start, end)

        results: dict[str, dict[str, dict[MetricId, Decimal | None]]] = {}

        await self._process_builder(subject_builder, results, experiment_id, group_by_variant)
        await self._process_builder(event_builder, results, experiment_id, group_by_variant)

        for experiment_dict in results.values():
            for variant_dict in experiment_dict.values():
                for metric in metrics:
                    if metric.id is not None and metric.id not in variant_dict:
                        variant_dict[metric.id] = None

        return results

    async def _process_builder(
        self,
        builder: SubjectMetricQueryBuilder | EventMetricQueryBuilder,
        results: dict[str, dict[str, dict[MetricId, Decimal | None]]],
        experiment_id: UUID | None,
        group_by_variant: bool,
    ) -> None:
        sql = builder.build(group_by_variant=group_by_variant)
        if not sql:
            return

        rows = await self._fetch_rows(sql)
        for row in rows:
            exp_id = str(row["experiment_id"]) if not experiment_id else str(experiment_id)
            variant_id = str(row["variant_id"]) if group_by_variant else AGGREGATED_VARIANT_KEY
            if exp_id not in results:
                results[exp_id] = {}
            if variant_id not in results[exp_id]:
                results[exp_id][variant_id] = {}
            self._map_row_to_results(row, builder.get_alias_mapping(), results[exp_id][variant_id])

    async def _fetch_rows(self, sql: str) -> list[dict[str, object]]:
        async with self._connection.cursor(cursor=DictCursor) as cursor:
            await cursor.execute(sql)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows] if rows else []

    @staticmethod
    def _map_row_to_results(
        row: dict[str, object],
        alias_mapping: dict[str, object],
        results: dict[MetricId, Decimal | None],
    ) -> None:
        for alias, metric_id in alias_mapping.items():
            raw_value = row.get(alias)
            if raw_value is None:
                results[metric_id] = None  # type: ignore[index]
            else:
                results[metric_id] = Decimal(str(raw_value))  # type: ignore[index]
