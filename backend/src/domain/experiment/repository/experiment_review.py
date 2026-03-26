from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain.experiment.entities import ExperimentReview
    from src.domain.experiment.value_objects import RevisionId


class ExperimentReviewRepository(Protocol):
    async def save(self, review: ExperimentReview) -> None: ...

    async def count_approvals_for_revision(self, revision_id: RevisionId) -> int: ...

    async def get_by_revision_id(self, revision_id: RevisionId) -> Sequence[ExperimentReview]: ...
