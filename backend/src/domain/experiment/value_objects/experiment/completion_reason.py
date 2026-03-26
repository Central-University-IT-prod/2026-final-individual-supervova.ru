from enum import StrEnum


class CompletionReason(StrEnum):
    ROLLOUT_WINNER = "rollout_winner"
    ROLLBACK = "rollback"
    NO_EFFECT = "no_effect"
