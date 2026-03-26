from enum import StrEnum


class ConflictPolicy(StrEnum):
    MUTUAL_EXCLUSION = "mutual_exclusion"
    PRIORITY_TIERS = "priority_tiers"
    BID_BASED = "bid_based"
