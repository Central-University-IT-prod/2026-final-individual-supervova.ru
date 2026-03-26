from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from dirty_equals import IsNow

from src.application.commands.metric.update_metric.dto import (
    UpdateMetricInput,
    UpdateMetricOutput,
)
from src.application.commands.metric.update_metric.handler import UpdateMetricUsecase
from src.domain.common.value_objects.unset import UNSET
from src.domain.metric.exceptions import InvalidMetricDataError, MetricNotFoundError
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from tests.unit.application.fixtures import (
    make_admin_user,
    make_metric,
    mock_uow_with_metrics,
)

pytestmark = pytest.mark.asyncio


class TestUpdateMetricUsecase:
    async def test_success_update_name_and_description(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        metric = make_metric(
            key="my_metric",
            name="Old Name",
            description="Old desc",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
        )
        uow.metrics.get_by_key = AsyncMock(return_value=metric)
        uow.metrics.save = AsyncMock(return_value=metric)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(
            name="New Name",
            description="New desc",
        )

        result = await usecase.execute(admin.id, key="my_metric", dto=dto)

        assert isinstance(result, UpdateMetricOutput)
        assert result.key == "my_metric"
        assert result.name == "New Name"
        assert result.description == "New desc"
        assert result.computation_type == ComputationType.COUNT
        assert result.aggregation_unit == AggregationUnit.EVENT
        assert result.updated_at == IsNow(tz=UTC)
        assert metric.name == "New Name"
        assert metric.description == "New desc"
        uow.metrics.get_by_key.assert_called_once_with("my_metric")
        uow.metrics.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_success_partial_update_name_only(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        metric = make_metric(
            key="my_metric",
            name="Old Name",
            description="Keep this",
        )
        uow.metrics.get_by_key = AsyncMock(return_value=metric)
        uow.metrics.save = AsyncMock(return_value=metric)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="Updated Name", description=UNSET)

        result = await usecase.execute(admin.id, key="my_metric", dto=dto)

        assert result.name == "Updated Name"
        assert result.description == "Keep this"

    async def test_success_partial_update_description_only(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        metric = make_metric(
            key="my_metric",
            name="Keep Name",
            description="Old desc",
        )
        uow.metrics.get_by_key = AsyncMock(return_value=metric)
        uow.metrics.save = AsyncMock(return_value=metric)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name=UNSET, description="New desc")

        result = await usecase.execute(admin.id, key="my_metric", dto=dto)

        assert result.name == "Keep Name"
        assert result.description == "New desc"

    async def test_success_unset_all_fields(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        metric = make_metric(
            key="my_metric",
            name="Keep Name",
            description="Keep desc",
        )
        uow.metrics.get_by_key = AsyncMock(return_value=metric)
        uow.metrics.save = AsyncMock(return_value=metric)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name=UNSET, description=UNSET)

        result = await usecase.execute(admin.id, key="my_metric", dto=dto)

        assert result.name == "Keep Name"
        assert result.description == "Keep desc"
        uow.metrics.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_metric_not_found_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.metrics.get_by_key = AsyncMock(return_value=None)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="New Name")

        with pytest.raises(MetricNotFoundError, match="Metric with key 'missing' not found"):
            await usecase.execute(admin.id, key="missing", dto=dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_name_too_short_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        metric = make_metric(key="my_metric", name="Old Name")
        uow.metrics.get_by_key = AsyncMock(return_value=metric)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="AB")

        with pytest.raises(InvalidMetricDataError, match="Metric name"):
            await usecase.execute(admin.id, key="my_metric", dto=dto)

        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_no_permission_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_metrics()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.users.ensure_permission = AsyncMock(side_effect=NotEnoughPermissionError("no permission"))

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="X")

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(admin.id, key="my_metric", dto=dto)

        uow.metrics.get_by_key.assert_not_called()
        uow.metrics.save.assert_not_called()
        uow.commit.assert_not_called()
