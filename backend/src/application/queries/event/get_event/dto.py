from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class GetEventOutput:
    id: UUID
    key: str
    name: str
    description: str | None
    is_archived: bool
    required_params: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime
