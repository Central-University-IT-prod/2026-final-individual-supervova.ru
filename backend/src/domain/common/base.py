from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(kw_only=True)
class BaseEntity:
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def _touch(self) -> None:
        self.updated_at = datetime.now(UTC)
