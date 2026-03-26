from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity

if TYPE_CHECKING:
    from src.domain.decision.value_objects.decision_id import DecisionId
    from src.domain.decision.value_objects.flag_decision_result import FlagDecisionResult
    from src.domain.decision.value_objects.subject_context import SubjectContext


@dataclass
class Decision(BaseEntity):
    id: DecisionId
    subject: SubjectContext
    flag_results: list[FlagDecisionResult]
