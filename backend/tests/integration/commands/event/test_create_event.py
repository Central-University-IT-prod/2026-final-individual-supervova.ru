from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from src.application.commands.event.create_event.dto import CreateEventInput
from src.application.commands.event.create_event.handler import CreateEventUsecase
from src.domain.event.exceptions import EventKeyAlreadyExistsError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestCreateEvent:
    async def test_creates_event(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="page_view", name="Page View", description="Tracks page views")

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.key == "page_view"
        assert result.name == "Page View"
        assert result.description == "Tracks page views"
        assert result.is_archived is False

    async def test_creates_event_without_description(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="click_event", name="Click Event")

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.key == "click_event"
        assert result.description is None

    async def test_duplicate_key_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="duplicate_event", name="First")
        await usecase.execute(UserId(admin_id), dto)

        dto_dup = CreateEventInput(key="duplicate_event", name="Second")

        with pytest.raises(EventKeyAlreadyExistsError):
            await usecase.execute(UserId(admin_id), dto_dup)

    async def test_viewer_cannot_create_event(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)

        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="forbidden_event", name="Forbidden")

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)
