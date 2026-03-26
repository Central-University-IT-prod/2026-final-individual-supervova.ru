from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

    from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType


@dataclass(frozen=True)
class FeatureFlagOwnerOutput:
    user_id: UUID
    username: str
    email: str
    full_name: str


@dataclass(frozen=True)
class GetFeatureFlagOutput:
    id: UUID
    key: str
    value_type: FlagValueType
    default_value: Any
    description: str | None
    metadata: dict[str, Any] | None
    is_archived: bool
    owner_id: UUID | None
    created_at: datetime
    updated_at: datetime

    owner: FeatureFlagOwnerOutput | None = None
