from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.application.commands.guardrail.update_guardrail.dto import UpdateGuardrailInput
from src.application.commands.guardrail.update_guardrail.handler import UpdateGuardrailUsecase
from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_event, seed_guardrail, seed_metric, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestUpdateGuardrail:
    async def test_update_threshold(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="upd_guard_event", name="Upd Guard Event")
        metric = await seed_metric(uow, event_id=event.id, key="upd_guard_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        usecase = UpdateGuardrailUsecase(uow=uow)
        dto = UpdateGuardrailInput(
            guardrail_id=guardrail.id,
            threshold=Decimal("200.0"),
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.threshold == Decimal("200.0")

    async def test_update_action(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="upd_action_event", name="Upd Action Event")
        metric = await seed_metric(uow, event_id=event.id, key="upd_action_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        usecase = UpdateGuardrailUsecase(uow=uow)
        dto = UpdateGuardrailInput(
            guardrail_id=guardrail.id,
            action=GuardrailAction.ROLLBACK_TO_CONTROL,
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.action == GuardrailAction.ROLLBACK_TO_CONTROL

    async def test_nonexistent_guardrail_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = UpdateGuardrailUsecase(uow=uow)
        dto = UpdateGuardrailInput(
            guardrail_id=uuid7(),
            threshold=Decimal(999),
        )

        with pytest.raises(GuardrailNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_archived_guardrail_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="archived_guard_event", name="Archived Guard")
        metric = await seed_metric(uow, event_id=event.id, key="archived_guard_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        from sqlalchemy import update

        from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel

        async with uow as u:
            await u.session.execute(
                update(GuardrailModel).where(GuardrailModel.id == guardrail.id).values(is_archived=True)
            )
            await u.commit()

        usecase = UpdateGuardrailUsecase(uow=uow)
        dto = UpdateGuardrailInput(
            guardrail_id=guardrail.id,
            threshold=Decimal(999),
        )

        with pytest.raises(GuardrailNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_update_guardrail(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        await seed_admin(uow)
        event = await seed_event(uow, key="viewer_upd_guard_event", name="Viewer Guard Event")
        metric = await seed_metric(uow, event_id=event.id, key="viewer_upd_guard_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        usecase = UpdateGuardrailUsecase(uow=uow)
        dto = UpdateGuardrailInput(
            guardrail_id=guardrail.id,
            threshold=Decimal(999),
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
