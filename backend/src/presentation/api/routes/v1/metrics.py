from typing import Annotated, Any

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query, status

from src.application.commands.metric.create_metric.dto import CreateMetricInput
from src.application.commands.metric.create_metric.handler import CreateMetricUsecase
from src.application.commands.metric.update_metric.dto import UpdateMetricInput
from src.application.commands.metric.update_metric.handler import UpdateMetricUsecase
from src.application.queries.metric.common_dto import EventComputationSettingsDto
from src.application.queries.metric.get_metric.interface import (
    GetMetricQueryHandlerInterface,
)
from src.application.queries.metric.list_metrics.interface import (
    ListMetricsQueryHandlerInterface,
)
from src.domain.common.exceptions import DomainError
from src.domain.common.value_objects.unset import UNSET
from src.domain.event.exceptions import EventTypeNotFoundError
from src.domain.metric.exceptions import (
    InvalidMetricDataError,
    MetricKeyAlreadyExistsError,
    MetricNotFoundError,
)
from src.domain.user.exceptions import NotEnoughPermissionError
from src.infrastructure.persistence.postgres.queries.metric.include import MetricInclude
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.metric import (
    EventComputationSettingsSchema,
    MetricCreateSchema,
    MetricListItemSchema,
    MetricListResponseSchema,
    MetricResponseSchema,
    MetricUpdateSchema,
)

router = APIRouter(prefix="/metrics", tags=["Metrics"], route_class=DishkaRoute)

_METRIC_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    MetricNotFoundError: (ErrorCode.METRIC_NOT_FOUND, status.HTTP_404_NOT_FOUND),
    MetricKeyAlreadyExistsError: (ErrorCode.METRIC_KEY_ALREADY_EXISTS, status.HTTP_409_CONFLICT),
    InvalidMetricDataError: (ErrorCode.BAD_REQUEST, status.HTTP_400_BAD_REQUEST),
    EventTypeNotFoundError: (ErrorCode.EVENT_TYPE_NOT_FOUND, status.HTTP_400_BAD_REQUEST),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
}


def _raise_metric_error(exc: DomainError) -> None:
    mapping = _METRIC_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


@router.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    response_model=MetricResponseSchema,
    response_model_by_alias=True,
)
async def create_metric(
    body: MetricCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateMetricUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateMetricInput(
                key=body.key,
                name=body.name,
                computation_type=body.computation_type,
                aggregation_unit=body.aggregation_unit,
                computation_settings=EventComputationSettingsDto(
                    event_id=body.computation_settings.event_id,
                    denominator_event_id=body.computation_settings.denominator_event_id,
                    require_events_ids=tuple(body.computation_settings.require_events_ids),
                    percentile_value=body.computation_settings.percentile_value,
                    event_field_key=body.computation_settings.event_field_key,
                    denominator_event_field_key=body.computation_settings.denominator_event_field_key,
                ),
                description=body.description,
            ),
        )
    except DomainError as exc:
        _raise_metric_error(exc)

    return MetricResponseSchema(
        id=result.id,
        key=result.key,
        name=result.name,
        computation_type=result.computation_type,
        aggregation_unit=result.aggregation_unit,
        computation_settings=EventComputationSettingsSchema(
            event_id=result.computation_settings.event_id,
            denominator_event_id=result.computation_settings.denominator_event_id,
            require_events_ids=list(result.computation_settings.require_events_ids),
            percentile_value=result.computation_settings.percentile_value,
            event_field_key=result.computation_settings.event_field_key,
            denominator_event_field_key=result.computation_settings.denominator_event_field_key,
        ),
        description=result.description,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True, exclude_none=True)


@router.patch(
    "/update/{metric_key}",
    response_model=MetricResponseSchema,
    response_model_by_alias=True,
)
async def update_metric(
    metric_key: str,
    body: MetricUpdateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[UpdateMetricUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            key=metric_key,
            dto=UpdateMetricInput(
                name=body.name if body.name is not None else UNSET,
                description=body.description if body.description is not None else UNSET,
            ),
        )
    except DomainError as exc:
        _raise_metric_error(exc)

    return MetricResponseSchema(
        id=result.id,
        key=result.key,
        name=result.name,
        computation_type=result.computation_type,
        aggregation_unit=result.aggregation_unit,
        computation_settings=EventComputationSettingsSchema(
            event_id=result.computation_settings.event_id,
            denominator_event_id=result.computation_settings.denominator_event_id,
            require_events_ids=list(result.computation_settings.require_events_ids),
            percentile_value=result.computation_settings.percentile_value,
            event_field_key=result.computation_settings.event_field_key,
            denominator_event_field_key=result.computation_settings.denominator_event_field_key,
        ),
        description=result.description,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "/{metric_key}",
    response_model=MetricResponseSchema,
    response_model_by_alias=True,
)
async def get_metric(
    metric_key: str,
    user_id: CurrentUserId,
    query_handler: FromDishka[GetMetricQueryHandlerInterface],
    include: Annotated[list[MetricInclude] | None, Query()] = None,
) -> dict[str, Any]:
    try:
        result = await query_handler.execute(
            initiator_id=user_id,
            key=metric_key,
            include=frozenset(include) if include else frozenset(),
        )
    except DomainError as exc:
        _raise_metric_error(exc)

    return MetricResponseSchema(
        id=result.id,
        key=result.key,
        name=result.name,
        computation_type=result.computation_type,
        aggregation_unit=result.aggregation_unit,
        computation_settings=EventComputationSettingsSchema(
            event_id=result.computation_settings.event_id,
            denominator_event_id=result.computation_settings.denominator_event_id,
            require_events_ids=list(result.computation_settings.require_events_ids),
            percentile_value=result.computation_settings.percentile_value,
            event_field_key=result.computation_settings.event_field_key,
            denominator_event_field_key=result.computation_settings.denominator_event_field_key,
        ),
        description=result.description,
        created_at=result.created_at,
        updated_at=result.updated_at,
        events=result.events if hasattr(result, "events") and result.events else None,
    ).model_dump(by_alias=True, exclude_none=True)


@router.get(
    "",
    response_model=MetricListResponseSchema,
    response_model_by_alias=True,
)
async def list_metrics(
    user_id: CurrentUserId,
    query_handler: FromDishka[ListMetricsQueryHandlerInterface],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    include: Annotated[list[MetricInclude] | None, Query()] = None,
) -> dict[str, Any]:
    try:
        result = await query_handler.execute(
            initiator_id=user_id,
            limit=limit,
            offset=offset,
            include=frozenset(include) if include else frozenset(),
        )
    except DomainError as exc:
        _raise_metric_error(exc)

    return MetricListResponseSchema(
        items=[
            MetricListItemSchema(
                id=item.id,
                key=item.key,
                name=item.name,
                computation_type=item.computation_type,
                aggregation_unit=item.aggregation_unit,
                computation_settings=EventComputationSettingsSchema(
                    event_id=item.computation_settings.event_id,
                    denominator_event_id=item.computation_settings.denominator_event_id,
                    require_events_ids=list(item.computation_settings.require_events_ids),
                    percentile_value=item.computation_settings.percentile_value,
                    event_field_key=item.computation_settings.event_field_key,
                    denominator_event_field_key=item.computation_settings.denominator_event_field_key,
                ),
                description=item.description,
                created_at=item.created_at,
                updated_at=item.updated_at,
                events=item.events if hasattr(item, "events") and item.events else None,
            )
            for item in result.items
        ],
        limit=result.limit,
        offset=result.offset,
        total=result.total,
    ).model_dump(by_alias=True, exclude_none=True)
