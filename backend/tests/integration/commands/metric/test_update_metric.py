from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.metric.update_metric.dto import UpdateMetricInput
from src.application.commands.metric.update_metric.handler import UpdateMetricUsecase
from src.domain.metric.exceptions import MetricNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_event, seed_metric, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestUpdateMetric:
    async def test_update_name(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="update_metric_event", name="Update Metric Event")
        await seed_metric(uow, event_id=event.id, key="updatable_metric", name="Original Name")

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="Updated Metric Name")

        result = await usecase.execute(UserId(admin_id), "updatable_metric", dto)

        assert result.name == "Updated Metric Name"

    async def test_update_description(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="desc_metric_event", name="Desc Event")
        await seed_metric(uow, event_id=event.id, key="desc_metric", name="Desc Metric")

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(description="New metric description")

        result = await usecase.execute(UserId(admin_id), "desc_metric", dto)

        assert result.description == "New metric description"

    async def test_nonexistent_key_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="Ghost")

        with pytest.raises(MetricNotFoundError):
            await usecase.execute(UserId(admin_id), "nonexistent_metric_key", dto)

    async def test_viewer_cannot_update_metric(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        await seed_admin(uow)
        event = await seed_event(uow, key="viewer_upd_event", name="Viewer Upd Event")
        await seed_metric(uow, event_id=event.id, key="viewer_upd_metric", name="Viewer Metric")

        usecase = UpdateMetricUsecase(uow=uow)
        dto = UpdateMetricInput(name="Hacked")

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), "viewer_upd_metric", dto)
