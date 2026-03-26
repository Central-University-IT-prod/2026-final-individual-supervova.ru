from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class CreateEventInput:
    key: str
    name: str
    description: str | None = None


@dataclass(frozen=True)
class CreateEventOutput:
    id: UUID
    key: str
    name: str
    description: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
