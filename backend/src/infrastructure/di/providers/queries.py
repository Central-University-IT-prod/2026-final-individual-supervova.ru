from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.metric_log_writer import MetricLogReader
from src.application.queries.conflict_domain.get_conflict_domain.interface import GetConflictDomainQueryHandlerInterface
from src.application.queries.conflict_domain.list_conflict_domains.interface import (
    ListConflictDomainsQueryHandlerInterface,
)
from src.application.queries.decision.get_decision.interface import GetDecisionQueryHandlerInterface
from src.application.queries.event.get_event.interface import GetEventQueryHandlerInterface
from src.application.queries.event.list_events.interface import ListEventsQueryHandlerInterface
from src.application.queries.experiment.get_experiment.interface import GetExperimentQueryHandlerInterface
from src.application.queries.experiment.list_experiments.interface import ListExperimentsQueryHandlerInterface
from src.application.queries.feature_flag.get_feature_flag.interface import GetFeatureFlagQueryHandlerInterface
from src.application.queries.feature_flag.list_feature_flags.interface import ListFeatureFlagsQueryHandlerInterface
from src.application.queries.guardrail.get_guardrail.interface import GetGuardrailQueryHandlerInterface
from src.application.queries.guardrail.list_guardrails.interface import ListGuardrailsQueryHandlerInterface
from src.application.queries.metric.get_metric.interface import GetMetricQueryHandlerInterface
from src.application.queries.metric.list_metrics.interface import ListMetricsQueryHandlerInterface
from src.application.queries.report.get_report.interface import GetReportQueryHandlerInterface
from src.application.queries.user.get_current_user.interface import GetCurrentUserQueryHandlerInterface
from src.infrastructure.persistence.postgres.queries.conflict_domain.get_conflict_domain import (
    PostgresGetConflictDomainQuery,
)
from src.infrastructure.persistence.postgres.queries.conflict_domain.list_conflict_domains import (
    PostgresListConflictDomainsQuery,
)
from src.infrastructure.persistence.postgres.queries.decision.get_decision import PostgresGetDecisionQuery
from src.infrastructure.persistence.postgres.queries.event.get_event import PostgresGetEventQuery
from src.infrastructure.persistence.postgres.queries.event.list_events import PostgresListEventsQuery
from src.infrastructure.persistence.postgres.queries.experiment.get_experiment import PostgresGetExperimentQuery
from src.infrastructure.persistence.postgres.queries.experiment.list_experiments import PostgresListExperimentsQuery
from src.infrastructure.persistence.postgres.queries.feature_flag.get_feature_flag import PostgresGetFeatureFlagQuery
from src.infrastructure.persistence.postgres.queries.feature_flag.list_feature_flags import (
    PostgresListFeatureFlagsQuery,
)
from src.infrastructure.persistence.postgres.queries.guardrail.get_guardrail import PostgresGetGuardrailQuery
from src.infrastructure.persistence.postgres.queries.guardrail.list_guardrails import PostgresListGuardrailsQuery
from src.infrastructure.persistence.postgres.queries.metric.get_metric import PostgresGetMetricQuery
from src.infrastructure.persistence.postgres.queries.metric.list_metrics import PostgresListMetricsQuery
from src.infrastructure.persistence.postgres.queries.report.get_report import PostgresGetReportQuery
from src.infrastructure.persistence.postgres.queries.user.get_current_user import PostgresGetCurrentUserQuery
from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class ExperimentQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_experiment_query_handler(self, uow: SqlAlchemyUnitOfWork) -> GetExperimentQueryHandlerInterface:
        return PostgresGetExperimentQuery(uow)

    @provide
    def list_experiments_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ListExperimentsQueryHandlerInterface:
        return PostgresListExperimentsQuery(uow)


class FeatureFlagQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_feature_flag_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> GetFeatureFlagQueryHandlerInterface:
        return PostgresGetFeatureFlagQuery(uow)

    @provide
    def list_feature_flags_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ListFeatureFlagsQueryHandlerInterface:
        return PostgresListFeatureFlagsQuery(uow)


class UserQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_current_user_query_handler(self, uow: SqlAlchemyUnitOfWork) -> GetCurrentUserQueryHandlerInterface:
        return PostgresGetCurrentUserQuery(uow)


class DecisionQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_decision_query_handler(self, uow: SqlAlchemyUnitOfWork) -> GetDecisionQueryHandlerInterface:
        return PostgresGetDecisionQuery(uow)


class EventQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_event_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> GetEventQueryHandlerInterface:
        return PostgresGetEventQuery(uow)

    @provide
    def list_events_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ListEventsQueryHandlerInterface:
        return PostgresListEventsQuery(uow)


class MetricQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_metric_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> GetMetricQueryHandlerInterface:
        return PostgresGetMetricQuery(uow)

    @provide
    def list_metrics_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ListMetricsQueryHandlerInterface:
        return PostgresListMetricsQuery(uow)


class ConflictDomainQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_conflict_domain_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> GetConflictDomainQueryHandlerInterface:
        return PostgresGetConflictDomainQuery(uow)

    @provide
    def list_conflict_domains_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ListConflictDomainsQueryHandlerInterface:
        return PostgresListConflictDomainsQuery(uow)


class GuardrailQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_guardrail_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> GetGuardrailQueryHandlerInterface:
        return PostgresGetGuardrailQuery(uow)

    @provide
    def list_guardrails_query_handler(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ListGuardrailsQueryHandlerInterface:
        return PostgresListGuardrailsQuery(uow)


class ReportQueryProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_report_query_handler(
        self,
        session: AsyncSession,
        metric_log_reader: MetricLogReader,
    ) -> GetReportQueryHandlerInterface:
        return PostgresGetReportQuery(session, metric_log_reader)
