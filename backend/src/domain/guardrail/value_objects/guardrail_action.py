from enum import StrEnum


class GuardrailAction(StrEnum):
    PAUSE = "pause"
    ROLLBACK_TO_CONTROL = "rollback_to_control"
