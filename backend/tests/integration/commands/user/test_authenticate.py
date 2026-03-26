from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from src.application.commands.user.authenticate.dto import AuthenticateInput
from src.application.commands.user.authenticate.handler import AuthenticateUsecase
from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.exceptions import InactiveUserError, InvalidCredentialsError
from tests.integration.commands.conftest import seed_user

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


def _make_password_hasher(*, verify_result: bool = True) -> MagicMock:
    hasher = MagicMock()
    hasher.hash.return_value = HashedString("hashed_password")
    hasher.verify.return_value = verify_result
    return hasher


def _make_token_service() -> MagicMock:
    service = MagicMock()
    service.create_access_token.return_value = "access_token_value"
    service.create_refresh_token.return_value = "refresh_token_value"
    return service


def _build_usecase(
    uow: SqlAlchemyUnitOfWork,
    *,
    verify_password: bool = True,
) -> AuthenticateUsecase:
    return AuthenticateUsecase(
        uow=uow,
        password_hasher=_make_password_hasher(verify_result=verify_password),
        token_service=_make_token_service(),
        access_token_expire_seconds=3600,
        refresh_token_expire_days=30,
    )


class TestAuthenticate:
    async def test_successful_authentication(self, uow: SqlAlchemyUnitOfWork) -> None:
        from src.domain.user.value_objects.role import UserRole

        await seed_user(
            uow,
            username="auth_user",
            email="auth_user@example.com",
            password_hash="hashed_password",
            roles=(UserRole.VIEWER,),
        )

        usecase = _build_usecase(uow)
        dto = AuthenticateInput(username="auth_user", password="SecurePass1!")

        result = await usecase.execute(dto)

        assert result.access_token == "access_token_value"
        assert result.refresh_token == "refresh_token_value"
        assert result.username == "auth_user"

    async def test_wrong_password_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        from src.domain.user.value_objects.role import UserRole

        await seed_user(
            uow,
            username="wrong_pass_user",
            email="wrong_pass@example.com",
            roles=(UserRole.VIEWER,),
        )

        usecase = _build_usecase(uow, verify_password=False)
        dto = AuthenticateInput(username="wrong_pass_user", password="wrong")

        with pytest.raises(InvalidCredentialsError):
            await usecase.execute(dto)

    async def test_unknown_username_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        usecase = _build_usecase(uow)
        dto = AuthenticateInput(username="nonexistent_user", password="any")

        with pytest.raises(InvalidCredentialsError):
            await usecase.execute(dto)

    async def test_inactive_user_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        from src.domain.user.value_objects.role import UserRole

        await seed_user(
            uow,
            username="inactive_user",
            email="inactive@example.com",
            roles=(UserRole.VIEWER,),
            is_active=False,
        )

        usecase = _build_usecase(uow)
        dto = AuthenticateInput(username="inactive_user", password="SecurePass1!")

        with pytest.raises(InactiveUserError):
            await usecase.execute(dto)
