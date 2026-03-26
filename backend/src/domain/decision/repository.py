from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from datetime import datetime

    from src.domain.decision.entities import Decision
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.experiment.value_objects.experiment.revision_id import RevisionId


class DecisionRepository(Protocol):
    async def save(self, decision: Decision) -> None: ...

    async def get_latest_by_subject(self, subject_id: str) -> Decision | None: ...

    async def count_active_participations(self, subject_id: str) -> int: ...

    async def count_recent_participations(self, subject_id: str, since: datetime) -> int: ...

    async def get_active_assignments(self, subject_id: str) -> dict[ExperimentId, RevisionId]: ...
