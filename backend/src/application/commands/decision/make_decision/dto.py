from dataclasses import dataclass, field
from typing import Any
from uuid import UUID


@dataclass(frozen=True)
class MakeDecisionInput:
    subject_id: str
    flag_keys: list[str]
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FlagDecisionOutput:
    flag_key: str
    value: Any
    is_experiment_applied: bool
    status: str
    experiment_id: UUID | None = None
    variant_name: str | None = None


@dataclass(frozen=True)
class MakeDecisionOutput:
    decision_id: UUID
    subject_id: str
    flags: list[FlagDecisionOutput]
