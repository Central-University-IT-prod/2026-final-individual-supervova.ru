from typing import Annotated, Any
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from src.application.commands.guardrail.archive_guardrail.dto import ArchiveGuardrailInput
from src.application.commands.guardrail.archive_guardrail.handler import ArchiveGuardrailUsecase
from src.application.commands.guardrail.create_guardrail.dto import CreateGuardrailInput
from src.application.commands.guardrail.create_guardrail.handler import CreateGuardrailUsecase
from src.application.commands.guardrail.update_guardrail.dto import UpdateGuardrailInput
from src.application.commands.guardrail.update_guardrail.handler import UpdateGuardrailUsecase
from src.application.queries.guardrail.get_guardrail.interface import GetGuardrailQueryHandlerInterface
from src.application.queries.guardrail.list_guardrails.interface import ListGuardrailsQueryHandlerInterface
from src.domain.common.exceptions import DomainError
from src.domain.guardrail.exceptions import GuardrailNotFoundError, InvalidGuardrailDataError
from src.domain.metric.exceptions import MetricNotFoundError
from src.domain.user.exceptions import NotEnoughPermissionError
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.guardrail import (
    GuardrailCreateSchema,
    GuardrailListItemSchema,
    GuardrailListResponseSchema,
    GuardrailResponseSchema,
    GuardrailUpdateSchema,
)

router = APIRouter(prefix="/guardrails", tags=["Guardrails"], route_class=DishkaRoute)

_GUARDRAIL_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    GuardrailNotFoundError: (ErrorCode.GUARDRAIL_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    InvalidGuardrailDataError: (ErrorCode.VALIDATION_ERROR, status.HTTP_422_UNPROCESSABLE_CONTENT),
    MetricNotFoundError: (ErrorCode.METRIC_NOT_FOUND, status.HTTP_422_UNPROCESSABLE_CONTENT),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
}


def _raise_guardrail_error(exc: DomainError) -> None:
    mapping = _GUARDRAIL_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


@router.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    response_model=GuardrailResponseSchema,
    response_model_by_alias=True,
)
async def create_guardrail(
    body: GuardrailCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateGuardrailUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateGuardrailInput(
                metric_id=body.metric_id,
                threshold=body.threshold,
                observation_window_seconds=body.observation_window_seconds,
                action=body.action,
                scope=body.scope,
            ),
        )
    except DomainError as exc:
        _raise_guardrail_error(exc)

    return GuardrailResponseSchema(
        id=result.id,
        metric_id=result.metric_id,
        threshold=result.threshold,
        observation_window_seconds=result.observation_window_seconds,
        action=result.action,
        scope=result.scope,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True)


@router.patch(
    "/update/{guardrail_id}",
    response_model=GuardrailResponseSchema,
    response_model_by_alias=True,
)
async def update_guardrail(
    guardrail_id: UUID,
    body: GuardrailUpdateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[UpdateGuardrailUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=UpdateGuardrailInput(
                guardrail_id=guardrail_id,
                threshold=body.threshold,
                observation_window_seconds=body.observation_window_seconds,
                action=body.action,
            ),
        )
    except DomainError as exc:
        _raise_guardrail_error(exc)

    return GuardrailResponseSchema(
        id=result.id,
        metric_id=result.metric_id,
        threshold=result.threshold,
        observation_window_seconds=result.observation_window_seconds,
        action=result.action,
        scope=result.scope,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True)


@router.delete("/archive/{guardrail_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_guardrail(
    guardrail_id: UUID,
    user_id: CurrentUserId,
    usecase: FromDishka[ArchiveGuardrailUsecase],
) -> None:
    try:
        await usecase.execute(
            initiator_id=user_id,
            dto=ArchiveGuardrailInput(guardrail_id=guardrail_id),
        )
    except DomainError as exc:
        _raise_guardrail_error(exc)


@router.get(
    "/{guardrail_id}",
    response_model=GuardrailResponseSchema,
    response_model_by_alias=True,
)
async def get_guardrail(
    guardrail_id: UUID,
    user_id: CurrentUserId,
    query_handler: FromDishka[GetGuardrailQueryHandlerInterface],
) -> dict[str, Any]:
    try:
        result = await query_handler.execute(
            initiator_id=user_id,
            guardrail_id=guardrail_id,
        )
    except DomainError as exc:
        _raise_guardrail_error(exc)

    return GuardrailResponseSchema(
        id=result.id,
        metric_id=result.metric_id,
        threshold=result.threshold,
        observation_window_seconds=result.observation_window_seconds,
        action=result.action,
        scope=result.scope,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True)


@router.get(
    "",
    response_model=GuardrailListResponseSchema,
    response_model_by_alias=True,
)
async def list_guardrails(
    user_id: CurrentUserId,
    query_handler: FromDishka[ListGuardrailsQueryHandlerInterface],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    metric_id: Annotated[UUID | None, Query(alias="metricId")] = None,
) -> dict[str, Any]:
    try:
        result = await query_handler.execute(
            initiator_id=user_id,
            limit=limit,
            offset=offset,
            metric_id=metric_id,
        )
    except DomainError as exc:
        _raise_guardrail_error(exc)

    return GuardrailListResponseSchema(
        items=[
            GuardrailListItemSchema(
                id=item.id,
                metric_id=item.metric_id,
                threshold=item.threshold,
                observation_window_seconds=item.observation_window_seconds,
                action=item.action,
                scope=item.scope,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in result.items
        ],
        limit=result.limit,
        offset=result.offset,
        total=result.total,
    ).model_dump(by_alias=True)
