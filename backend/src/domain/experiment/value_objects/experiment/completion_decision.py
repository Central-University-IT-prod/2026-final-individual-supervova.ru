from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.domain.experiment.value_objects.experiment.completion_reason import (
        CompletionReason,
    )
    from src.domain.experiment.value_objects.experiment.variant import Variant


@dataclass(frozen=True)
class CompletionDecision:
    reason: CompletionReason
    comment: str
    winner_variant: Variant | None = None
