from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType

if TYPE_CHECKING:
    from src.domain.metric.entities import Metric

SAFE_FIELD_REGEX = re.compile(r"^[a-zA-Z0-9_]+$")

EVENT_OCCURENCES_TABLE = "event_occurrences"


def _validate_field_key(value: str) -> str:
    if not SAFE_FIELD_REGEX.fullmatch(value):
        msg = f"Field key {value!r} contains unsafe characters. Only [a-zA-Z0-9_] are allowed."
        raise ValueError(msg)
    return value


def _uuid(value: object) -> str:
    raw = getattr(value, "value", value)
    return str(raw)


def _uuid_literal(value: object) -> str:
    return f"'{_uuid(value)}'::UUID"


@dataclass
class _RegisteredMetric:
    metric: Metric
    alias: str


@dataclass
class _BuildContext:
    metrics: list[_RegisteredMetric] = field(default_factory=list)
    require_event_type_ids: set[str] = field(default_factory=set)
    metric_event_type_ids: set[str] = field(default_factory=set)
    counter: int = 0


# inspired by https://youtu.be/J941UdT2neA?si=YrJaitGCKoBIxjsz&t=2023
class BaseMetricQueryBuilder(ABC):
    def __init__(self) -> None:
        self._ctx = _BuildContext()
        self._time_start: datetime | None = None
        self._time_end: datetime | None = None
        self._experiment_id: UUID | None = None

    @abstractmethod
    def build(self) -> str | None: ...

    def set_experiment_id(self, exp_id: UUID | None) -> BaseMetricQueryBuilder:
        self._experiment_id = exp_id
        return self

    def add_metric(self, metric: Metric) -> BaseMetricQueryBuilder:
        cs = metric.computation_settings
        if cs.event_field_key:
            _validate_field_key(cs.event_field_key)
        if cs.denominator_event_field_key:
            _validate_field_key(cs.denominator_event_field_key)

        alias = f"m{self._ctx.counter}"
        self._ctx.counter += 1

        self._ctx.metrics.append(_RegisteredMetric(metric=metric, alias=alias))
        self._ctx.metric_event_type_ids.add(_uuid(cs.event_id))

        if metric.computation_type == ComputationType.RATE and cs.denominator_event_id:
            self._ctx.metric_event_type_ids.add(_uuid(cs.denominator_event_id))

        for req_id in cs.require_events_ids:
            self._ctx.require_event_type_ids.add(_uuid(req_id))

        return self

    def set_time_window(self, start: datetime, end: datetime) -> BaseMetricQueryBuilder:
        self._time_start = start
        self._time_end = end
        return self

    def get_alias_mapping(self) -> dict[str, object]:
        return {registered_metric.alias: registered_metric.metric.id for registered_metric in self._ctx.metrics}

    def _time_filter(self, table_alias: str = "") -> str:
        if self._time_start is None or self._time_end is None:
            return ""
        prefix = f"{table_alias}." if table_alias else ""
        start = self._time_start.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        end = self._time_end.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        return f" AND {prefix}timestamp >= '{start}' AND {prefix}timestamp < '{end}'"

    def _has_required_ids(self, metrics: list[_RegisteredMetric]) -> bool:
        return any(registered_metric.metric.computation_settings.require_events_ids for registered_metric in metrics)

    def _required_ids_condition(self, metric: Metric) -> str:
        if not metric.computation_settings.require_events_ids:
            return ""
        ids = ", ".join(_uuid_literal(rid) for rid in metric.computation_settings.require_events_ids)
        return f" AND hasAll(ifNull(rqids.present_types, []), [{ids}])"

    def _collect_event_ids(self, metrics: list[_RegisteredMetric]) -> set[str]:
        ids: set[str] = set()
        for registered_metric in metrics:
            cs = registered_metric.metric.computation_settings
            ids.add(_uuid(cs.event_id))
            if registered_metric.metric.computation_type == ComputationType.RATE and cs.denominator_event_id:
                ids.add(_uuid(cs.denominator_event_id))
        return ids

    def _required_ids_for_metric_cte(self, metrics: list[_RegisteredMetric]) -> str:
        all_require: set[str] = set()
        for registered_metric in metrics:
            for rid in registered_metric.metric.computation_settings.require_events_ids:
                all_require.add(_uuid(rid))

        formatted_event_ids = ", ".join(f"'{uid}'" for uid in sorted(all_require))
        e_time_filter = self._time_filter("e")

        lines = [
            "required_ids_for_metric AS (",
            "    SELECT",
            "        decision_id,",
            "        subject_id,",
            "        groupUniqArray(e.event_type_id) AS present_types",
            "    FROM decisions_log d",
            f"    JOIN {EVENT_OCCURENCES_TABLE} e USING (decision_id, subject_id)",
        ]

        where_clauses = [f"e.event_type_id IN ({formatted_event_ids})"]
        if self._experiment_id:
            where_clauses.append(f"d.experiment_id = '{self._experiment_id}'")

        if e_time_filter:
            where_clauses.append(e_time_filter.strip().removeprefix("AND "))

        lines.append(f"    WHERE {' AND '.join(where_clauses)}")
        lines.append("    GROUP BY decision_id, subject_id")
        lines.append(")")

        return "\n".join(lines)


class EventMetricQueryBuilder(BaseMetricQueryBuilder):
    def build(self, group_by_variant: bool = True) -> str | None:
        metrics = [
            registered_metric
            for registered_metric in self._ctx.metrics
            if registered_metric.metric.aggregation_unit == AggregationUnit.EVENT
        ]
        return self._build_event_sql(metrics, group_by_variant) if metrics else None

    def _build_event_sql(self, metrics: list[_RegisteredMetric], group_by_variant: bool) -> str:
        parts: list[str] = []
        has_required_ids = self._has_required_ids(metrics)

        if has_required_ids:
            parts.append("WITH")
            parts.append(self._required_ids_for_metric_cte(metrics))

        select_exprs = [self._event_select_expr(registered_metric) for registered_metric in metrics]

        event_ids = self._collect_event_ids(metrics)
        formatted_event_ids = ", ".join(f"'{uid}'" for uid in sorted(event_ids))

        select_block = ",\n    ".join(select_exprs)

        if self._experiment_id:
            select_block_with_id = (
                f"    d.variant_id,\n    {select_block}" if group_by_variant else f"    {select_block}"
            )
            parts.append(f"SELECT\n{select_block_with_id}")
        else:
            select_block_with_id = (
                f"    d.experiment_id,\n    d.variant_id,\n    {select_block}"
                if group_by_variant
                else f"    d.experiment_id,\n    {select_block}"
            )
            parts.append(f"SELECT\n{select_block_with_id}")

        e_time_filter = self._time_filter("")
        e_where = f"WHERE event_type_id IN ({formatted_event_ids}){e_time_filter}"

        parts.append("FROM decisions_log d")
        parts.append(
            f"LEFT JOIN (\n    SELECT * FROM {EVENT_OCCURENCES_TABLE} {e_where}\n) e USING (decision_id, subject_id)"
        )
        if has_required_ids:
            parts.append(
                "LEFT JOIN required_ids_for_metric rqids"
                " ON d.decision_id = rqids.decision_id"
                " AND d.subject_id = rqids.subject_id"
            )

        if self._experiment_id:
            parts.append(f"WHERE d.experiment_id = '{self._experiment_id}'")
            if group_by_variant:
                parts.append("GROUP BY d.variant_id")
        else:
            group_by_clause = (
                "GROUP BY d.experiment_id, d.variant_id" if group_by_variant else "GROUP BY d.experiment_id"
            )
            parts.append(group_by_clause)

        return "\n".join(parts)

    def _event_select_expr(self, registered_metric: _RegisteredMetric) -> str:
        metric = registered_metric.metric
        cs = metric.computation_settings
        alias = registered_metric.alias
        event_id_literal = _uuid_literal(cs.event_id)
        required_ids_condition_sql = self._required_ids_condition(metric)
        event_match_condition_sql = f"e.event_type_id = {event_id_literal}{required_ids_condition_sql}"

        if metric.computation_type == ComputationType.RATE:
            return self._event_rate_expr(registered_metric)

        if metric.computation_type == ComputationType.COUNT:
            return f"countIf({event_match_condition_sql}) AS {alias}"

        validated_field_key = _validate_field_key(cs.event_field_key)  # type: ignore[arg-type]

        if metric.computation_type == ComputationType.PERCENTILE:
            percentile_fraction = (cs.percentile_value or 50) / 100
            return (
                f"quantileIf({percentile_fraction})"
                f"(e.metadata.{validated_field_key}::Float64, {event_match_condition_sql}) AS {alias}"
            )

        computation_type_to_agg = {
            ComputationType.SUM: "sumIf",
            ComputationType.AVG: "avgIf",
            ComputationType.MIN: "minIf",
            ComputationType.MAX: "maxIf",
        }
        agg = computation_type_to_agg[metric.computation_type]
        return f"{agg}(e.metadata.{validated_field_key}::Float64, {event_match_condition_sql}) AS {alias}"

    def _event_rate_expr(self, registered_metric: _RegisteredMetric) -> str:
        metric = registered_metric.metric
        cs = metric.computation_settings
        alias = registered_metric.alias
        required_ids_condition_sql = self._required_ids_condition(metric)

        numerator_event_id_literal = _uuid_literal(cs.event_id)
        denominator_event_id_literal = _uuid_literal(cs.denominator_event_id)

        if cs.event_field_key:
            numerator_field_key = _validate_field_key(cs.event_field_key)
            num = (
                f"sumIf(e.metadata.{numerator_field_key}::Float64, "
                f"e.event_type_id = {numerator_event_id_literal}{required_ids_condition_sql})"
            )
        else:
            num = f"countIf(e.event_type_id = {numerator_event_id_literal}{required_ids_condition_sql})"

        if cs.denominator_event_field_key:
            denominator_field_key = _validate_field_key(cs.denominator_event_field_key)
            den = (
                f"sumIf(e.metadata.{denominator_field_key}::Float64, "
                f"e.event_type_id = {denominator_event_id_literal}{required_ids_condition_sql})"
            )
        else:
            den = f"countIf(e.event_type_id = {denominator_event_id_literal}{required_ids_condition_sql})"

        return f"{num} / nullIf({den}, 0) AS {alias}"


class SubjectMetricQueryBuilder(BaseMetricQueryBuilder):
    def build(self, group_by_variant: bool = True) -> str | None:
        metrics = [
            registered_metric
            for registered_metric in self._ctx.metrics
            if registered_metric.metric.aggregation_unit == AggregationUnit.SUBJECT
        ]
        return self._build_subject_sql(metrics, group_by_variant) if metrics else None

    def _build_subject_sql(self, metrics: list[_RegisteredMetric], group_by_variant: bool) -> str:
        parts: list[str] = ["WITH"]
        has_required_ids = self._has_required_ids(metrics)

        if has_required_ids:
            parts.append(self._required_ids_for_metric_cte(metrics) + ",")

        per_subj_exprs: list[str] = []
        for registered_metric in metrics:
            per_subj_exprs.extend(self._subject_per_subject_exprs(registered_metric))

        event_ids = self._collect_event_ids(metrics)
        formatted_event_ids = ", ".join(f"'{uid}'" for uid in sorted(event_ids))

        per_subj_block = ",\n        ".join(per_subj_exprs)

        e_time_filter = self._time_filter("")
        e_where = f"WHERE event_type_id IN ({formatted_event_ids}){e_time_filter}"

        per_subj_lines = [
            "per_subject AS (",
            "   SELECT",
        ]
        if not self._experiment_id:
            per_subj_lines.append("       d.experiment_id,")

        if group_by_variant:
            per_subj_lines.append("       d.variant_id,")

        per_subj_lines.extend(
            [
                "       d.subject_id,",
                f"          {per_subj_block}",
                "  FROM decisions_log d",
                f"  LEFT JOIN (\n      SELECT * FROM {EVENT_OCCURENCES_TABLE} {e_where}\n  ) e USING (decision_id, subject_id)",
            ]
        )
        if has_required_ids:
            per_subj_lines.append(
                "   LEFT JOIN required_ids_for_metric rqids ON d.decision_id = rqids.decision_id AND d.subject_id = rqids.subject_id"
            )

        if self._experiment_id:
            per_subj_lines.append(f"  WHERE d.experiment_id = '{self._experiment_id}'")
            if group_by_variant:
                per_subj_lines.append("    GROUP BY d.variant_id, d.subject_id")
            else:
                per_subj_lines.append("    GROUP BY d.subject_id")
        elif group_by_variant:
            per_subj_lines.append("    GROUP BY d.experiment_id, d.variant_id, d.subject_id")
        else:
            per_subj_lines.append("    GROUP BY d.experiment_id, d.subject_id")

        per_subj_lines.append(")")
        parts.append("\n".join(per_subj_lines))

        final_exprs = [self._subject_final_expr(registered_metric) for registered_metric in metrics]

        final_block = ",\n    ".join(final_exprs)

        if self._experiment_id:
            if group_by_variant:
                parts.append(f"SELECT\n    variant_id,\n    {final_block}")
                parts.append("FROM per_subject")
                parts.append("GROUP BY variant_id")
            else:
                parts.append(f"SELECT\n    {final_block}")
                parts.append("FROM per_subject")
        elif group_by_variant:
            parts.append(f"SELECT\n    experiment_id,\n    variant_id,\n    {final_block}")
            parts.append("FROM per_subject")
            parts.append("GROUP BY experiment_id, variant_id")
        else:
            parts.append(f"SELECT\n    experiment_id,\n    {final_block}")
            parts.append("FROM per_subject")
            parts.append("GROUP BY experiment_id")

        return "\n".join(parts)

    def _subject_per_subject_exprs(self, registered_metric: _RegisteredMetric) -> list[str]:
        metric = registered_metric.metric
        cs = metric.computation_settings
        alias = registered_metric.alias
        event_id_literal = _uuid_literal(cs.event_id)
        required_ids_condition_sql = self._required_ids_condition(metric)
        event_match_condition_sql = f"e.event_type_id = {event_id_literal}{required_ids_condition_sql}"

        if metric.computation_type == ComputationType.COUNT:
            return [f"countIf({event_match_condition_sql}) AS {alias}_val"]

        if metric.computation_type in (
            ComputationType.SUM,
            ComputationType.AVG,
            ComputationType.MIN,
            ComputationType.MAX,
        ):
            validated_field_key = _validate_field_key(cs.event_field_key)  # type: ignore[arg-type]
            return [f"sumIf(e.metadata.{validated_field_key}::Float64, {event_match_condition_sql}) AS {alias}_val"]

        msg = f"Unsupported SUBJECT computation type: {metric.computation_type}"
        raise ValueError(msg)

    def _subject_final_expr(self, registered_metric: _RegisteredMetric) -> str:
        alias = registered_metric.alias

        final_expr = {
            ComputationType.COUNT: f"countIf({alias}_val > 0) AS {alias}",
            ComputationType.SUM: f"sum({alias}_val) AS {alias}",
            ComputationType.AVG: f"avg({alias}_val) AS {alias}",
            ComputationType.MIN: f"min({alias}_val) AS {alias}",
            ComputationType.MAX: f"max({alias}_val) AS {alias}",
            ComputationType.PERCENTILE: f"quantile({alias}_val) AS {alias}",
        }
        return final_expr[registered_metric.metric.computation_type]
