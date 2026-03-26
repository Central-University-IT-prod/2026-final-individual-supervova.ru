from __future__ import annotations

from typing import TYPE_CHECKING

from src.domain.notification.exceptions import NotificationRuleNotFoundError

if TYPE_CHECKING:
    from src.application.commands.notification.delete_rule.dto import DeleteNotificationRuleInput
    from src.domain.notification.repository import NotificationRuleRepository


class DeleteNotificationRuleUsecase:
    def __init__(self, repo: NotificationRuleRepository) -> None:
        self._repo = repo

    async def execute(self, dto: DeleteNotificationRuleInput) -> None:
        rule = await self._repo.get_by_id(dto.rule_id)
        if rule is None:
            msg = f"Notification rule {dto.rule_id} not found"
            raise NotificationRuleNotFoundError(msg)
        await self._repo.delete(dto.rule_id)
