from datetime import UTC, datetime, timedelta
from hashlib import sha256

from src.application.commands.user.refresh_token.dto import (
    RefreshTokenInput,
    RefreshTokenOutput,
)
from src.application.interfaces.token_service import TokenService
from src.application.interfaces.uow import UnitOfWork
from src.domain.user.entities import RefreshToken
from src.domain.user.exceptions import InvalidRefreshTokenError


class RefreshTokenUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
        token_service: TokenService,
        access_token_expire_seconds: int,
        refresh_token_expire_days: int,
    ) -> None:
        self._uow = uow
        self._token_service = token_service
        self._access_token_expire_seconds = access_token_expire_seconds
        self._refresh_token_expire_days = refresh_token_expire_days

    async def execute(self, dto: RefreshTokenInput) -> RefreshTokenOutput:
        user_id = self._token_service.verify_refresh_token(dto.refresh_token)
        if not user_id:
            msg = "Invalid or expired refresh token"
            raise InvalidRefreshTokenError(msg)

        token_hash = sha256(dto.refresh_token.encode()).hexdigest()
        async with self._uow as uow:
            stored_token = await uow.refresh_tokens.get_by_token_hash(token_hash)

            if not stored_token or not stored_token.is_valid():
                msg = "Refresh token has been revoked or expired"
                raise InvalidRefreshTokenError(msg)

            if stored_token.user_id != user_id:
                msg = "Token user mismatch"
                raise InvalidRefreshTokenError(msg)

            stored_token.revoke()
            await uow.refresh_tokens.save(stored_token)

            access_token_delta = timedelta(seconds=self._access_token_expire_seconds)
            refresh_token_delta = timedelta(days=self._refresh_token_expire_days)

            access_token = self._token_service.create_access_token(user_id, access_token_delta)
            refresh_token_str = self._token_service.create_refresh_token(user_id, refresh_token_delta)

            expires_at = datetime.now(UTC) + refresh_token_delta
            new_refresh_token = RefreshToken.create(
                user_id=user_id,
                token=refresh_token_str,
                expires_at=expires_at,
            )
            await uow.refresh_tokens.save(new_refresh_token)
            await uow.commit()

        return RefreshTokenOutput(
            access_token=access_token,
            refresh_token=refresh_token_str,
        )
