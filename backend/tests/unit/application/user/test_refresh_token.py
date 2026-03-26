from datetime import UTC, datetime, timedelta
from hashlib import sha256
from unittest.mock import MagicMock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from src.application.commands.user.refresh_token.dto import RefreshTokenInput, RefreshTokenOutput
from src.application.commands.user.refresh_token.handler import RefreshTokenUsecase
from src.domain.user.entities import RefreshToken
from src.domain.user.exceptions import InvalidRefreshTokenError
from src.domain.user.value_objects.user_id import UserId
from tests.unit.application.fixtures import make_user_id, mock_uow

pytestmark = pytest.mark.asyncio


def _valid_refresh_token_entity(user_id: UserId, token_str: str) -> RefreshToken:
    expires_at = datetime.now(UTC) + timedelta(days=7)
    token_hash = sha256(token_str.encode()).hexdigest()
    return RefreshToken(
        id=None,
        user_id=user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        is_revoked=False,
    )


class TestRefreshTokenUsecase:
    async def test_success(self) -> None:
        user_id = make_user_id()
        old_token_str = "old_refresh"
        token_hash = sha256(old_token_str.encode()).hexdigest()
        stored = _valid_refresh_token_entity(user_id, old_token_str)
        stored.id = None

        uow = mock_uow()
        uow.refresh_tokens.get_by_token_hash.return_value = stored

        token_service = MagicMock()
        token_service.verify_refresh_token.return_value = user_id
        token_service.create_access_token.return_value = "new_access"
        token_service.create_refresh_token.return_value = "new_refresh"

        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = RefreshTokenInput(refresh_token=old_token_str)

        result = await usecase.execute(dto)

        assert isinstance(result, RefreshTokenOutput)
        assert result.access_token == "new_access"
        assert result.refresh_token == "new_refresh"
        token_service.verify_refresh_token.assert_called_once_with(old_token_str)
        uow.refresh_tokens.get_by_token_hash.assert_called_once_with(token_hash)
        assert uow.refresh_tokens.save.call_count == 2
        uow.commit.assert_called_once()

    async def test_verify_returns_none_raises(self) -> None:
        uow = mock_uow()
        token_service = MagicMock()
        token_service.verify_refresh_token.return_value = None

        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = RefreshTokenInput(refresh_token="invalid")

        with pytest.raises(InvalidRefreshTokenError, match="Invalid or expired refresh token"):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_stored_missing_raises(self) -> None:
        user_id = make_user_id()
        token_str = "some_token"

        uow = mock_uow()
        uow.refresh_tokens.get_by_token_hash.return_value = None

        token_service = MagicMock()
        token_service.verify_refresh_token.return_value = user_id

        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = RefreshTokenInput(refresh_token=token_str)

        with pytest.raises(InvalidRefreshTokenError, match="revoked or expired"):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_stored_revoked_raises(self) -> None:
        user_id = make_user_id()
        token_str = "revoked_token"
        stored = _valid_refresh_token_entity(user_id, token_str)
        stored.revoke()

        uow = mock_uow()
        uow.refresh_tokens.get_by_token_hash.return_value = stored

        token_service = MagicMock()
        token_service.verify_refresh_token.return_value = user_id

        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = RefreshTokenInput(refresh_token=token_str)

        with pytest.raises(InvalidRefreshTokenError, match="revoked or expired"):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()

    async def test_user_mismatch_raises(self) -> None:
        user_id = make_user_id()
        other_user_id = make_user_id()
        token_str = "token"
        stored = _valid_refresh_token_entity(other_user_id, token_str)

        uow = mock_uow()
        uow.refresh_tokens.get_by_token_hash.return_value = stored

        token_service = MagicMock()
        token_service.verify_refresh_token.return_value = user_id

        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        dto = RefreshTokenInput(refresh_token=token_str)

        with pytest.raises(InvalidRefreshTokenError, match="Token user mismatch"):
            await usecase.execute(dto)

        uow.refresh_tokens.save.assert_not_called()
        uow.commit.assert_not_called()

    @given(token_str=st.text(min_size=1, max_size=256))
    async def test_hash_used_for_lookup(self, token_str: str) -> None:
        user_id = make_user_id()
        token_hash = sha256(token_str.encode()).hexdigest()
        stored = _valid_refresh_token_entity(user_id, token_str)

        uow = mock_uow()
        uow.refresh_tokens.get_by_token_hash.return_value = stored

        token_service = MagicMock()
        token_service.verify_refresh_token.return_value = user_id
        token_service.create_access_token.return_value = "a"
        token_service.create_refresh_token.return_value = "r"

        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=900,
            refresh_token_expire_days=7,
        )
        await usecase.execute(RefreshTokenInput(refresh_token=token_str))

        uow.refresh_tokens.get_by_token_hash.assert_called_once_with(token_hash)
