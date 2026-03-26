from enum import StrEnum


class ExperimentInclude(StrEnum):
    OWNER = "owner"
    METRICS = "metrics"
    GUARDRAILS = "guardrails"
    CONFLICT_DOMAINS = "conflict_domains"
    FEATURE_FLAG = "feature_flag"
