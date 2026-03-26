from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.domain.event.value_objects.event_type_check_result import EventTypeCheckResult
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.entities import Metric
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.metric.value_objects.event_computation_settings import EventComputationSettings
from src.domain.metric.value_objects.metric_id import MetricId
from tests.unit.application.fixtures.user_fixtures import mock_uow


def make_metric(
    *,
    key: str = "test_metric",
    name: str = "Test Metric",
    computation_type: ComputationType = ComputationType.COUNT,
    aggregation_unit: AggregationUnit = AggregationUnit.EVENT,
    event_id: EventTypeId | None = None,
    denominator_event_id: EventTypeId | None = None,
    require_events_ids: set[EventTypeId] | None = None,
    description: str | None = "Test metric description",
    percentile_value: float | None = None,
    event_field_key: str | None = None,
    denominator_event_field_key: str | None = None,
    metric_id: MetricId | None = None,
) -> Metric:
    return Metric(
        id=metric_id or MetricId(uuid7()),
        key=key,
        name=name,
        computation_type=computation_type,
        aggregation_unit=aggregation_unit,
        description=description,
        computation_settings=EventComputationSettings(
            event_id=event_id or EventTypeId(uuid7()),
            denominator_event_id=denominator_event_id,
            require_events_ids=require_events_ids or set(),
            percentile_value=percentile_value,
            event_field_key=event_field_key,
            denominator_event_field_key=denominator_event_field_key,
        ),
    )


def mock_uow_with_metrics(uow: MagicMock | None = None) -> MagicMock:
    if uow is None:
        uow = mock_uow()
    uow.metrics = MagicMock()
    uow.metrics.save = AsyncMock()
    uow.metrics.get_by_key = AsyncMock(return_value=None)
    uow.metrics.get_by_id = AsyncMock(return_value=None)
    uow.metrics.get_by_ids = AsyncMock(return_value=[])
    uow.metrics.ensure_exists = AsyncMock(return_value=None)

    uow.events = MagicMock()
    uow.events.validate = AsyncMock(
        return_value=EventTypeCheckResult(ok_ids=(), archived_ids=(), not_found_ids=()),
    )
    uow.events.get_by_id = AsyncMock(return_value=None)

    return uow


def mock_event_validator_on_uow(
    uow: MagicMock,
    *,
    ok: bool = True,
    ok_ids: tuple[EventTypeId, ...] = (),
    archived_ids: tuple[EventTypeId, ...] = (),
    not_found_ids: tuple[EventTypeId, ...] = (),
) -> None:
    if ok:
        result = EventTypeCheckResult(ok_ids=ok_ids, archived_ids=(), not_found_ids=())
    else:
        result = EventTypeCheckResult(ok_ids=ok_ids, archived_ids=archived_ids, not_found_ids=not_found_ids)
    uow.events.validate = AsyncMock(return_value=result)
