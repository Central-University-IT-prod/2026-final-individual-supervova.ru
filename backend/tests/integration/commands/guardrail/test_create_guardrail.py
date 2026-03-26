from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

import pytest

from src.application.commands.guardrail.create_guardrail.dto import CreateGuardrailInput
from src.application.commands.guardrail.create_guardrail.handler import CreateGuardrailUsecase
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_event, seed_metric, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestCreateGuardrail:
    async def test_creates_guardrail(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="guardrail_event", name="Guardrail Event")
        metric = await seed_metric(uow, event_id=event.id, key="guardrail_metric")

        usecase = CreateGuardrailUsecase(uow=uow)
        dto = CreateGuardrailInput(
            metric_id=metric.id,
            threshold=Decimal("50.0"),
            observation_window_seconds=86400,
            action=GuardrailAction.PAUSE,
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.metric_id == metric.id
        assert result.threshold == Decimal("50.0")
        assert result.observation_window_seconds == 86400
        assert result.action == GuardrailAction.PAUSE

    async def test_nonexistent_metric_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        from uuid6 import uuid7

        usecase = CreateGuardrailUsecase(uow=uow)
        dto = CreateGuardrailInput(
            metric_id=uuid7(),
            threshold=Decimal("10.0"),
            observation_window_seconds=3600,
            action=GuardrailAction.PAUSE,
        )

        from src.domain.metric.exceptions import MetricNotFoundError

        with pytest.raises(MetricNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_invalid_observation_window_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="invalid_window_event", name="Invalid Window")
        metric = await seed_metric(uow, event_id=event.id, key="invalid_window_metric")

        usecase = CreateGuardrailUsecase(uow=uow)
        dto = CreateGuardrailInput(
            metric_id=metric.id,
            threshold=Decimal("10.0"),
            observation_window_seconds=-1,
            action=GuardrailAction.PAUSE,
        )

        with pytest.raises(Exception):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_create_guardrail(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        await seed_admin(uow)
        event = await seed_event(uow, key="viewer_guard_event", name="Viewer Guard Event")
        metric = await seed_metric(uow, event_id=event.id, key="viewer_guard_metric")

        usecase = CreateGuardrailUsecase(uow=uow)
        dto = CreateGuardrailInput(
            metric_id=metric.id,
            threshold=Decimal("10.0"),
            observation_window_seconds=3600,
            action=GuardrailAction.PAUSE,
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
