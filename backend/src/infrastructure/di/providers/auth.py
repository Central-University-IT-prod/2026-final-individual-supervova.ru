from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.application.commands.user.authenticate.handler import AuthenticateUsecase
from src.application.commands.user.refresh_token.handler import RefreshTokenUsecase
from src.application.interfaces.password_hasher import PasswordHasher
from src.application.interfaces.token_service import TokenService
from src.infrastructure.auth.password_hasher import Argon2PasswordHasher
from src.infrastructure.auth.token_service import JWTTokenService
from src.infrastructure.config.settings import Settings
from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PasswordHasherProvider(Provider):
    scope = Scope.APP

    @provide
    def get_password_hasher(self) -> PasswordHasher:
        return Argon2PasswordHasher()


class TokenServiceProvider(Provider):
    scope = Scope.APP

    @provide
    def get_token_service(self, settings: Settings) -> TokenService:
        return JWTTokenService(
            secret=settings.JWT_SECRET.get_secret_value(),
            algorithm=settings.JWT_ALGORITHM,
        )


class UnitOfWorkProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_uow(self, session_factory: async_sessionmaker[AsyncSession]) -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(session_factory)


class AuthUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_authenticate_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        password_hasher: PasswordHasher,
        token_service: TokenService,
        settings: Settings,
    ) -> AuthenticateUsecase:
        return AuthenticateUsecase(
            uow=uow,
            password_hasher=password_hasher,
            token_service=token_service,
            access_token_expire_seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS,
            refresh_token_expire_days=settings.REFRESH_TOKEN_EXPIRE_DAYS,
        )

    @provide
    def get_refresh_token_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        token_service: TokenService,
        settings: Settings,
    ) -> RefreshTokenUsecase:
        return RefreshTokenUsecase(
            uow=uow,
            token_service=token_service,
            access_token_expire_seconds=settings.ACCESS_TOKEN_EXPIRE_SECONDS,
            refresh_token_expire_days=settings.REFRESH_TOKEN_EXPIRE_DAYS,
        )
