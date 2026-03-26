from typing import Any

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Response, status

from src.application.commands.event.batch_add_event_occurrences.dto import (
    BatchAddEventOccurrencesInput,
    EventOccurrenceItemInput,
)
from src.application.commands.event.batch_add_event_occurrences.handler import (
    BatchAddEventOccurrencesUsecase,
)
from src.application.commands.event.create_event.dto import CreateEventInput
from src.application.commands.event.create_event.handler import CreateEventUsecase
from src.domain.common.exceptions import DomainError
from src.domain.event.exceptions import EventKeyAlreadyExistsError
from src.domain.user.exceptions import NotEnoughPermissionError
from src.presentation.api.dependencies.security import CurrentUserId
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.event import (
    EventOccurrenceBatchCreateSchema,
    EventOccurrenceBatchResponseSchema,
    EventTypeCreateSchema,
    EventTypeResponseSchema,
    RejectedOccurrenceErrorSchema,
)

router = APIRouter(prefix="/event", tags=["Events"], route_class=DishkaRoute)

_EVENT_ERROR_MAP: dict[type[DomainError], tuple[ErrorCode, int]] = {
    EventKeyAlreadyExistsError: (ErrorCode.EVENT_ALREADY_EXISTS, status.HTTP_409_CONFLICT),
    NotEnoughPermissionError: (ErrorCode.NOT_ENOUGH_PERMISSION, status.HTTP_403_FORBIDDEN),
}


def _raise_event_error(exc: DomainError) -> None:
    mapping = _EVENT_ERROR_MAP.get(type(exc))
    if mapping is None:
        raise exc
    code, status_code = mapping
    raise BaseError(code=code, message=exc.message, status_code=status_code) from exc


@router.post(
    "/type", status_code=status.HTTP_201_CREATED, response_model=EventTypeResponseSchema, response_model_by_alias=True
)
async def create_event_type(
    body: EventTypeCreateSchema,
    user_id: CurrentUserId,
    usecase: FromDishka[CreateEventUsecase],
) -> dict[str, Any]:
    try:
        result = await usecase.execute(
            initiator_id=user_id,
            dto=CreateEventInput(
                key=body.key,
                name=body.name,
                description=body.description,
            ),
        )
    except DomainError as exc:
        _raise_event_error(exc)

    return EventTypeResponseSchema(
        id=result.id,
        key=result.key,
        name=result.name,
        description=result.description,
        is_archived=result.is_archived,
        created_at=result.created_at,
        updated_at=result.updated_at,
    ).model_dump(by_alias=True)


@router.post("/occurence", response_model=EventOccurrenceBatchResponseSchema, response_model_by_alias=True)
async def batch_add_event_occurrences(
    body: EventOccurrenceBatchCreateSchema,
    response: Response,
    usecase: FromDishka[BatchAddEventOccurrencesUsecase],
) -> dict[str, Any]:
    result = await usecase.execute(
        dto=BatchAddEventOccurrencesInput(
            occurrences=[
                EventOccurrenceItemInput(
                    decision_id=item.decision_id,
                    event_type_key=item.event_type_key,
                    event_id=item.event_id,
                    event_time=item.event_time,
                    subject_id=item.subject_id,
                    payload=item.payload,
                )
                for item in body.occurrences
            ]
        )
    )

    if result.rejected_count > 0:
        response.status_code = status.HTTP_207_MULTI_STATUS
    else:
        response.status_code = status.HTTP_201_CREATED

    return EventOccurrenceBatchResponseSchema(
        accepted_count=result.accepted_count,
        duplicated_count=result.duplicated_count,
        rejected_count=result.rejected_count,
        errors=[
            RejectedOccurrenceErrorSchema(
                index=err.index,
                event_id=err.event_id,
                reason=err.reason,
                message=err.message,
            )
            for err in result.errors
        ],
    ).model_dump(by_alias=True)
