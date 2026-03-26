from datetime import UTC, datetime, timedelta

from src.application.commands.user.authenticate.dto import (
    AuthenticateInput,
    AuthenticateOutput,
)
from src.application.commands.user.authenticate.mapper import entity_to_output
from src.application.interfaces.password_hasher import PasswordHasher
from src.application.interfaces.token_service import TokenService
from src.application.interfaces.uow import UnitOfWork
from src.domain.user.entities import RefreshToken
from src.domain.user.exceptions import InactiveUserError, InvalidCredentialsError


class AuthenticateUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
        password_hasher: PasswordHasher,
        token_service: TokenService,
        access_token_expire_seconds: int,
        refresh_token_expire_days: int,
    ) -> None:
        self._uow = uow
        self._password_hasher = password_hasher
        self._token_service = token_service
        self._access_token_expire_seconds = access_token_expire_seconds
        self._refresh_token_expire_days = refresh_token_expire_days

    async def execute(self, dto: AuthenticateInput) -> AuthenticateOutput:
        async with self._uow as uow:
            user = await uow.users.get_by_username(dto.username)

            if not user:
                msg = "Invalid username or password"
                raise InvalidCredentialsError(msg)

            if not self._password_hasher.verify(dto.password, user.hashed_password):
                msg = "Invalid username or password"
                raise InvalidCredentialsError(msg)

            if not user.is_active:
                msg = f"User {user.username} is inactive"
                raise InactiveUserError(msg)

            access_token_delta = timedelta(seconds=self._access_token_expire_seconds)
            refresh_token_delta = timedelta(days=self._refresh_token_expire_days)

            access_token = self._token_service.create_access_token(user.id, access_token_delta)
            refresh_token_str = self._token_service.create_refresh_token(user.id, refresh_token_delta)

            expires_at = datetime.now(UTC) + refresh_token_delta
            refresh_token = RefreshToken.create(
                user_id=user.id,
                token=refresh_token_str,
                expires_at=expires_at,
            )
            await uow.refresh_tokens.save(refresh_token)
            await uow.commit()

        return entity_to_output(user, access_token, refresh_token_str)
