from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from src.domain.common.value_objects.unset import UNSET, UnsetType
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType


@dataclass(frozen=True)
class UpdateFeatureFlagInput:
    default_value: Any | UnsetType = UNSET
    description: str | None | UnsetType = UNSET
    metadata: dict[str, Any] | None | UnsetType = UNSET


@dataclass(frozen=True)
class UpdateFeatureFlagOutput:
    id: UUID
    key: str
    value_type: FlagValueType
    default_value: Any
    owner_id: UUID | None
    description: str | None
    metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime
