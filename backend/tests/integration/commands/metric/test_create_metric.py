from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.metric.create_metric.dto import CreateMetricInput
from src.application.commands.metric.create_metric.handler import CreateMetricUsecase
from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.metric.exceptions import MetricKeyAlreadyExistsError
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_event, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestCreateMetric:
    async def test_creates_count_event_metric(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="metric_event", name="Metric Event")

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="total_views",
            name="Total Views",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(event_id=event.id),
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.key == "total_views"
        assert result.name == "Total Views"
        assert result.computation_type == ComputationType.COUNT
        assert result.aggregation_unit == AggregationUnit.EVENT
        assert result.computation_settings.event_id == event.id

    async def test_nonexistent_event_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        from uuid6 import uuid7

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="ghost_metric",
            name="Ghost Metric",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(event_id=uuid7()),
        )

        with pytest.raises(EventTypeNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_duplicate_key_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="dup_metric_event", name="Dup Metric Event")

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="dup_metric",
            name="First",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(event_id=event.id),
        )
        await usecase.execute(UserId(admin_id), dto)

        dto_dup = CreateMetricInput(
            key="dup_metric",
            name="Second",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(event_id=event.id),
        )

        with pytest.raises(MetricKeyAlreadyExistsError):
            await usecase.execute(UserId(admin_id), dto_dup)

    async def test_viewer_cannot_create_metric(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        event = await seed_event(uow, key="viewer_metric_event", name="Viewer Event")

        usecase = CreateMetricUsecase(uow=uow)
        dto = CreateMetricInput(
            key="forbidden_metric",
            name="Forbidden",
            computation_type=ComputationType.COUNT,
            aggregation_unit=AggregationUnit.EVENT,
            computation_settings=EventComputationSettingsDto(event_id=event.id),
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
