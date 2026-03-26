from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from uuid6 import uuid7

from src.application.commands.guardrail.archive_guardrail.dto import ArchiveGuardrailInput
from src.application.commands.guardrail.archive_guardrail.handler import ArchiveGuardrailUsecase
from src.domain.guardrail.exceptions import GuardrailNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_event, seed_guardrail, seed_metric, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestArchiveGuardrail:
    async def test_archives_guardrail(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="archive_event", name="Archive Event")
        metric = await seed_metric(uow, event_id=event.id, key="archive_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=guardrail.id)

        await usecase.execute(UserId(admin_id), dto)

        from sqlalchemy import select

        from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel

        async with uow as u:
            result = await u.session.scalar(
                select(GuardrailModel).where(GuardrailModel.id == guardrail.id)
            )
            assert result is not None
            assert result.is_archived is True

    async def test_already_archived_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        event = await seed_event(uow, key="already_archived_event", name="Already Archived")
        metric = await seed_metric(uow, event_id=event.id, key="already_archived_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=guardrail.id)
        await usecase.execute(UserId(admin_id), dto)

        with pytest.raises(GuardrailNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_nonexistent_guardrail_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=uuid7())

        with pytest.raises(GuardrailNotFoundError):
            await usecase.execute(UserId(admin_id), dto)

    async def test_viewer_cannot_archive(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        await seed_admin(uow)
        event = await seed_event(uow, key="viewer_archive_event", name="Viewer Archive")
        metric = await seed_metric(uow, event_id=event.id, key="viewer_archive_metric")
        guardrail = await seed_guardrail(uow, metric_id=metric.id)

        usecase = ArchiveGuardrailUsecase(uow=uow)
        dto = ArchiveGuardrailInput(guardrail_id=guardrail.id)

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
