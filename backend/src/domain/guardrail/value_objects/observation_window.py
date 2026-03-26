from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.domain.guardrail.exceptions import InvalidGuardrailDataError

if TYPE_CHECKING:
    from datetime import timedelta

OBSERVATION_WINDOW_MIN_SECONDS = 60


@dataclass(frozen=True)
class ObservationWindow:
    window: timedelta

    def __post_init__(self) -> None:
        if self.window.total_seconds() < OBSERVATION_WINDOW_MIN_SECONDS:
            msg = f"Observation window must be at least {OBSERVATION_WINDOW_MIN_SECONDS} second(s)"
            raise InvalidGuardrailDataError(msg)
