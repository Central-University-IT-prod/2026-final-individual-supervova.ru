from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, status

from src.application.commands.user.authenticate.dto import AuthenticateInput
from src.application.commands.user.authenticate.handler import AuthenticateUsecase
from src.application.commands.user.refresh_token.dto import RefreshTokenInput
from src.application.commands.user.refresh_token.handler import RefreshTokenUsecase
from src.domain.user.exceptions import (
    InactiveUserError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
)
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.auth import (
    LoginRequestSchema,
    LoginResponseSchema,
    RefreshRequestSchema,
    TokenPairSchema,
)

router = APIRouter(prefix="/auth", tags=["Auth"], route_class=DishkaRoute)


@router.post("/login")
async def login(
    body: LoginRequestSchema,
    usecase: FromDishka[AuthenticateUsecase],
) -> LoginResponseSchema:
    try:
        result = await usecase.execute(
            AuthenticateInput(username=body.username, password=body.password),
        )
    except InvalidCredentialsError as exc:
        raise BaseError(
            code=ErrorCode.INVALID_CREDENTIALS,
            message=exc.message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except InactiveUserError as exc:
        raise BaseError(
            code=ErrorCode.INACTIVE_USER,
            message=exc.message,
            status_code=status.HTTP_403_FORBIDDEN,
        ) from exc

    return LoginResponseSchema(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        user_id=result.user_id.value,
        username=result.username,
        email=result.email,
        full_name=result.full_name,
        roles=list(result.roles),
        approver_group_ids=[user_id.value for user_id in result.approver_group_ids],
        default_min_approves=result.default_min_approves,
        created_at=result.created_at,
    )


@router.post("/refresh")
async def refresh(
    body: RefreshRequestSchema,
    usecase: FromDishka[RefreshTokenUsecase],
) -> TokenPairSchema:
    try:
        result = await usecase.execute(
            RefreshTokenInput(refresh_token=body.refresh_token),
        )
    except InvalidRefreshTokenError as exc:
        raise BaseError(
            code=ErrorCode.INVALID_REFRESH_TOKEN,
            message=exc.message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    return TokenPairSchema(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
    )
