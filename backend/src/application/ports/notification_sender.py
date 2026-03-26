from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from src.domain.notification.value_objects import NotificationSeverity, NotificationTrigger


@dataclass
class NotificationMessage:
    trigger: NotificationTrigger
    severity: NotificationSeverity
    experiment_id: str
    experiment_name: str
    metric_name: str
    actual_value: str
    threshold: str
    extra: dict[str, str] = field(default_factory=dict)

    def render(self, template: str | None) -> str:
        ctx: dict[str, str] = {
            "trigger": self.trigger.value,
            "severity": self.severity.value,
            "experiment_id": self.experiment_id,
            "experiment_name": self.experiment_name,
            "metric_name": self.metric_name,
            "actual_value": self.actual_value,
            "threshold": self.threshold,
            **self.extra,
        }
        if template:
            try:
                return template.format_map(ctx)
            except (KeyError, ValueError):
                pass
        return (
            f"[{self.severity.value.upper()}] {self.trigger.value}\n"
            f"Experiment: {self.experiment_name} ({self.experiment_id})\n"
            f"Metric: {self.metric_name}  value={self.actual_value}  threshold={self.threshold}"
        )


class NotificationSender(Protocol):
    async def send(self, recipient: str, text: str) -> None: ...
