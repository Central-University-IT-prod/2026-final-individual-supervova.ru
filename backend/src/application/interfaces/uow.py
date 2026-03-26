from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.conflict_domain.repository import ConflictDomainRepository
    from src.domain.decision.repository import DecisionRepository
    from src.domain.event.repository import EventRepository
    from src.domain.experiment.repository import (
        ExperimentRepository,
        ExperimentReviewRepository,
        RevisionRepository,
    )
    from src.domain.feature_flag.repository import FeatureFlagRepository
    from src.domain.guardrail.repository import GuardrailRepository
    from src.domain.metric.repository import MetricRepository
    from src.domain.report.repository import ReportRepository
    from src.domain.user.repository import RefreshTokenRepository, UserRepository


class UnitOfWork(Protocol):
    conflict_domains: ConflictDomainRepository
    decisions: DecisionRepository
    events: EventRepository
    experiments: ExperimentRepository
    experiment_revisions: RevisionRepository
    experiment_reviews: ExperimentReviewRepository
    guardrails: GuardrailRepository
    feature_flags: FeatureFlagRepository
    metrics: MetricRepository
    reports: ReportRepository
    refresh_tokens: RefreshTokenRepository
    users: UserRepository

    async def flush(self) -> None: ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...

    async def __aenter__(self) -> UnitOfWork: ...  # noqa: PYI034  # need for type hints

    async def __aexit__(self, *args: object) -> None: ...
