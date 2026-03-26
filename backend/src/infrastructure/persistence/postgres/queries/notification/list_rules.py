from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.application.queries.notification.list_rules.dto import NotificationRuleDTO
from src.domain.notification.value_objects import NotificationChannelType, NotificationTrigger
from src.infrastructure.persistence.postgres.models.notification_rule import (
    NotificationRuleModel,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class SqlAlchemyListNotificationRulesQuery:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def execute(self) -> list[NotificationRuleDTO]:
        result = await self._session.scalars(
            select(NotificationRuleModel).options(
                selectinload(NotificationRuleModel.severity_filters),
                selectinload(NotificationRuleModel.metric_filters),
                selectinload(NotificationRuleModel.environment_filters),
            ),
        )
        return [self._to_dto(m) for m in result.all()]

    @staticmethod
    def _to_dto(m: NotificationRuleModel) -> NotificationRuleDTO:
        return NotificationRuleDTO(
            id=m.id,
            name=m.name,
            triggers=[NotificationTrigger(t) for t in m.triggers],
            channel_type=NotificationChannelType(m.channel_type),
            recipient=m.recipient,
            experiment_id=m.experiment_id,
            rate_limit_seconds=m.rate_limit_seconds,
            message_template=m.message_template,
            batch_window_seconds=m.batch_window_seconds,
            severity_filter=[sf.severity for sf in m.severity_filters] or None,
            metric_ids_filter=[mf.metric_id for mf in m.metric_filters] or None,
            time_window_start=m.time_window_start,
            time_window_end=m.time_window_end,
            environment_filter=[ef.environment for ef in m.environment_filters] or None,
            is_active=m.is_active,
            created_at=m.created_at,
            updated_at=m.updated_at,
        )
