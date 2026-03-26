from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.conflict_domain.repository import ConflictDomainRepository
from src.domain.decision.repository import DecisionRepository
from src.domain.event.repository import EventRepository
from src.domain.experiment.repository import ExperimentRepository, ExperimentReviewRepository, RevisionRepository
from src.domain.feature_flag.repository import FeatureFlagRepository
from src.domain.guardrail.repository import GuardrailRepository
from src.domain.metric.repository import MetricRepository
from src.domain.user.repository import RefreshTokenRepository, UserRepository
from src.infrastructure.persistence.postgres.repositories import (
    SqlAlchemyConflictDomainRepository,
    SqlAlchemyDecisionRepository,
    SqlAlchemyEventRepository,
    SqlAlchemyExperimentRepository,
    SqlAlchemyExperimentReviewRepository,
    SqlAlchemyFeatureFlagRepository,
    SqlAlchemyGuardrailRepository,
    SqlAlchemyMetricRepository,
    SqlAlchemyRefreshTokenRepository,
    SqlAlchemyRevisionRepository,
    SqlAlchemyUserRepository,
)


class UserRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_user_repository(self, session: AsyncSession) -> UserRepository:
        return SqlAlchemyUserRepository(session)


class RefreshTokenRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_refresh_token_repository(self, session: AsyncSession) -> RefreshTokenRepository:
        return SqlAlchemyRefreshTokenRepository(session)


class ExperimentRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_experiment_repository(self, session: AsyncSession) -> ExperimentRepository:
        return SqlAlchemyExperimentRepository(session)


class ExperimentReviewRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_experiment_review_repository(self, session: AsyncSession) -> ExperimentReviewRepository:
        return SqlAlchemyExperimentReviewRepository(session)


class RevisionRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_revision_repository(self, session: AsyncSession) -> RevisionRepository:
        return SqlAlchemyRevisionRepository(session)


class DecisionRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_decision_repository(self, session: AsyncSession) -> DecisionRepository:
        return SqlAlchemyDecisionRepository(session)


class EventRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_event_repository(self, session: AsyncSession) -> EventRepository:
        return SqlAlchemyEventRepository(session)


class FeatureFlagRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_feature_flag_repository(self, session: AsyncSession) -> FeatureFlagRepository:
        return SqlAlchemyFeatureFlagRepository(session)


class GuardrailRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_guardrail_repository(self, session: AsyncSession) -> GuardrailRepository:
        return SqlAlchemyGuardrailRepository(session)


class MetricRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_metric_repository(self, session: AsyncSession) -> MetricRepository:
        return SqlAlchemyMetricRepository(session)


class ConflictDomainRepositoryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_conflict_domain_repository(self, session: AsyncSession) -> ConflictDomainRepository:
        return SqlAlchemyConflictDomainRepository(session)
