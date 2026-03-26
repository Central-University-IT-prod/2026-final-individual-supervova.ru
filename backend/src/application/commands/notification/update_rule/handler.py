from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from src.domain.notification.entities import NotificationRule
from src.domain.notification.exceptions import NotificationRuleNotFoundError

if TYPE_CHECKING:
    from src.application.commands.notification.update_rule.dto import UpdateNotificationRuleInput
    from src.domain.notification.repository import NotificationRuleRepository

_SCALAR_FIELDS = (
    "name",
    "triggers",
    "channel_type",
    "recipient",
    "experiment_id",
    "rate_limit_seconds",
    "message_template",
    "batch_window_seconds",
    "severity_filter",
    "metric_ids_filter",
    "time_window_start",
    "time_window_end",
    "environment_filter",
    "is_active",
)


class UpdateNotificationRuleUsecase:
    def __init__(self, repo: NotificationRuleRepository) -> None:
        self._repo = repo

    async def execute(self, dto: UpdateNotificationRuleInput) -> None:
        rule = await self._repo.get_by_id(dto.rule_id)
        if rule is None:
            msg = f"Notification rule {dto.rule_id} not found"
            raise NotificationRuleNotFoundError(msg)

        assert isinstance(rule, NotificationRule)
        for field in _SCALAR_FIELDS:
            value = getattr(dto, field, None)
            if value is not None:
                setattr(rule, field, value)

        rule.updated_at = datetime.now(UTC)
        await self._repo.save(rule)
