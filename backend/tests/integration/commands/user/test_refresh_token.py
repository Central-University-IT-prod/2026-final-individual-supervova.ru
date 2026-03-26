from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest

from src.application.commands.user.refresh_token.dto import RefreshTokenInput
from src.application.commands.user.refresh_token.handler import RefreshTokenUsecase
from src.domain.user.exceptions import InvalidRefreshTokenError
from src.domain.user.value_objects.user_id import UserId
from tests.integration.commands.conftest import seed_user

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


def _make_token_service(*, user_id: object | None = None) -> MagicMock:
    service = MagicMock()
    service.verify_refresh_token.return_value = user_id
    service.create_access_token.return_value = "new_access_token"
    service.create_refresh_token.return_value = "new_refresh_token"
    return service


class TestRefreshToken:
    async def test_successful_token_rotation(self, uow: SqlAlchemyUnitOfWork) -> None:
        from datetime import UTC, datetime, timedelta
        from hashlib import sha256

        from src.domain.user.value_objects.role import UserRole
        from src.infrastructure.persistence.postgres.models.refresh_token import RefreshTokenModel

        user_id = await seed_user(
            uow,
            username="refresh_user",
            email="refresh@example.com",
            roles=(UserRole.VIEWER,),
        )

        token_hash = sha256(b"valid_refresh_token").hexdigest()
        async with uow as u:
            token_model = RefreshTokenModel(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=datetime.now(UTC) + timedelta(days=30),
                is_revoked=False,
            )
            u.session.add(token_model)
            await u.commit()

        token_service = _make_token_service(user_id=UserId(user_id))
        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=3600,
            refresh_token_expire_days=30,
        )
        dto = RefreshTokenInput(refresh_token="valid_refresh_token")

        result = await usecase.execute(dto)

        assert result.access_token == "new_access_token"
        assert result.refresh_token == "new_refresh_token"

    async def test_invalid_token_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        token_service = _make_token_service(user_id=None)
        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=3600,
            refresh_token_expire_days=30,
        )
        dto = RefreshTokenInput(refresh_token="garbage_token")

        with pytest.raises(InvalidRefreshTokenError):
            await usecase.execute(dto)

    async def test_revoked_token_raises(self, uow: SqlAlchemyUnitOfWork) -> None:
        from datetime import UTC, datetime, timedelta
        from hashlib import sha256

        from src.domain.user.value_objects.role import UserRole
        from src.infrastructure.persistence.postgres.models.refresh_token import RefreshTokenModel

        user_id = await seed_user(
            uow,
            username="revoked_user",
            email="revoked@example.com",
            roles=(UserRole.VIEWER,),
        )

        token_hash = sha256(b"revoked_refresh_token").hexdigest()
        async with uow as u:
            token_model = RefreshTokenModel(
                user_id=user_id,
                token_hash=token_hash,
                expires_at=datetime.now(UTC) + timedelta(days=30),
                is_revoked=True,
            )
            u.session.add(token_model)
            await u.commit()

        token_service = _make_token_service(user_id=UserId(user_id))
        usecase = RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=3600,
            refresh_token_expire_days=30,
        )
        dto = RefreshTokenInput(refresh_token="revoked_refresh_token")

        with pytest.raises(InvalidRefreshTokenError):
            await usecase.execute(dto)
