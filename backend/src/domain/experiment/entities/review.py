from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.domain.common.base import BaseEntity

if TYPE_CHECKING:
    from src.domain.experiment.value_objects import ReviewAction, ReviewId, RevisionId
    from src.domain.user.value_objects.user_id import UserId


@dataclass
class ExperimentReview(BaseEntity):
    id: ReviewId | None
    experiment_revision_id: RevisionId
    action: ReviewAction
    approver_id: UserId
    comment: str | None

    def __post_init__(self) -> None:
        if self.comment is not None:
            stripped_comment = self.comment.strip()
            if not stripped_comment:
                self.comment = None
            else:
                self.comment = stripped_comment
