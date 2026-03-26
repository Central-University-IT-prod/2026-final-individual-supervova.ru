from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.queries.notification.list_rules.dto import NotificationRuleDTO


class ListNotificationRulesQuery(Protocol):
    async def execute(self) -> list[NotificationRuleDTO]: ...
