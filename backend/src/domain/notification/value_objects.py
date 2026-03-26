from __future__ import annotations

from enum import StrEnum


class NotificationChannelType(StrEnum):
    TELEGRAM = "telegram"
    SLACK = "slack"
    EMAIL = "email"


class NotificationTrigger(StrEnum):
    EXPERIMENT_SUBMITTED_FOR_REVIEW = "experiment_submitted_for_review"
    EXPERIMENT_APPROVED = "experiment_approved"
    EXPERIMENT_STARTED = "experiment_started"
    EXPERIMENT_PAUSED = "experiment_paused"
    EXPERIMENT_RESUMED = "experiment_resumed"
    EXPERIMENT_COMPLETED = "experiment_completed"
    EXPERIMENT_ARCHIVED = "experiment_archived"
    EXPERIMENT_REJECTED = "experiment_rejected"
    GUARDRAIL_TRIGGERED = "guardrail_triggered"


class NotificationSeverity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


TRIGGER_SEVERITY_MAP: dict[NotificationTrigger, NotificationSeverity] = {
    NotificationTrigger.GUARDRAIL_TRIGGERED: NotificationSeverity.CRITICAL,
    NotificationTrigger.EXPERIMENT_REJECTED: NotificationSeverity.CRITICAL,
    NotificationTrigger.EXPERIMENT_PAUSED: NotificationSeverity.WARNING,
    NotificationTrigger.EXPERIMENT_SUBMITTED_FOR_REVIEW: NotificationSeverity.INFO,
    NotificationTrigger.EXPERIMENT_APPROVED: NotificationSeverity.INFO,
    NotificationTrigger.EXPERIMENT_STARTED: NotificationSeverity.INFO,
    NotificationTrigger.EXPERIMENT_RESUMED: NotificationSeverity.INFO,
    NotificationTrigger.EXPERIMENT_COMPLETED: NotificationSeverity.INFO,
    NotificationTrigger.EXPERIMENT_ARCHIVED: NotificationSeverity.INFO,
}
