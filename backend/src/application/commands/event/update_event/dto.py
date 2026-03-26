from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.domain.common.value_objects.unset import UNSET, UnsetType


@dataclass(frozen=True)
class UpdateEventInput:
    name: str | UnsetType = UNSET
    description: str | None | UnsetType = UNSET
    is_archived: bool | UnsetType = UNSET


@dataclass(frozen=True)
class UpdateEventOutput:
    id: UUID
    key: str
    name: str
    description: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
