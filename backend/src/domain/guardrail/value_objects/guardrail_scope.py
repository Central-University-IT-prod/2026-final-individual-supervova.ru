from enum import StrEnum


class GuardrailScope(StrEnum):
    PER_VARIANT = "per_variant"
    PER_EXPERIMENT = "per_experiment"
