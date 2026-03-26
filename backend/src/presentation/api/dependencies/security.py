from typing import TYPE_CHECKING, Annotated

from fastapi import Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.application.interfaces.token_service import TokenService
from src.domain.user.value_objects.user_id import UserId
from src.presentation.api.exceptions import BaseError, ErrorCode

if TYPE_CHECKING:
    from dishka import AsyncContainer

_bearer = HTTPBearer(auto_error=False)


async def _get_current_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> UserId:
    if credentials is None:
        raise BaseError(
            code=ErrorCode.INVALID_CREDENTIALS,
            message="Authorization header is missing or malformed",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    container: AsyncContainer = request.state.dishka_container
    token_service = await container.get(TokenService)
    user_id = token_service.verify_access_token(credentials.credentials)
    if user_id is None:
        raise BaseError(
            code=ErrorCode.INVALID_CREDENTIALS,
            message="Invalid or expired access token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user_id


CurrentUserId = Annotated[UserId, Depends(_get_current_user_id)]
