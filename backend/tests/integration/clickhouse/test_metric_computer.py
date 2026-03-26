"""Integration tests for ClickHouseMetricComputer.

Standard test dataset
=====================

Experiment with 2 variants (control, treatment), 3 event types, 4 subjects.

Per-subject events (metadata ``amount`` values in brackets)::

  user_1 (control):   page_view × 3 [10, 20, 30]   purchase × 2 [100, 200]
  user_2 (control):   page_view × 2 [15, 25]
  user_3 (treatment): page_view × 4 [5, 10, 15, 20]  purchase × 3 [50, 150, 300]  signup × 1
  user_4 (treatment): page_view × 1 [40]              purchase × 1 [250]
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.application.ports.metric_computer import AGGREGATED_VARIANT_KEY
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.metric.value_objects.event_computation_settings import EventComputationSettings
from src.domain.metric.value_objects.metric_id import MetricId
from src.infrastructure.persistence.clickhouse.metric_computer import ClickHouseMetricComputer

if TYPE_CHECKING:
    from uuid import UUID

    from asynch.connection import Connection

pytestmark = pytest.mark.asyncio

# ── Fixed identifiers for the standard dataset ──────────────────────────

EXPERIMENT_ID = uuid7()
ANOTHER_EXPERIMENT_ID = uuid7()
CONTROL_VARIANT_ID = uuid7()
TREATMENT_VARIANT_ID = uuid7()

EVENT_TYPE_PAGE_VIEW = uuid7()
EVENT_TYPE_PURCHASE = uuid7()
EVENT_TYPE_SIGNUP = uuid7()

DECISION_ID_1 = uuid7()
DECISION_ID_2 = uuid7()
DECISION_ID_3 = uuid7()
DECISION_ID_4 = uuid7()

SUBJECT_ID_1 = uuid7()
SUBJECT_ID_2 = uuid7()
SUBJECT_ID_3 = uuid7()
SUBJECT_ID_4 = uuid7()

FLAG_ID = uuid7()

WINDOW_START = datetime(2025, 1, 1, tzinfo=UTC)
WINDOW_END = datetime(2025, 2, 1, tzinfo=UTC)


# ── Helpers ──────────────────────────────────────────────────────────────


def _make_metric(
    *,
    key: str = "test_metric",
    computation_type: ComputationType = ComputationType.COUNT,
    aggregation_unit: AggregationUnit = AggregationUnit.EVENT,
    event_id: UUID | None = None,
    event_field_key: str | None = None,
    denominator_event_id: UUID | None = None,
    denominator_event_field_key: str | None = None,
    percentile_value: float | None = None,
    require_events_ids: set[UUID] | None = None,
) -> Metric:
    return Metric(
        id=MetricId(uuid7()),
        key=key,
        name=f"Test {key}",
        computation_type=computation_type,
        aggregation_unit=aggregation_unit,
        computation_settings=EventComputationSettings(
            event_id=EventTypeId(event_id or EVENT_TYPE_PAGE_VIEW),
            event_field_key=event_field_key,
            denominator_event_id=EventTypeId(denominator_event_id) if denominator_event_id else None,
            denominator_event_field_key=denominator_event_field_key,
            percentile_value=percentile_value,
            require_events_ids={EventTypeId(r) for r in require_events_ids} if require_events_ids else set(),
        ),
    )


def _extract_metric_value(
    result: dict,
    metric: Metric,
    *,
    experiment_id: UUID = EXPERIMENT_ID,
    variant_id: UUID | None = None,
) -> Decimal | None:
    experiment_key = str(experiment_id)
    variant_key = str(variant_id) if variant_id else AGGREGATED_VARIANT_KEY
    return result[experiment_key][variant_key][metric.id]


# ── SQL seed helpers ─────────────────────────────────────────────────────


def _decision_row(
    decision_id: UUID,
    subject_id: UUID,
    experiment_id: UUID,
    variant_id: UUID,
    timestamp: str = "2025-01-15 00:00:00.000",
) -> str:
    return (
        f"('{decision_id}','{subject_id}','{FLAG_ID}',"
        f"'{experiment_id}','{variant_id}','OK','{timestamp}')"
    )


def _occurrence_row(
    event_type_id: UUID,
    decision_id: UUID,
    subject_id: UUID,
    *,
    amount: float | None = None,
    timestamp: str = "2025-01-15 12:00:00.000",
) -> str:
    metadata = f'{{"amount": {amount}}}' if amount is not None else "{}"
    return f"('{uuid7()}','{event_type_id}','{decision_id}','{subject_id}','{timestamp}','{metadata}')"


async def _insert_decisions(conn: Connection, rows: list[str]) -> None:
    async with conn.cursor() as cur:
        await cur.execute(
            "INSERT INTO decisions_log"
            " (decision_id, subject_id, flag_id,"
            "  experiment_id, variant_id, status, created_at)"
            f" VALUES {','.join(rows)}"
        )


async def _insert_occurrences(conn: Connection, rows: list[str]) -> None:
    async with conn.cursor() as cur:
        await cur.execute(
            "INSERT INTO event_occurrences"
            " (occurence_id, event_type_id, decision_id,"
            "  subject_id, timestamp, metadata)"
            f" VALUES {','.join(rows)}"
        )


async def _seed_standard(conn: Connection) -> None:
    """Insert the standard 4-user dataset described in the module docstring."""
    await _insert_decisions(
        conn,
        [
            _decision_row(DECISION_ID_1, SUBJECT_ID_1, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            _decision_row(DECISION_ID_2, SUBJECT_ID_2, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            _decision_row(DECISION_ID_3, SUBJECT_ID_3, EXPERIMENT_ID, TREATMENT_VARIANT_ID),
            _decision_row(DECISION_ID_4, SUBJECT_ID_4, EXPERIMENT_ID, TREATMENT_VARIANT_ID),
        ],
    )

    occurrence_rows: list[str] = [
        *[_occurrence_row(EVENT_TYPE_PAGE_VIEW, DECISION_ID_1, SUBJECT_ID_1, amount=a) for a in (10, 20, 30)],
        *[_occurrence_row(EVENT_TYPE_PURCHASE, DECISION_ID_1, SUBJECT_ID_1, amount=a) for a in (100, 200)],
        *[_occurrence_row(EVENT_TYPE_PAGE_VIEW, DECISION_ID_2, SUBJECT_ID_2, amount=a) for a in (15, 25)],
        *[_occurrence_row(EVENT_TYPE_PAGE_VIEW, DECISION_ID_3, SUBJECT_ID_3, amount=a) for a in (5, 10, 15, 20)],
        *[_occurrence_row(EVENT_TYPE_PURCHASE, DECISION_ID_3, SUBJECT_ID_3, amount=a) for a in (50, 150, 300)],
        _occurrence_row(EVENT_TYPE_SIGNUP, DECISION_ID_3, SUBJECT_ID_3),
        _occurrence_row(EVENT_TYPE_PAGE_VIEW, DECISION_ID_4, SUBJECT_ID_4, amount=40),
        _occurrence_row(EVENT_TYPE_PURCHASE, DECISION_ID_4, SUBJECT_ID_4, amount=250),
    ]

    await _insert_occurrences(conn, occurrence_rows)


@pytest.fixture
async def seeded(clickhouse_conn: Connection) -> Connection:
    await _seed_standard(clickhouse_conn)
    return clickhouse_conn


# ── Event-level metrics ──────────────────────────────────────────────────


class TestEventLevelAggregations:
    """EVENT-level COUNT / SUM / AVG / MIN / MAX computed per variant."""

    async def test_count(self, seeded: Connection) -> None:
        # page_view counts: ctrl = 3+2 = 5, treat = 4+1 = 5
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(key="evt_count_pv", event_id=EVENT_TYPE_PAGE_VIEW)

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(5)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(5)

    async def test_sum(self, seeded: Connection) -> None:
        # page_view sum(amount): ctrl = 100, treat = 90
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_sum_pv",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(100)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(90)

    async def test_avg(self, seeded: Connection) -> None:
        # page_view avg(amount): ctrl = 100/5 = 20, treat = 90/5 = 18
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_avg_pv",
            computation_type=ComputationType.AVG,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert float(_extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID)) == pytest.approx(20.0)
        assert float(_extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID)) == pytest.approx(18.0)

    async def test_min(self, seeded: Connection) -> None:
        # page_view min(amount): ctrl = 10, treat = 5
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_min_pv",
            computation_type=ComputationType.MIN,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(10)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(5)

    async def test_max(self, seeded: Connection) -> None:
        # page_view max(amount): ctrl = 30, treat = 40
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_max_pv",
            computation_type=ComputationType.MAX,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(30)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(40)


class TestEventLevelPercentile:
    """EVENT PERCENTILE — uses ClickHouse quantileIf (t-digest, approximate)."""

    async def test_p50(self, seeded: Connection) -> None:
        # page_view P50(amount):
        #   ctrl  [10, 15, 20, 25, 30] → median ≈ 20
        #   treat [5, 10, 15, 20, 40]  → median ≈ 15
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_p50_pv",
            computation_type=ComputationType.PERCENTILE,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
            percentile_value=50.0,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        ctrl_value = _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID)
        treat_value = _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID)
        assert float(ctrl_value) == pytest.approx(20.0, abs=2)
        assert float(treat_value) == pytest.approx(15.0, abs=2)

    async def test_p99_returns_near_max(self, seeded: Connection) -> None:
        # P99 on a small dataset should be near the maximum value
        # ctrl max = 30, treat max = 40
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_p99_pv",
            computation_type=ComputationType.PERCENTILE,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
            percentile_value=99.0,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        ctrl_value = _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID)
        treat_value = _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID)
        assert float(ctrl_value) == pytest.approx(30.0, abs=3)
        assert float(treat_value) == pytest.approx(40.0, abs=5)


class TestEventLevelRate:
    """EVENT RATE — numerator / nullIf(denominator, 0)."""

    async def test_rate_by_count(self, seeded: Connection) -> None:
        # count(purchase) / count(page_view): ctrl = 2/5 = 0.4, treat = 4/5 = 0.8
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_rate_cnt",
            computation_type=ComputationType.RATE,
            event_id=EVENT_TYPE_PURCHASE,
            denominator_event_id=EVENT_TYPE_PAGE_VIEW,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert float(_extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID)) == pytest.approx(0.4)
        assert float(_extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID)) == pytest.approx(0.8)

    async def test_rate_by_field_sum(self, seeded: Connection) -> None:
        # sum(purchase.amount) / sum(page_view.amount):
        #   ctrl = 300/100 = 3.0, treat = 750/90 ≈ 8.333
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="evt_rate_fld",
            computation_type=ComputationType.RATE,
            event_id=EVENT_TYPE_PURCHASE,
            event_field_key="amount",
            denominator_event_id=EVENT_TYPE_PAGE_VIEW,
            denominator_event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        ctrl_value = _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID)
        treat_value = _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID)
        assert float(ctrl_value) == pytest.approx(3.0)
        assert float(treat_value) == pytest.approx(750 / 90, rel=1e-3)

    async def test_rate_zero_denominator_returns_none(self, clickhouse_conn: Connection) -> None:
        """When denominator count = 0, nullIf(0,0) → NULL → Decimal(None)."""
        decision_id = uuid7()
        lone_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, lone_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(EVENT_TYPE_PURCHASE, decision_id, lone_subject_id, amount=42),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric = _make_metric(
            key="rate_zero_den",
            computation_type=ComputationType.RATE,
            event_id=EVENT_TYPE_PURCHASE,
            denominator_event_id=EVENT_TYPE_PAGE_VIEW,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) is None


# ── Subject-level metrics ────────────────────────────────────────────────


class TestSubjectLevelAggregations:
    """SUBJECT-level two-phase aggregation: per-subject → final."""

    async def test_count(self, seeded: Connection) -> None:
        # Subjects with ≥1 purchase: ctrl = 1 (user_1), treat = 2 (user_3, user_4)
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="subj_count_pch",
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PURCHASE,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(1)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(2)

    async def test_sum(self, seeded: Connection) -> None:
        # Per-subject sums of page_view.amount:
        #   ctrl: user_1=60, user_2=40 → 100
        #   treat: user_3=50, user_4=40 → 90
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="subj_sum_pv",
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(100)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(90)

    async def test_avg(self, seeded: Connection) -> None:
        # avg of per-subject sums: ctrl = avg(60,40) = 50, treat = avg(50,40) = 45
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="subj_avg_pv",
            computation_type=ComputationType.AVG,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert float(_extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID)) == pytest.approx(50.0)
        assert float(_extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID)) == pytest.approx(45.0)

    async def test_min(self, seeded: Connection) -> None:
        # min of per-subject sums: ctrl = min(60,40) = 40, treat = min(50,40) = 40
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="subj_min_pv",
            computation_type=ComputationType.MIN,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(40)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(40)

    async def test_max(self, seeded: Connection) -> None:
        # max of per-subject sums: ctrl = max(60,40) = 60, treat = max(50,40) = 50
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="subj_max_pv",
            computation_type=ComputationType.MAX,
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(60)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(50)


# ── Multi-metric / mixed aggregation ─────────────────────────────────────


class TestMultiMetricBatch:
    """Multiple metrics of different types computed in a single call."""

    async def test_mixed_event_and_subject(self, seeded: Connection) -> None:
        computer = ClickHouseMetricComputer(seeded)
        metric_event = _make_metric(key="mix_evt", event_id=EVENT_TYPE_PAGE_VIEW)
        metric_subject = _make_metric(
            key="mix_subj",
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PURCHASE,
        )

        result = await computer.compute_for_period(
            [metric_event, metric_subject],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric_event, variant_id=CONTROL_VARIANT_ID) == Decimal(5)
        assert _extract_metric_value(result, metric_event, variant_id=TREATMENT_VARIANT_ID) == Decimal(5)
        assert _extract_metric_value(result, metric_subject, variant_id=CONTROL_VARIANT_ID) == Decimal(1)
        assert _extract_metric_value(result, metric_subject, variant_id=TREATMENT_VARIANT_ID) == Decimal(2)

    async def test_five_event_metrics_one_call(self, seeded: Connection) -> None:
        computer = ClickHouseMetricComputer(seeded)
        metric_count = _make_metric(key="batch_count", event_id=EVENT_TYPE_PAGE_VIEW)
        metric_sum = _make_metric(
            key="batch_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )
        metric_avg = _make_metric(
            key="batch_avg",
            computation_type=ComputationType.AVG,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )
        metric_min = _make_metric(
            key="batch_min",
            computation_type=ComputationType.MIN,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )
        metric_max = _make_metric(
            key="batch_max",
            computation_type=ComputationType.MAX,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric_count, metric_sum, metric_avg, metric_min, metric_max],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric_count, variant_id=CONTROL_VARIANT_ID) == Decimal(5)
        assert _extract_metric_value(result, metric_sum, variant_id=CONTROL_VARIANT_ID) == Decimal(100)
        assert float(_extract_metric_value(result, metric_avg, variant_id=CONTROL_VARIANT_ID)) == pytest.approx(20.0)
        assert _extract_metric_value(result, metric_min, variant_id=CONTROL_VARIANT_ID) == Decimal(10)
        assert _extract_metric_value(result, metric_max, variant_id=CONTROL_VARIANT_ID) == Decimal(30)


# ── Aggregated (group_by_variant=False) ──────────────────────────────────


class TestAggregatedNoVariant:
    """All variants merged into a single AGGREGATED_VARIANT_KEY bucket."""

    async def test_event_count_aggregated(self, seeded: Connection) -> None:
        # Total page_views across variants: 3+2+4+1 = 10
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(key="agg_evt_cnt", event_id=EVENT_TYPE_PAGE_VIEW)

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
            group_by_variant=False,
        )

        assert _extract_metric_value(result, metric) == Decimal(10)

    async def test_subject_count_aggregated(self, seeded: Connection) -> None:
        # All 4 subjects had ≥1 page_view
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="agg_subj_cnt",
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PAGE_VIEW,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
            group_by_variant=False,
        )

        assert _extract_metric_value(result, metric) == Decimal(4)

    async def test_event_sum_aggregated(self, seeded: Connection) -> None:
        # Total page_view amount: 100 + 90 = 190
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="agg_evt_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
            group_by_variant=False,
        )

        assert _extract_metric_value(result, metric) == Decimal(190)


# ── require_events_ids filter ────────────────────────────────────────────


class TestRequireEventsFilter:
    """Metrics gated by require_events_ids (eligibility filter)."""

    async def test_single_require_event(self, seeded: Connection) -> None:
        # COUNT(page_view) require={signup}: only user_3 has signup
        #   ctrl = 0, treat = 4
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="req_single",
            event_id=EVENT_TYPE_PAGE_VIEW,
            require_events_ids={EVENT_TYPE_SIGNUP},
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(0)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(4)

    async def test_multiple_require_events(self, seeded: Connection) -> None:
        # COUNT(page_view) require={purchase AND signup}: only user_3 has both
        #   ctrl = 0, treat = 4
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(
            key="req_multi",
            event_id=EVENT_TYPE_PAGE_VIEW,
            require_events_ids={EVENT_TYPE_PURCHASE, EVENT_TYPE_SIGNUP},
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(0)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(4)


# ── Edge cases ───────────────────────────────────────────────────────────


class TestEdgeCases:
    """Boundary conditions and degenerate inputs."""

    async def test_empty_database(self, clickhouse_conn: Connection) -> None:
        """No data at all → empty result dict."""
        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric = _make_metric(key="nodata_cnt")

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        experiment_key = str(EXPERIMENT_ID)
        assert experiment_key not in result or not result[experiment_key]

    async def test_time_window_outside_data(self, seeded: Connection) -> None:
        """Events exist but outside the query time window → all counts = 0."""
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(key="empty_window")

        result = await computer.compute_for_period(
            [metric],
            datetime(2025, 3, 1, tzinfo=UTC),
            datetime(2025, 4, 1, tzinfo=UTC),
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(0)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(0)

    async def test_subject_with_no_matching_events(self, clickhouse_conn: Connection) -> None:
        """Subject has a decision but zero events of the queried type.

        SUBJECT COUNT should be 0 (not 1): the subject did not trigger the event.
        """
        decision_id = uuid7()
        ghost_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, ghost_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric = _make_metric(
            key="ghost_subj",
            aggregation_unit=AggregationUnit.SUBJECT,
            event_id=EVENT_TYPE_PAGE_VIEW,
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(0)

    async def test_zero_amount_included_in_aggregations(self, clickhouse_conn: Connection) -> None:
        """Events with amount=0 should be counted/summed correctly.

        SUM should stay 0, COUNT should be 1.
        """
        decision_id = uuid7()
        zero_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, zero_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, zero_subject_id, amount=0),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric_count = _make_metric(key="zero_cnt", event_id=EVENT_TYPE_PAGE_VIEW)
        metric_sum = _make_metric(
            key="zero_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric_count, metric_sum],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric_count, variant_id=CONTROL_VARIANT_ID) == Decimal(1)
        assert _extract_metric_value(result, metric_sum, variant_id=CONTROL_VARIANT_ID) == Decimal(0)

    async def test_single_subject_single_event(self, clickhouse_conn: Connection) -> None:
        """Minimal dataset: 1 decision, 1 event occurrence."""
        decision_id = uuid7()
        solo_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, solo_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, solo_subject_id, amount=77),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric = _make_metric(
            key="solo_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(77)

    async def test_duplicate_events_all_counted(self, clickhouse_conn: Connection) -> None:
        """Multiple events for same decision/subject should all be counted."""
        decision_id = uuid7()
        dup_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, dup_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, dup_subject_id, amount=10),
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, dup_subject_id, amount=10),
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, dup_subject_id, amount=10),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric = _make_metric(key="dup_cnt", event_id=EVENT_TYPE_PAGE_VIEW)

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(3)

    async def test_events_at_boundary_timestamps(self, clickhouse_conn: Connection) -> None:
        """Time window is [start, end) per TASK.md 5.2.

        start is inclusive, end is exclusive.
        """
        decision_id = uuid7()
        boundary_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, boundary_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(
                    EVENT_TYPE_PAGE_VIEW,
                    decision_id,
                    boundary_subject_id,
                    amount=1,
                    timestamp="2025-01-01 00:00:00.000",
                ),
                _occurrence_row(
                    EVENT_TYPE_PAGE_VIEW,
                    decision_id,
                    boundary_subject_id,
                    amount=2,
                    timestamp="2025-01-31 23:59:59.000",
                ),
                _occurrence_row(
                    EVENT_TYPE_PAGE_VIEW,
                    decision_id,
                    boundary_subject_id,
                    amount=99,
                    timestamp="2025-02-01 00:00:00.000",
                ),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric_count = _make_metric(key="boundary_cnt", event_id=EVENT_TYPE_PAGE_VIEW)
        metric_sum = _make_metric(
            key="boundary_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric_count, metric_sum],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric_count, variant_id=CONTROL_VARIANT_ID) == Decimal(2)
        assert _extract_metric_value(result, metric_sum, variant_id=CONTROL_VARIANT_ID) == Decimal(3)

    async def test_missing_metadata_field_treated_as_zero(self, clickhouse_conn: Connection) -> None:
        """Events without the ``amount`` key in metadata → SUM treats as 0."""
        decision_id = uuid7()
        no_meta_subject_id = uuid7()
        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id, no_meta_subject_id, EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, no_meta_subject_id, amount=50),
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id, no_meta_subject_id),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric_count = _make_metric(key="meta_cnt", event_id=EVENT_TYPE_PAGE_VIEW)
        metric_sum = _make_metric(
            key="meta_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric_count, metric_sum],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric_count, variant_id=CONTROL_VARIANT_ID) == Decimal(2)
        sum_value = _extract_metric_value(result, metric_sum, variant_id=CONTROL_VARIANT_ID)
        assert float(sum_value) == pytest.approx(50.0, abs=1)

    async def test_experiment_isolation(self, clickhouse_conn: Connection) -> None:
        """Metrics for experiment A must not include events from experiment B."""
        decision_id_a = uuid7()
        decision_id_b = uuid7()
        subject_id_a = uuid7()
        subject_id_b = uuid7()

        await _insert_decisions(
            clickhouse_conn,
            [
                _decision_row(decision_id_a, subject_id_a, EXPERIMENT_ID, CONTROL_VARIANT_ID),
                _decision_row(decision_id_b, subject_id_b, ANOTHER_EXPERIMENT_ID, CONTROL_VARIANT_ID),
            ],
        )
        await _insert_occurrences(
            clickhouse_conn,
            [
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id_a, subject_id_a, amount=10),
                _occurrence_row(EVENT_TYPE_PAGE_VIEW, decision_id_b, subject_id_b, amount=999),
            ],
        )

        computer = ClickHouseMetricComputer(clickhouse_conn)
        metric = _make_metric(
            key="isolation_sum",
            computation_type=ComputationType.SUM,
            event_id=EVENT_TYPE_PAGE_VIEW,
            event_field_key="amount",
        )

        result = await computer.compute_for_period(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(10)


# ── compute_for_guardrail entry point ────────────────────────────────────


class TestComputeForGuardrail:
    """compute_for_guardrail delegates to the same pipeline as compute_for_period."""

    async def test_guardrail_returns_same_as_period(self, seeded: Connection) -> None:
        computer = ClickHouseMetricComputer(seeded)
        metric = _make_metric(key="guard_cnt", event_id=EVENT_TYPE_PURCHASE)

        result = await computer.compute_for_guardrail(
            [metric],
            WINDOW_START,
            WINDOW_END,
            experiment_id=EXPERIMENT_ID,
        )

        assert _extract_metric_value(result, metric, variant_id=CONTROL_VARIANT_ID) == Decimal(2)
        assert _extract_metric_value(result, metric, variant_id=TREATMENT_VARIANT_ID) == Decimal(4)
