from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from dirty_equals import IsNow
from uuid6 import uuid7

from src.application.commands.metric.create_metric.dto import (
    CreateMetricInput,
    CreateMetricOutput,
)
from src.application.commands.metric.create_metric.handler import CreateMetricUsecase
from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.domain.common.value_objects.value_type import ValueType
from src.domain.event.entities import EventParamSpec
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.metric.exceptions import InvalidMetricDataError
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from tests.unit.application.fixtures import (
    make_admin_user,
    make_event,
    mock_event_validator_on_uow,
    mock_uow_with_metrics,
)

pytestmark = pytest.mark.asyncio


class TestCreateMetricUsecase:
    async def test_success_count_metric(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        event_id = uuid7()

        def save_assign_id(metric: object) -> object:
            metric.id = MetricId(uuid7())
            return metric

        uow.metrics.save = AsyncMock(side_effect=save_assign_id)
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="page_views",
            name="Page Views",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_id,
            ),
            description="Counts page views",
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateMetricOutput)
        assert result.key == "page_views"
        assert result.name == "Page Views"
        assert result.computation_type == ComputationType.COUNT
        assert result.aggregation_unit == AggregationUnit.EVENT
        assert result.computation_settings.event_id == event_id
        assert result.computation_settings.denominator_event_id is None
        assert result.computation_settings.require_events_ids == ()
        assert result.description == "Counts page views"
        assert result.computation_settings.percentile_value is None
        assert result.created_at == IsNow(tz=UTC)
        assert result.updated_at == IsNow(tz=UTC)
        uow.metrics.save.assert_called_once()
        uow.commit.assert_called_once()
        uow.events.validate.assert_awaited_once()

    async def test_success_rate_metric_with_denominator(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        event_id = uuid7()
        denominator_event_id = uuid7()

        def save_assign_id(metric: object) -> object:
            metric.id = MetricId(uuid7())
            return metric

        uow.metrics.save = AsyncMock(side_effect=save_assign_id)
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="conversion_rate",
            name="Conversion Rate",
            computation_type=ComputationType.RATE,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_id,
                denominator_event_id=denominator_event_id,
            ),
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateMetricOutput)
        assert result.computation_type == ComputationType.RATE
        assert result.computation_settings.event_id == event_id
        assert result.computation_settings.denominator_event_id == denominator_event_id

        call_args = uow.events.validate.call_args
        passed_ids = call_args[0][0]
        passed_uuids = {eid.value for eid in passed_ids}
        assert event_id in passed_uuids
        assert denominator_event_id in passed_uuids

    async def test_success_with_require_events_ids(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        event_id = uuid7()
        req_id_1 = uuid7()
        req_id_2 = uuid7()

        def save_assign_id(metric: object) -> object:
            metric.id = MetricId(uuid7())
            return metric

        uow.metrics.save = AsyncMock(side_effect=save_assign_id)
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="metric_with_reqs",
            name="Metric With Reqs",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_id,
                require_events_ids=(req_id_1, req_id_2),
            ),
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateMetricOutput)

        call_args = uow.events.validate.call_args
        passed_ids = call_args[0][0]
        passed_uuids = {eid.value for eid in passed_ids}
        assert event_id in passed_uuids
        assert req_id_1 in passed_uuids
        assert req_id_2 in passed_uuids

    async def test_event_not_found_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        missing_event_id = uuid7()
        not_found_eid = EventTypeId(missing_event_id)

        mock_event_validator_on_uow(
            uow,
            ok=False,
            not_found_ids=(not_found_eid,),
        )

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_metric",
            name="Bad Metric",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=missing_event_id,
            ),
        )

        with pytest.raises(EventTypeNotFoundError, match="do not exist or are archived"):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_archived_event_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        archived_event_id = uuid7()
        archived_eid = EventTypeId(archived_event_id)

        mock_event_validator_on_uow(
            uow,
            ok=False,
            archived_ids=(archived_eid,),
        )

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="archived_metric",
            name="Archived Metric",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=archived_event_id,
            ),
        )

        with pytest.raises(EventTypeNotFoundError, match="do not exist or are archived"):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_mixed_not_found_and_archived_events_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        event_id = uuid7()
        req_missing = uuid7()
        denominator_archived = uuid7()

        not_found_eid = EventTypeId(req_missing)
        archived_eid = EventTypeId(denominator_archived)

        mock_event_validator_on_uow(
            uow,
            ok=False,
            ok_ids=(EventTypeId(event_id),),
            archived_ids=(archived_eid,),
            not_found_ids=(not_found_eid,),
        )

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="mixed_bad_metric",
            name="Mixed Bad Metric",
            computation_type=ComputationType.RATE,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_id,
                denominator_event_id=denominator_archived,
                require_events_ids=(req_missing,),
            ),
        )

        with pytest.raises(EventTypeNotFoundError) as exc_info:
            await usecase.execute(admin.id, dto)

        assert exc_info.value.check_result is not None
        assert exc_info.value.check_result.not_found_ids == (not_found_eid,)
        assert exc_info.value.check_result.archived_ids == (archived_eid,)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_key_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="X",
            name="Valid Name",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="Metric key"):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_name_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="valid_key",
            name="AB",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="Metric name"):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_rate_without_denominator_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_rate",
            name="Bad Rate",
            computation_type=ComputationType.RATE,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
                denominator_event_id=None,
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="denominator_event_id"):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_percentile_without_value_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_percentile",
            name="Bad Percentile",
            computation_type=ComputationType.PERCENTILE,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
                percentile_value=None,
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="percentile_value"):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_no_permission_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.users.ensure_permission = AsyncMock(side_effect=NotEnoughPermissionError("no permission"))
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="any_metric",
            name="Any Metric",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
            ),
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(admin.id, dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_sum_metric_requires_event_field_key(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_sum",
            name="Bad Sum",
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
                event_field_key=None,
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="event_field_key is required"):
            await usecase.execute(admin.id, dto)

    async def test_sum_metric_with_valid_decimal_field(self) -> None:
        admin = make_admin_user()
        event_type_id = EventTypeId(uuid7())
        event = make_event(
            key="purchase",
            event_id=event_type_id,
            required_params=[
                EventParamSpec(name="amount", value_type=ValueType.DECIMAL),
            ],
        )

        uow = mock_uow_with_metrics()
        uow.events.get_by_id = AsyncMock(return_value=event)
        mock_event_validator_on_uow(uow, ok=True)

        def save_assign_id(metric: object) -> object:
            metric.id = MetricId(uuid7())
            return metric

        uow.metrics.save = AsyncMock(side_effect=save_assign_id)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="total_revenue",
            name="Total Revenue",
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_type_id.value,
                event_field_key="amount",
            ),
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateMetricOutput)
        assert result.computation_settings.event_field_key == "amount"

    async def test_field_key_non_numeric_type_raises(self) -> None:
        admin = make_admin_user()
        event_type_id = EventTypeId(uuid7())
        event = make_event(
            key="page_view",
            event_id=event_type_id,
            required_params=[
                EventParamSpec(name="page_url", value_type=ValueType.STRING),
            ],
        )

        uow = mock_uow_with_metrics()
        uow.events.get_by_id = AsyncMock(return_value=event)
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_sum_str",
            name="Bad Sum String",
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_type_id.value,
                event_field_key="page_url",
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="non-numeric param"):
            await usecase.execute(admin.id, dto)

    async def test_field_key_not_in_required_params_raises(self) -> None:
        admin = make_admin_user()
        event_type_id = EventTypeId(uuid7())
        event = make_event(
            key="click",
            event_id=event_type_id,
            required_params=[
                EventParamSpec(name="button_id", value_type=ValueType.STRING),
            ],
        )

        uow = mock_uow_with_metrics()
        uow.events.get_by_id = AsyncMock(return_value=event)
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_sum_missing",
            name="Bad Sum Missing",
            computation_type=ComputationType.SUM,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(
                event_id=event_type_id.value,
                event_field_key="nonexistent_field",
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="does not exist"):
            await usecase.execute(admin.id, dto)

    async def test_percentile_with_subject_aggregation_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        mock_event_validator_on_uow(uow, ok=True)

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="bad_percentile_subj",
            name="Bad Percentile Subject",
            computation_type=ComputationType.PERCENTILE,
            aggregation_unit=AggregationUnit.SUBJECT,
            computation_settings=EventComputationSettingsDto(
                event_id=uuid7(),
                percentile_value=50.0,
                event_field_key="latency",
            ),
        )

        with pytest.raises(InvalidMetricDataError, match="PERCENTILE computation type is not allowed"):
            await usecase.execute(admin.id, dto)
