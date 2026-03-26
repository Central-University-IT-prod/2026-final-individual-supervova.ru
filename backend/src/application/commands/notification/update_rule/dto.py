from __future__ import annotations

import uuid
from datetime import time

from pydantic import BaseModel

from src.domain.notification.value_objects import NotificationChannelType, NotificationTrigger


class UpdateNotificationRuleInput(BaseModel):
    rule_id: uuid.UUID
    name: str | None = None
    triggers: list[NotificationTrigger] | None = None
    channel_type: NotificationChannelType | None = None
    recipient: str | None = None
    experiment_id: uuid.UUID | None = None
    rate_limit_seconds: int | None = None
    message_template: str | None = None
    batch_window_seconds: int | None = None
    severity_filter: list[str] | None = None
    metric_ids_filter: list[uuid.UUID] | None = None
    time_window_start: time | None = None
    time_window_end: time | None = None
    environment_filter: list[str] | None = None
    is_active: bool | None = None
