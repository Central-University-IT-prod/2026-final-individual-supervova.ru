from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.application.ports.notification_sender import NotificationMessage
    from src.domain.notification.value_objects import NotificationTrigger


class NotificationDispatcher(Protocol):
    async def notify(
        self,
        trigger: NotificationTrigger,
        message: NotificationMessage,
        experiment_id: uuid.UUID | None = None,
    ) -> None: ...

    async def flush_batches(self) -> None: ...
