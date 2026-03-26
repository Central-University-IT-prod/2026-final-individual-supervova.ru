from __future__ import annotations

import uuid
from datetime import datetime, time

from pydantic import BaseModel

from src.domain.notification.value_objects import NotificationChannelType, NotificationTrigger


class NotificationRuleDTO(BaseModel):
    id: uuid.UUID
    name: str
    triggers: list[NotificationTrigger]
    channel_type: NotificationChannelType
    recipient: str
    experiment_id: uuid.UUID | None
    rate_limit_seconds: int
    message_template: str | None
    batch_window_seconds: int | None
    severity_filter: list[str] | None
    metric_ids_filter: list[uuid.UUID] | None
    time_window_start: time | None
    time_window_end: time | None
    environment_filter: list[str] | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
