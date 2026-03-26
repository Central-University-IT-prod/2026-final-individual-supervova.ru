from datetime import UTC
from string import ascii_letters, digits
from unittest.mock import MagicMock

import pytest
from dirty_equals import IsNow
from hypothesis import given
from hypothesis import strategies as st

from src.application.commands.user.authenticate.dto import AuthenticateInput, AuthenticateOutput
from src.application.commands.user.authenticate.handler import AuthenticateUsecase
from src.domain.user.exceptions import InactiveUserError, InvalidCredentialsError
from tests.unit.application.fixtures import make_user, mock_uow

pytestmark = pytest.mark.asyncio


class TestAuthenticateUsecase:
    @given(
        username=st.text(
            alphabet=ascii_letters + digits + "_-",
            min_size=3,
            max_size=40,
        ),
        password=st.text(min_size=1),
    )
    async def test_success(self, username: str, password: str) -> None:
        user = make_user(username=username, hashed_password="hash")
        uow = mock_uow()
        uow.users.get_by_username.return_value = user

        password_hasher = MagicMock()
        password_hasher.verify.return_value = True

        token_service = MagicMock()
        token_service.create_access_token.return_value = "access_token"
        token_service.create_refresh_token.return_value = "refresh_token"

        usecase = AuthenticateUsecase(
            uow=uow,
            password_hasher=password_hasher,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = AuthenticateInput(username=username, password=password)

        result = await usecase.execute(dto)

        assert isinstance(result, AuthenticateOutput)
        assert result.user_id == user.id
        assert result.username == username
        assert result.email == user.email
        assert result.full_name == user.full_name
        assert set(result.roles) == set(user.roles)
        assert result.access_token == "access_token"
        assert result.refresh_token == "refresh_token"
        assert result.created_at == IsNow(tz=UTC)
        uow.users.get_by_username.assert_called_once_with(username)
        password_hasher.verify.assert_called_once_with(password, user.hashed_password)
        uow.refresh_tokens.save.assert_called_once()
        uow.commit.assert_called_once()

    async def test_user_not_found_raises(self) -> None:
        uow = mock_uow()
        uow.users.get_by_username.return_value = None

        usecase = AuthenticateUsecase(
            uow=uow,
            password_hasher=MagicMock(),
            token_service=MagicMock(),
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = AuthenticateInput(username="nobody", password="secret")

        with pytest.raises(InvalidCredentialsError, match="Invalid username or password"):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_wrong_password_raises(self) -> None:
        user = make_user()
        uow = mock_uow()
        uow.users.get_by_username.return_value = user

        password_hasher = MagicMock()
        password_hasher.verify.return_value = False

        usecase = AuthenticateUsecase(
            uow=uow,
            password_hasher=password_hasher,
            token_service=MagicMock(),
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = AuthenticateInput(username=user.username, password="wrong")

        with pytest.raises(InvalidCredentialsError, match="Invalid username or password"):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_inactive_user_raises(self) -> None:
        user = make_user(is_active=False)
        uow = mock_uow()
        uow.users.get_by_username.return_value = user

        password_hasher = MagicMock()
        password_hasher.verify.return_value = True

        usecase = AuthenticateUsecase(
            uow=uow,
            password_hasher=password_hasher,
            token_service=MagicMock(),
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = AuthenticateInput(username=user.username, password="correct")

        with pytest.raises(InactiveUserError):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()
