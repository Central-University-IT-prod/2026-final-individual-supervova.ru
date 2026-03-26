from unittest.mock import AsyncMock

import pytest

from src.application.commands.user.update_user.dto import (
    UpdateUserInput,
    UpdateUserOutput,
)
from src.application.commands.user.update_user.handler import UpdateUserUsecase
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.role import UserRole
from tests.unit.application.fixtures import (
    make_admin_user,
    make_user,
    make_user_id,
    mock_uow,
)

pytestmark = pytest.mark.asyncio


class TestUpdateUserUsecase:
    async def test_success_self_edit(self) -> None:
        target = make_user(
            username="alice",
            full_name="Alice",
        )
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=target)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
            full_name="Alice Updated",
            metadata={"key": "value"},
            username="alice_new",
        )

        result = await usecase.execute(target.id, dto)

        assert isinstance(result, UpdateUserOutput)
        assert result.user_id == target.id
        assert result.full_name == "Alice Updated"
        assert result.username == "alice_new"
        uow.users.save.assert_called_once()
        saved = uow.users.save.call_args[0][0]
        assert saved.full_name == "Alice Updated"
        assert saved.username == "alice_new"
        assert saved.metadata == {"key": "value"}
        uow.commit.assert_called_once()

    async def test_success_admin_edits_other(self) -> None:
        admin = make_admin_user()
        target = make_user(username="bob", full_name="Bob")
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=admin.roles)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
            full_name="Bob Admin Edit",
        )

        result = await usecase.execute(admin.id, dto)

        assert result.full_name == "Bob Admin Edit"
        uow.users.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_success_partial_update_full_name_only(self) -> None:
        target = make_user(full_name="Old Name")
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=target)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
            full_name="New Name",
        )

        result = await usecase.execute(target.id, dto)

        assert result.full_name == "New Name"
        saved = uow.users.save.call_args[0][0]
        assert saved.full_name == "New Name"

    async def test_success_partial_update_metadata_only(self) -> None:
        target = make_user()
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=target)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
            metadata={"a": "1", "b": "2"},
        )

        await usecase.execute(target.id, dto)

        saved = uow.users.save.call_args[0][0]
        assert saved.metadata == {"a": "1", "b": "2"}

    async def test_success_partial_update_username_only(self) -> None:
        target = make_user(username="oldnick")
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=target)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
            username="newnick",
        )

        result = await usecase.execute(target.id, dto)

        assert result.username == "newnick"
        saved = uow.users.save.call_args[0][0]
        assert saved.username == "newnick"

    async def test_no_profile_fields_updated_still_saves(self) -> None:
        target = make_user()
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=target)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
        )

        result = await usecase.execute(target.id, dto)

        assert result.user_id == target.id
        uow.users.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_target_not_found_raises(self) -> None:
        initiator = make_user()
        uow = mock_uow()
        uow.users.get_by_id = AsyncMock(return_value=None)

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=make_user_id(),
            full_name="Any",
        )

        with pytest.raises(UserNotFoundError):
            await usecase.execute(initiator.id, dto)

        uow.users.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_non_admin_edits_other_raises(self) -> None:
        viewer = make_user(roles={UserRole.VIEWER})
        target = make_user(username="other")
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id = AsyncMock(return_value=target)
        uow.users.get_roles_by_user_id = AsyncMock(return_value=viewer.roles)
        uow.users.ensure_permission = AsyncMock(
            side_effect=NotEnoughPermissionError("does not have permission")
        )

        usecase = UpdateUserUsecase(uow=uow)
        dto = UpdateUserInput(
            target_user_id=target.id,
            full_name="Hacked",
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(viewer.id, dto)

        uow.users.save.assert_not_called()
        uow.commit.assert_not_called()
