from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, status

from src.application.commands.notification.create_rule.dto import CreateNotificationRuleInput
from src.application.commands.notification.create_rule.handler import CreateNotificationRuleUsecase
from src.application.commands.notification.delete_rule.dto import DeleteNotificationRuleInput
from src.application.commands.notification.delete_rule.handler import DeleteNotificationRuleUsecase
from src.application.commands.notification.update_rule.dto import UpdateNotificationRuleInput
from src.application.commands.notification.update_rule.handler import UpdateNotificationRuleUsecase
from src.application.queries.notification.list_rules.interface import ListNotificationRulesQuery
from src.domain.notification.exceptions import NotificationRuleNotFoundError
from src.presentation.api.exceptions import BaseError, ErrorCode
from src.presentation.api.schemas.notification import (
    CreateNotificationRuleRequest,
    CreateNotificationRuleResponse,
    NotificationRuleResponse,
    UpdateNotificationRuleRequest,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"], route_class=DishkaRoute)


def _raise_not_found(exc: NotificationRuleNotFoundError) -> None:
    raise BaseError(
        code=ErrorCode.NOTIFICATION_RULE_NOT_FOUND,
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    ) from exc


@router.get("/rules")
async def list_notification_rules(
    query: FromDishka[ListNotificationRulesQuery],
) -> list[NotificationRuleResponse]:
    items = await query.execute()
    return [NotificationRuleResponse.model_validate(item.model_dump()) for item in items]


@router.post("/rules", status_code=status.HTTP_201_CREATED)
async def create_notification_rule(
    body: CreateNotificationRuleRequest,
    usecase: FromDishka[CreateNotificationRuleUsecase],
) -> CreateNotificationRuleResponse:
    rule_id = await usecase.execute(
        CreateNotificationRuleInput(**body.model_dump()),
    )
    return CreateNotificationRuleResponse(id=rule_id)


@router.patch("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_notification_rule(
    rule_id: UUID,
    body: UpdateNotificationRuleRequest,
    usecase: FromDishka[UpdateNotificationRuleUsecase],
) -> None:
    try:
        await usecase.execute(
            UpdateNotificationRuleInput(rule_id=rule_id, **body.model_dump(exclude_none=True)),
        )
    except NotificationRuleNotFoundError as exc:
        _raise_not_found(exc)


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification_rule(
    rule_id: UUID,
    usecase: FromDishka[DeleteNotificationRuleUsecase],
) -> None:
    try:
        await usecase.execute(DeleteNotificationRuleInput(rule_id=rule_id))
    except NotificationRuleNotFoundError as exc:
        _raise_not_found(exc)
