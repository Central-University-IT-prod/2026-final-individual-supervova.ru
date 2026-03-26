from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import time

from src.domain.common.base import BaseEntity
from src.domain.notification.value_objects import NotificationChannelType, NotificationTrigger


@dataclass(kw_only=True)
class NotificationRule(BaseEntity):
    id: uuid.UUID | None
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
    is_active: bool = field(default=True)
