from enum import StrEnum


class ComputationType(StrEnum):
    COUNT = "count"
    SUM = "sum"
    RATE = "rate"
    AVG = "avg"
    PERCENTILE = "percentile"
    MAX = "max"
    MIN = "min"
