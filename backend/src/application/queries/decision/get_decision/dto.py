from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID


@dataclass(frozen=True)
class FlagDecisionResultOutput:
    flag_key: str
    value: Any
    experiment_id: UUID | None
    variant_name: str | None
    is_experiment_applied: bool


@dataclass(frozen=True)
class GetDecisionOutput:
    decision_id: UUID
    subject_id: str
    subject_attributes: dict[str, Any]
    flags: list[FlagDecisionResultOutput]
    created_at: datetime
    updated_at: datetime
