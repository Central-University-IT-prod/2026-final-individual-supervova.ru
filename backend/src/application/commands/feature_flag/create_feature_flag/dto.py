from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType


@dataclass(frozen=True)
class CreateFeatureFlagInput:
    key: str
    value_type: FlagValueType
    default_value: Any
    owner_id: UUID | None = None
    description: str | None = None
    metadata: dict[str, Any] | None = None


@dataclass(frozen=True)
class CreateFeatureFlagOutput:
    id: UUID
    key: str
    value_type: FlagValueType
    default_value: Any
    owner_id: UUID | None
    description: str | None
    metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime
