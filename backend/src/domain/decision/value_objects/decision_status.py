from enum import StrEnum


class DecisionStatus(StrEnum):
    APPLIED = "applied"
    WIN_MUTUAL = "win_mutual"
    WIN_PRIORITY = "win_priority"
    WIN_BID = "win_bid"
    MUTUAL_CONFLICT_LOST = "mutual_conflict_lost"
    PRIORITY_CONFLICT_LOST = "priority_conflict_lost"
    BID_CONFLICT_LOST = "bid_conflict_lost"
