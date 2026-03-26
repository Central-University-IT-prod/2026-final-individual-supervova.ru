from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.notification.entities import NotificationRule

if TYPE_CHECKING:
    import uuid

    from src.application.commands.notification.create_rule.dto import CreateNotificationRuleInput
    from src.domain.notification.repository import NotificationRuleRepository


class CreateNotificationRuleUsecase:
    def __init__(self, repo: NotificationRuleRepository) -> None:
        self._repo = repo

    async def execute(self, dto: CreateNotificationRuleInput) -> uuid.UUID:
        rule = NotificationRule(
            id=None,
            name=dto.name,
            triggers=list(dto.triggers),
            channel_type=dto.channel_type,
            recipient=dto.recipient,
            experiment_id=dto.experiment_id,
            rate_limit_seconds=dto.rate_limit_seconds,
            message_template=dto.message_template,
            batch_window_seconds=dto.batch_window_seconds,
            severity_filter=dto.severity_filter,
            metric_ids_filter=dto.metric_ids_filter,
            time_window_start=dto.time_window_start,
            time_window_end=dto.time_window_end,
            environment_filter=dto.environment_filter,
            is_active=dto.is_active,
        )
        saved = await self._repo.save(rule)
        assert saved.id is not None
        return saved.id
