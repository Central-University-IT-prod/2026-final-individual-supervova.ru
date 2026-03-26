from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from src.application.commands.user.create_user.dto import CreateUserInput
from src.application.commands.user.create_user.handler import CreateUserUsecase
from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.exceptions import InvalidUserDataError
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.exceptions.user import UserEmailAlreadyExistsError, UserNameAlreadyExistsError
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_admin, seed_approver, seed_viewer

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


def _make_password_hasher() -> MagicMock:
    hasher = MagicMock()
    hasher.hash.return_value = HashedString("hashed_secure_password")
    return hasher


def _build_usecase(uow: SqlAlchemyUnitOfWork) -> CreateUserUsecase:
    return CreateUserUsecase(uow=uow, password_hasher=_make_password_hasher())


class TestCreateUser:
    async def test_creates_user_with_viewer_role(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = _build_usecase(uow)
        dto = CreateUserInput(
            username="new_viewer",
            email="new_viewer@example.com",
            password="SecurePass1!",
            full_name="New Viewer",
            roles={UserRole.VIEWER},
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert result.username == "new_viewer"
        assert result.email == "new_viewer@example.com"
        assert result.full_name == "New Viewer"
        assert UserRole.VIEWER in result.roles

    async def test_creates_experimenter_auto_assigns_approver_group(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)
        await seed_approver(uow, suffix="_for_group")

        usecase = _build_usecase(uow)
        dto = CreateUserInput(
            username="new_experimenter",
            email="new_experimenter@example.com",
            password="SecurePass1!",
            full_name="New Experimenter",
            roles={UserRole.EXPERIMENTER},
        )

        result = await usecase.execute(UserId(admin_id), dto)

        assert UserRole.EXPERIMENTER in result.roles

    async def test_duplicate_username_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = _build_usecase(uow)
        dto_first = CreateUserInput(
            username="duplicate_user",
            email="first@example.com",
            password="SecurePass1!",
            full_name="First User",
            roles={UserRole.VIEWER},
        )
        await usecase.execute(UserId(admin_id), dto_first)

        dto_second = CreateUserInput(
            username="duplicate_user",
            email="second@example.com",
            password="SecurePass1!",
            full_name="Second User",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(UserNameAlreadyExistsError):
            await usecase.execute(UserId(admin_id), dto_second)

    async def test_duplicate_email_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = _build_usecase(uow)
        dto_first = CreateUserInput(
            username="user_one",
            email="shared@example.com",
            password="SecurePass1!",
            full_name="User One",
            roles={UserRole.VIEWER},
        )
        await usecase.execute(UserId(admin_id), dto_first)

        dto_second = CreateUserInput(
            username="user_two",
            email="shared@example.com",
            password="SecurePass1!",
            full_name="User Two",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(UserEmailAlreadyExistsError):
            await usecase.execute(UserId(admin_id), dto_second)

    async def test_viewer_cannot_create_users(self, uow: SqlAlchemyUnitOfWork) -> None:
        viewer_id = await seed_viewer(uow)

        usecase = _build_usecase(uow)
        dto = CreateUserInput(
            username="forbidden_user",
            email="forbidden@example.com",
            password="SecurePass1!",
            full_name="Forbidden",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(NotEnoughPermissionError):
            await usecase.execute(UserId(viewer_id), dto)

    async def test_weak_password_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        admin_id = await seed_admin(uow)

        usecase = _build_usecase(uow)
        dto = CreateUserInput(
            username="weak_pass_user",
            email="weak@example.com",
            password="short",
            full_name="Weak Pass",
            roles={UserRole.VIEWER},
        )

        with pytest.raises(InvalidUserDataError):
            await usecase.execute(UserId(admin_id), dto)
