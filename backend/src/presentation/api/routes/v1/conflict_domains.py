from typing import Annotated, Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from src.application.commands.conflict_domain.create_conflict_domain.dto import (
    CreateConflictDomainInput,
)
from src.application.commands.conflict_domain.create_conflict_domain.handler import (
    CreateConflictDomainUseCase,
)
from src.application.queries.conflict_domain.get_conflict_domain.interface import (
    GetConflictDomainQueryHandlerInterface,
)
from src.application.queries.conflict_domain.list_conflict_domains.interface import (
    ListConflictDomainsQueryHandlerInterface,
)
from src.domain.common.exceptions import DomainError
from src.domain.conflict_domain.exceptions import (
    ConflictDomainAlreadyExistsError,
    ConflictDomainNotFoundError,
    InvalidConflictDomainDataError,
)
from src.domain.user.exceptions import NotEnoughPermissionError
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.conflict_domain import (
    ConflictDomainCreateSchema,
    ConflictDomainListItemSchema,
    ConflictDomainListResponseSchema,
    ConflictDomainResponseSchema,
)

router = APIRouter(prefix="/conflict-domains", tags=["Conflict Domains"], route_class=DishkaRoute)

_CD_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    ConflictDomainNotFoundError: (ErrorCode.CONFLICT_DOMAIN_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    ConflictDomainAlreadyExistsError: (ErrorCode.CONFLICT_DOMAIN_ALREADY_EXISTS, status.HTTP_409_CONFLICT),
    InvalidConflictDomainDataError: (ErrorCode.BAD_REQUEST, status.HTTP_400_BAD_REQUEST),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
}


def _raise_cd_error(exc: DomainError) -> None:
    mapping = _CD_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


@router.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    response_model=ConflictDomainResponseSchema,
    response_model_by_alias=True,
)
async def create_conflict_domain(
    body: ConflictDomainCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateConflictDomainUseCase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateConflictDomainInput(
                name=body.name,
                policy=body.policy,
                description=body.description,
            ),
        )
    except DomainError as exc:
        _raise_cd_error(exc)

    return ConflictDomainResponseSchema(
        id=result.conflict_domain_id,
        name=result.name,
        policy=result.policy,
        description=result.description,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "/{conflict_domain_id}",
    response_model=ConflictDomainResponseSchema,
    response_model_by_alias=True,
)
async def get_conflict_domain(
    conflict_domain_id: UUID,
    user_id: CurrentUserId,
    query_handler: FromDishka[GetConflictDomainQueryHandlerInterface],
) -> dict[str, Any]:
    result = await query_handler.execute(initiator_id=user_id, conflict_domain_id=conflict_domain_id)
    if result is None:
        raise BaseError(
            code=ErrorCode.CONFLICT_DOMAIN_NOT_FOUND,
            message=f"Conflict domain {conflict_domain_id} not found",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    return ConflictDomainResponseSchema(
        id=result.conflict_domain_id,
        name=result.name,
        policy=result.policy,
        description=result.description,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "",
    response_model=ConflictDomainListResponseSchema,
    response_model_by_alias=True,
)
async def list_conflict_domains(
    user_id: CurrentUserId,
    query_handler: FromDishka[ListConflictDomainsQueryHandlerInterface],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    result = await query_handler.execute(initiator_id=user_id, limit=limit, offset=offset)

    return ConflictDomainListResponseSchema(
        items=[
            ConflictDomainListItemSchema(
                id=item.conflict_domain_id,
                name=item.name,
                policy=item.policy,
                description=item.description,
            )
            for item in result.items
        ],
        total=result.total,
    ).model_dump(by_alias=True, exclude_none=True)
