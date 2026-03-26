from __future__ import annotations

import uuid
from datetime import time

from pydantic import BaseModel

from src.domain.notification.value_objects import NotificationChannelType, NotificationTrigger


class CreateNotificationRuleInput(BaseModel):
    name: str
    triggers: list[NotificationTrigger]
    channel_type: NotificationChannelType
    recipient: str
    experiment_id: uuid.UUID | None = None
    rate_limit_seconds: int = 0
    message_template: str | None = None
    batch_window_seconds: int | None = None
    severity_filter: list[str] | None = None
    metric_ids_filter: list[uuid.UUID] | None = None
    time_window_start: time | None = None
    time_window_end: time | None = None
    environment_filter: list[str] | None = None
    is_active: bool = True
