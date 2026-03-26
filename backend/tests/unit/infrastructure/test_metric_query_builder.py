"""Unit tests for MetricQueryBuilder — validates generated SQL structure."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from uuid6 import uuid7

from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.metric.value_objects.event_computation_settings import EventComputationSettings
from src.domain.metric.value_objects.metric_id import MetricId
from src.infrastructure.persistence.clickhouse.query_builder import (
    EventMetricQueryBuilder,
    SubjectMetricQueryBuilder,
)


def _make_metric(
    *,
    computation_type: ComputationType = ComputationType.COUNT,
    aggregation_unit: AggregationUnit = AggregationUnit.EVENT,
    event_field_key: str | None = None,
    denominator_event_id: EventTypeId | None = None,
    denominator_event_field_key: str | None = None,
    require_events_ids: set[EventTypeId] | None = None,
    percentile_value: float | None = None,
) -> Metric:
    return Metric(
        id=MetricId(uuid7()),
        key="test_metric",
        name="Test Metric",
        computation_type=computation_type,
        aggregation_unit=aggregation_unit,
        computation_settings=EventComputationSettings(
            event_id=EventTypeId(uuid7()),
            event_field_key=event_field_key,
            denominator_event_id=denominator_event_id,
            denominator_event_field_key=denominator_event_field_key,
            require_events_ids=require_events_ids or set(),
            percentile_value=percentile_value,
        ),
    )


class TestEventCountMetric:
    def test_single_event_count_no_require_no_time(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "countIf(" in sql
        assert "event_occurrences" in sql
        assert "BETWEEN" not in sql
        assert "decision_coverage" not in sql
        assert "hasAll" not in sql

    def test_subject_query_returns_none(self) -> None:
        metric = _make_metric(aggregation_unit=AggregationUnit.EVENT)
        builder = SubjectMetricQueryBuilder()
        builder.add_metric(metric)

        assert builder.build() is None


class TestSubjectSumWithRequire:
    def test_subject_sum_with_require_and_time_window(self) -> None:
        req_1 = EventTypeId(uuid7())
        req_2 = EventTypeId(uuid7())
        metric = _make_metric(
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_field_key="revenue",
            require_events_ids={req_1, req_2},
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)
        builder.set_time_window(
            datetime(2026, 1, 1, tzinfo=UTC),
            datetime(2026, 2, 1, tzinfo=UTC),
        )

        sql = builder.build()

        assert sql is not None
        # prerequisites
        assert "required_ids_for_metric" in sql
        assert "hasAll(" in sql
        assert str(req_1.value) in sql
        assert str(req_2.value) in sql
        assert "per_subject" in sql
        assert "GROUP BY d.experiment_id, d.variant_id, d.subject_id" in sql
        assert "sum(m0_val)" in sql
        assert "metadata.revenue::Float64" in sql
        assert ">=" in sql

    def test_event_query_returns_none(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_field_key="revenue",
        )
        builder = EventMetricQueryBuilder()
        builder.add_metric(metric)

        assert builder.build() is None


class TestEventPercentile:
    def test_percentile_uses_quantile_if(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.PERCENTILE,
            aggregation_unit=AggregationUnit.EVENT,
            event_field_key="latency",
            percentile_value=95.0,
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "quantileIf(0.95)" in sql
        assert "metadata.latency::Float64" in sql


class TestEventRate:
    def test_rate_with_field_keys(self) -> None:
        den_id = EventTypeId(uuid7())
        metric = _make_metric(
            computation_type=ComputationType.RATE,
            aggregation_unit=AggregationUnit.EVENT,
            event_field_key="conversions",
            denominator_event_id=den_id,
            denominator_event_field_key="impressions",
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "sumIf(e.metadata.conversions::Float64" in sql
        assert "sumIf(e.metadata.impressions::Float64" in sql
        assert str(den_id.value) in sql
        assert " / " in sql

    def test_rate_without_field_keys_uses_count(self) -> None:
        den_id = EventTypeId(uuid7())
        metric = _make_metric(
            computation_type=ComputationType.RATE,
            aggregation_unit=AggregationUnit.EVENT,
            denominator_event_id=den_id,
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "countIf(" in sql
        assert " / " in sql


class TestSubjectRate:
    def test_subject_rate_not_allowed(self) -> None:
        from src.domain.metric.exceptions import InvalidMetricDataError

        with pytest.raises(InvalidMetricDataError, match="RATE"):
            _make_metric(
                computation_type=ComputationType.RATE,
                aggregation_unit=AggregationUnit.SUBJECT,
                event_field_key="revenue",
                denominator_event_id=EventTypeId(uuid7()),
                denominator_event_field_key="views",
            )


class TestSubjectCountAvgMinMax:
    def test_subject_count(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.SUBJECT,
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "countIf(m0_val > 0)" in sql

    def test_subject_avg(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.AVG,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_field_key="revenue",
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "avg(m0_val)" in sql

    def test_subject_min(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.MIN,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_field_key="revenue",
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "min(m0_val)" in sql

    def test_subject_max(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.MAX,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_field_key="revenue",
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "max(m0_val)" in sql


class TestBatchMultipleMetrics:
    def test_batch_event_metrics(self) -> None:
        m1 = _make_metric(
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
        )
        m2 = _make_metric(
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            event_field_key="amount",
        )
        builder = EventMetricQueryBuilder()
        builder.add_metric(m1)
        builder.add_metric(m2)

        sql = builder.build()

        assert sql is not None
        assert "m0" in sql
        assert "m1" in sql
        assert "countIf(" in sql
        assert "sumIf(" in sql


class TestTimeWindow:
    def test_time_window_included(self) -> None:
        metric = _make_metric()
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)
        builder.set_time_window(
            datetime(2026, 1, 1, tzinfo=UTC),
            datetime(2026, 2, 1, tzinfo=UTC),
        )

        sql = builder.build()

        assert sql is not None
        assert ">=" in sql
        assert "< '2026-02-01" in sql
        assert "2026-01-01" in sql
        assert "2026-02-01" in sql

    def test_time_window_excluded(self) -> None:
        metric = _make_metric()
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()

        assert sql is not None
        assert "BETWEEN" not in sql


class TestEligibility:
    def test_eligibility_omitted_when_no_require(self) -> None:
        metric = _make_metric()
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()
        assert sql is not None
        assert "hasAll" not in sql
        assert "decision_coverage" not in sql

    def test_mixed_require_and_no_require(self) -> None:
        req = EventTypeId(uuid7())
        m_with_req = _make_metric(
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            require_events_ids={req},
        )
        m_without_req = _make_metric(
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            event_field_key="amount",
        )
        builder = EventMetricQueryBuilder()
        builder.add_metric(m_with_req)
        builder.add_metric(m_without_req)

        sql = builder.build()
        assert sql is not None
        assert "required_ids_for_metric" in sql
        # hasAll appears for m_with_req only
        assert "hasAll(" in sql
        assert str(req.value) in sql
        # m_without_req should NOT have hasAll in its expression
        # We check that sumIf does not contain hasAll
        sum_idx = sql.index("sumIf(")
        sum_end = sql.index(" AS m1", sum_idx)
        sum_expr = sql[sum_idx:sum_end]
        assert "hasAll" not in sum_expr


class TestInjectionProtection:
    def test_invalid_field_key_raises(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            event_field_key="'; DROP TABLE --",
        )

        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        with pytest.raises(ValueError, match="unsafe characters"):
            builder.add_metric(metric)

    def test_valid_field_key_accepted(self) -> None:
        metric = _make_metric(
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            event_field_key="revenue_usd_v2",
        )
        builder = (
            SubjectMetricQueryBuilder()
            if metric.aggregation_unit == AggregationUnit.SUBJECT
            else EventMetricQueryBuilder()
        )
        builder.add_metric(metric)

        sql = builder.build()
        assert sql is not None
        assert "revenue_usd_v2" in sql


class TestAliasMapping:
    def test_alias_mapping_matches_metrics(self) -> None:
        m1 = _make_metric()
        m2 = _make_metric()
        builder = EventMetricQueryBuilder()
        builder.add_metric(m1)
        builder.add_metric(m2)

        mapping = builder.get_alias_mapping()

        assert mapping == {"m0": m1.id, "m1": m2.id}
