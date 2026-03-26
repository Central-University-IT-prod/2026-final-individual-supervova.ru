from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.event.update_event.dto import UpdateEventInput
from src.application.commands.event.update_event.handler import UpdateEventUsecase
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_event, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestUpdateEvent:
    async def test_update_name(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        await seed_event(uow, key="update_name_event", name="Original Name")

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(name="Updated Name")

        result = await usecase.execute(UserId(admin_id), "update_name_event", dto)

        assert result.name == "Updated Name"
        assert result.key == "update_name_event"

    async def test_update_description(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        await seed_event(uow, key="update_desc_event", name="Event")

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(description="New description")

        result = await usecase.execute(UserId(admin_id), "update_desc_event", dto)

        assert result.description == "New description"

    async def test_archive_event(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        await seed_event(uow, key="archive_event", name="Archivable")

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(is_archived=True)

        result = await usecase.execute(UserId(admin_id), "archive_event", dto)

        assert result.is_archived is True

    async def test_nonexistent_key_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(name="Ghost")

        with pytest.raises(EventTypeNotFoundError):
            await usecase.execute(UserId(admin_id), "nonexistent_key", dto)

    async def test_viewer_cannot_update_event(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)
        await seed_event(uow, key="viewer_event", name="Viewer Event")

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(name="Hacked")

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), "viewer_event", dto)
