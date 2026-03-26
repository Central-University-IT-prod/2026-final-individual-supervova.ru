from enum import StrEnum


class ReviewAction(StrEnum):
    APPROVED = "approved"
    REQUEST_CHANGES = "request_changes"
    REJECTED = "rejected"
