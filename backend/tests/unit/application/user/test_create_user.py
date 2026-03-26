from datetime import UTC
from unittest.mock import AsyncMock, MagicMock

import pytest
from dirty_equals import IsNow
from email_validator import validate_email

from src.application.commands.user.create_user.dto import CreateUserInput, CreateUserOutput
from src.application.commands.user.create_user.handler import CreateUserUsecase
from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities import User
from src.domain.user.exceptions import InvalidUserDataError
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


class TestCreateUserUsecase:
    async def test_success(self) -> None:
        username = "testuser"
        email = "test@example.com"
        full_name = "Test User"
        roles = {UserRole.VIEWER}
        normalized_email = validate_email(email, check_deliverability=False).normalized.lower()

        admin = make_admin_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        assigned_id = make_user_id()

        def save_assign_id(user: User) -> None:
            user.id = assigned_id

        uow.users.save = AsyncMock(side_effect=save_assign_id)

        password_hasher = MagicMock()
        password_hasher.hash.return_value = HashedString("hashed")

        usecase = CreateUserUsecase(
            uow=uow,
            password_hasher=password_hasher,
        )
        dto = CreateUserInput(
            username=username,
            email=email,
            password="Password12!",
            full_name=full_name,
            roles=roles,
        )

        result = await usecase.execute(admin.id, dto)

        assert isinstance(result, CreateUserOutput)
        assert result.username == username
        assert result.email == normalized_email
        assert result.full_name == full_name
        assert set(result.roles) == roles
        assert result.user_id == assigned_id
        assert result.created_at == IsNow(tz=UTC)
        password_hasher.hash.assert_called_once_with("Password12!")
        uow.users.save.assert_called_once()
        saved_user = uow.users.save.call_args[0][0]
        assert saved_user.username == username
        assert saved_user.email == normalized_email
        assert saved_user.full_name == full_name
        assert saved_user.roles == roles
        uow.commit.assert_called_once()

    async def test_initiator_not_found_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow()
        uow.users.exists.return_value = False
        uow.users.ensure_permission = AsyncMock(side_effect=UserNotFoundError("User with id ... not found"))

        password_hasher = MagicMock()
        password_hasher.hash.return_value = HashedString("hashed")

        usecase = CreateUserUsecase(
            uow=uow,
            password_hasher=password_hasher,
        )
        dto = CreateUserInput(
            username="validuser",
            email="e@example.com",
            password="Password12!",
            full_name="Full Name",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(UserNotFoundError):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_invalid_password_raises(self) -> None:
        admin = make_admin_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        usecase = CreateUserUsecase(
            uow=uow,
            password_hasher=MagicMock(),
        )
        dto = CreateUserInput(
            username="validuser",
            email="a@b.com",
            password="short",
            full_name="F",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(InvalidUserDataError, match="at least 8 characters"):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_initiator_no_permission_raises(self) -> None:
        viewer = User(
            id=make_user_id(),
            username="viewer",
            email="example@example.com",
            full_name="V",
            hashed_password=HashedString("h"),
            roles={UserRole.VIEWER},
            metadata=None,
        )
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = viewer
        uow.users.get_roles_by_user_id.return_value = viewer.roles
        uow.users.ensure_permission = AsyncMock(
            side_effect=NotEnoughPermissionError("does not have permission")
        )

        password_hasher = MagicMock()
        password_hasher.hash.return_value = HashedString("hashed")

        usecase = CreateUserUsecase(
            uow=uow,
            password_hasher=password_hasher,
        )
        dto = CreateUserInput(
            username="validuser",
            email="example@example.com",
            password="Password12!",
            full_name="Full Name",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(viewer.id, dto)

        uow.users.save.assert_not_called()

    async def test_experimenter_with_approver_ids_without_default_min_approves_raises(
        self,
    ) -> None:
        admin = make_admin_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin
        uow.users.get_roles_by_user_id.return_value = admin.roles

        password_hasher = MagicMock()
        password_hasher.hash.return_value = HashedString("hashed")

        usecase = CreateUserUsecase(
            uow=uow,
            password_hasher=password_hasher,
        )
        dto = CreateUserInput(
            username="exp",
            email="exp@example.com",
            password="Password12!",
            full_name="E",
            roles={UserRole.EXPERIMENTER},
            approver_group_ids={make_user_id()},
            default_min_approves=None,
        )

        with pytest.raises(InvalidUserDataError, match="default_min_approves"):
            await usecase.execute(admin.id, dto)

        uow.users.save.assert_not_called()

    async def test_experimenter_auto_assigns_approvers_with_least_load(self) -> None:
        admin = make_admin_user()
        uow = mock_uow()
        uow.users.exists.return_value = True
        uow.users.get_by_id.return_value = admin

        approver1 = make_user(roles={UserRole.APPROVER}, username="apr1", email="apr1@t.com")
        approver2 = make_user(roles={UserRole.APPROVER}, username="apr2", email="apr2@t.com")
        uow.users.get_approvers_with_least_load = AsyncMock(return_value=[approver1, approver2])

        saved_user = None

        async def capture_save(user: User) -> None:
            nonlocal saved_user
            saved_user = user

        uow.users.save = AsyncMock(side_effect=capture_save)

        password_hasher = MagicMock()
        password_hasher.hash.return_value = HashedString("hashed")

        usecase = CreateUserUsecase(uow=uow, password_hasher=password_hasher)
        dto = CreateUserInput(
            username="exp",
            email="exp@example.com",
            password="Password12!",
            full_name="Experimenter",
            roles={UserRole.EXPERIMENTER},
        )

        await usecase.execute(admin.id, dto)

        uow.users.get_approvers_with_least_load.assert_called_once_with(limit=5)
        assert saved_user is not None
        assert saved_user.approver_group_ids == {approver1.id, approver2.id}
        assert saved_user.default_min_approves == 2
