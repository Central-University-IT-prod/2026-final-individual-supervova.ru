from typing import Annotated, Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from src.application.commands.feature_flag.archive_feature_flag.handler import (
    ArchiveFeatureFlagUsecase,
)
from src.application.commands.feature_flag.create_feature_flag.dto import (
    CreateFeatureFlagInput,
)
from src.application.commands.feature_flag.create_feature_flag.handler import (
    CreateFeatureFlagUsecase,
)
from src.application.commands.feature_flag.update_feature_flag.dto import (
    UpdateFeatureFlagInput,
)
from src.application.commands.feature_flag.update_feature_flag.handler import (
    UpdateFeatureFlagUsecase,
)
from src.application.queries.feature_flag.get_feature_flag.interface import (
    GetFeatureFlagQueryHandlerInterface,
)
from src.application.queries.feature_flag.include import FeatureFlagInclude
from src.domain.common.exceptions import DomainError
from src.domain.common.value_objects.unset import UNSET
from src.domain.feature_flag.exceptions import (
    FeatureFlagKeyAlreadyExistsError,
    FeatureFlagNotFoundError,
    InvalidFeatureFlagDataError,
    OwnerIsInactiveError,
)
from src.domain.user.exceptions import NotEnoughPermissionError
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.feature_flag import (
    FeatureFlagCreateSchema,
    FeatureFlagDetailResponseSchema,
    FeatureFlagOwnerSchema,
    FeatureFlagResponseSchema,
    FeatureFlagUpdateSchema,
)

router = APIRouter(prefix="/feature-flags", tags=["Feature Flags"], route_class=DishkaRoute)

_FEATURE_FLAG_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    FeatureFlagNotFoundError: (ErrorCode.FEATURE_FLAG_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    FeatureFlagKeyAlreadyExistsError: (ErrorCode.FEATURE_FLAG_ALREADY_EXISTS, status.HTTP_409_CONFLICT),
    InvalidFeatureFlagDataError: (ErrorCode.VALIDATION_ERROR, status.HTTP_422_UNPROCESSABLE_CONTENT),
    OwnerIsInactiveError: (ErrorCode.OWNER_IS_INACTIVE, status.HTTP_400_BAD_REQUEST),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
}


def _raise_feature_flag_error(exc: DomainError) -> None:
    mapping = _FEATURE_FLAG_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


@router.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    response_model=FeatureFlagResponseSchema,
    response_model_by_alias=True,
)
async def create_feature_flag(
    body: FeatureFlagCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateFeatureFlagUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateFeatureFlagInput(
                key=body.key,
                value_type=body.value_type,
                default_value=body.default_value,
                owner_id=body.owner_id,
                description=body.description,
                metadata=body.metadata,
            ),
        )
    except DomainError as exc:
        _raise_feature_flag_error(exc)

    return FeatureFlagResponseSchema(
        id=result.id,
        key=result.key,
        value_type=result.value_type,
        default_value=result.default_value,
        owner_id=result.owner_id,
        description=result.description,
        metadata=result.metadata,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True)


@router.patch("/update/{flag_id}", response_model=FeatureFlagResponseSchema, response_model_by_alias=True)
async def update_feature_flag(
    flag_id: UUID,
    body: FeatureFlagUpdateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[UpdateFeatureFlagUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            flag_id=flag_id,
            dto=UpdateFeatureFlagInput(
                default_value=body.default_value if body.default_value is not None else UNSET,
                description=body.description if body.description is not None else UNSET,
                metadata=body.metadata if body.metadata is not None else UNSET,
            ),
        )
    except DomainError as exc:
        _raise_feature_flag_error(exc)

    return FeatureFlagResponseSchema(
        id=result.id,
        key=result.key,
        value_type=result.value_type,
        default_value=result.default_value,
        owner_id=result.owner_id,
        description=result.description,
        metadata=result.metadata,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True)


@router.delete("/archive/{flag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_feature_flag(
    flag_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[ArchiveFeatureFlagUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            flag_id=flag_id,
        )
    except DomainError as exc:
        _raise_feature_flag_error(exc)


@router.get("/{flag_id}", response_model=FeatureFlagDetailResponseSchema, response_model_by_alias=True)
async def get_feature_flag(
    flag_id: UUID,
    user_id: CurrentUserId,
    query_handler: FromDishka[GetFeatureFlagQueryHandlerInterface],
    include: Annotated[list[FeatureFlagInclude] | None, Query()] = None,
) -> dict[str, Any]:
    include_set = set(include) if include else None
    try:
        result = await query_handler.execute(
            initiator_id=user_id,
            flag_id=flag_id,
            include=include_set,
        )
    except DomainError as exc:
        _raise_feature_flag_error(exc)

    owner_data = None
    if result.owner is not None:
        owner_data = FeatureFlagOwnerSchema(
            user_id=result.owner.user_id,
            username=result.owner.username,
            email=result.owner.email,
            full_name=result.owner.full_name,
        ).model_dump(by_alias=True)

    return FeatureFlagDetailResponseSchema(
        id=result.id,
        key=result.key,
        value_type=result.value_type,
        default_value=result.default_value,
        owner_id=result.owner_id,
        description=result.description,
        metadata=result.metadata,
        is_archived=result.is_archived,
        created_at=result.created_at,
        updated_at=result.updated_at,
        owner=owner_data,
    ).model_dump(by_alias=True)
