from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from dirty_equals import IsNow

from src.application.commands.event.update_event.dto import (
    UpdateEventInput,
    UpdateEventOutput,
)
from src.application.commands.event.update_event.handler import UpdateEventUsecase
from src.domain.common.value_objects.unset import UNSET
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from tests.unit.application.fixtures import (
    make_admin_user,
    make_event,
    mock_uow_with_events,
)

pytestmark = pytest.mark.asyncio


class TestUpdateEventUsecase:
    async def test_success_full_update(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        event = make_event(
            key="my_event",
            name="Old Name",
            description="Old desc",
            is_archived=False,
        )
        uow.events.get_by_key = AsyncMock(return_value=event)
        uow.events.save = AsyncMock(return_value=event)

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(
            name="New Name",
            description="New desc",
            is_archived=True,
        )
        result = await usecase.execute(admin.id, key="my_event", dto=dto)

        assert isinstance(result, UpdateEventOutput)
        assert result.key == "my_event"
        assert result.name == "New Name"
        assert result.description == "New desc"
        assert result.is_archived is True
        assert result.updated_at == IsNow(tz=UTC)
        assert event.name == "New Name"
        assert event.description == "New desc"
        assert event.is_archived is True
        uow.events.get_by_key.assert_called_once_with("my_event")
        uow.events.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_success_partial_update_unset_fields(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        event = make_event(
            key="my_event",
            name="Keep Name",
            description="Keep desc",
        )
        uow.events.get_by_key = AsyncMock(return_value=event)
        uow.events.save = AsyncMock(return_value=event)

        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(
            name=UNSET,
            description=UNSET,
            is_archived=UNSET,
        )
        result = await usecase.execute(admin.id, key="my_event", dto=dto)

        assert isinstance(result, UpdateEventOutput)
        assert event.name == "Keep Name"
        assert event.description == "Keep desc"
        uow.events.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_event_not_found_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.events.get_by_key = AsyncMock(return_value=None)
        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(name="X")
        with pytest.raises(
            EventTypeNotFoundError,
            match="Event type with key 'missing' not found",
        ):
            await usecase.execute(admin.id, key="missing", dto=dto)
        uow.events.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_no_permission_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow_with_events()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles
        uow.users.ensure_permission = AsyncMock(side_effect=NotEnoughPermissionError("no permission"))
        usecase = UpdateEventUsecase(uow=uow)
        dto = UpdateEventInput(name="X")
        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(admin.id, key="my_event", dto=dto)
        uow.events.get_by_key.assert_not_called()
        uow.events.save.assert_not_called()
        uow.commit.assert_not_called()
