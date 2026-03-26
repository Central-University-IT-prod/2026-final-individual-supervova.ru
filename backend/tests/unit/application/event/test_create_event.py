from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from dirty_equals import IsNow
from uuid6 import uuid7

from src.application.commands.event.create_event.dto import (
    CreateEventInput,
    CreateEventOutput,
)
from src.application.commands.event.create_event.handler import CreateEventUsecase
from src.domain.event.entities import Event
from src.domain.event.exceptions import InvalidEventTypeDataError
from src.domain.event.value_objects.event_type_id import EventTypeId
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from tests.unit.application.fixtures import (
    make_admin_user,
    mock_uow_with_events,
)

pytestmark = pytest.mark.asyncio


class TestCreateEventUsecase:
    async def test_success(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        def save_assign_id(event: Event) -> Event:
            event.id = EventTypeId(uuid7())
            return event

        uow.events.save = AsyncMock(side_effect=save_assign_id)
        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(
            key="new_event",
            name="New Event",
            description="Desc",
        )

        assert admin.id
        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateEventOutput)
        assert result.key == "new_event"
        assert result.name == "New Event"
        assert result.description == "Desc"
        assert result.is_archived is False
        assert result.created_at == IsNow(tz=UTC)
        assert result.updated_at == IsNow(tz=UTC)
        uow.events.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_invalid_key_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="X", name="Some")
        assert admin.id
        with pytest.raises(InvalidEventTypeDataError, match="key must start"):
            await usecase.execute(admin.id, dto)
        uow.events.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_name_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="valid_key", name="   ")
        assert admin.id
        with pytest.raises(InvalidEventTypeDataError, match="name must not"):
            await usecase.execute(admin.id, dto)
        uow.events.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_no_permission_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.users.ensure_permission = AsyncMock(side_effect=NotEnoughPermissionError("no permission"))
        usecase = CreateEventUsecase(uow=uow)
        dto = CreateEventInput(key="new_event", name="New")
        assert admin.id
        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(admin.id, dto)
        uow.events.save.assert_not_called()
        uow.commit.assert_not_called()
