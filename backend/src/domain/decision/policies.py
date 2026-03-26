from __future__ import annotations

from typing import Final


class ParticipationPolicy:
    MAX_CONCURRENT: Final = 3
    COOLDOWN_THRESHOLD: Final = 5
    COOLDOWN_WINDOW_DAYS: Final = 7

    def is_in_cooldown(self, recent_participation_count: int) -> bool:
        return recent_participation_count >= self.COOLDOWN_THRESHOLD

    def remaining_slots(self, active_experiment_count: int) -> int:
        return max(0, self.MAX_CONCURRENT - active_experiment_count)

    def get_allowed_slots(self, active_experiment_count: int, recent_participation_count: int) -> int:
        if self.is_in_cooldown(recent_participation_count):
            return 0
        return self.remaining_slots(active_experiment_count)
