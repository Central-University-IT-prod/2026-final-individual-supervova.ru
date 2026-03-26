from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.notification.entities import NotificationRule
    from src.domain.notification.value_objects import NotificationTrigger


class NotificationRuleRepository(Protocol):
    async def save(self, rule: NotificationRule) -> NotificationRule: ...

    async def get_by_id(self, rule_id: uuid.UUID) -> NotificationRule | None: ...

    async def list_active_by_trigger(
        self,
        trigger: NotificationTrigger,
        experiment_id: uuid.UUID | None,
    ) -> list[NotificationRule]: ...

    async def list_all(self) -> list[NotificationRule]: ...

    async def delete(self, rule_id: uuid.UUID) -> None: ...
