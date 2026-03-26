from dishka import Provider, Scope, provide

from src.application.commands.conflict_domain.create_conflict_domain.handler import (
    CreateConflictDomainUseCase,
)
from src.application.commands.decision.make_decision.handler import MakeDecisionUseCase
from src.application.commands.event.batch_add_event_occurrences.handler import (
    BatchAddEventOccurrencesUsecase,
)
from src.application.commands.event.create_event.handler import CreateEventUsecase
from src.application.commands.experiment.archive_experiment.handler import ArchiveExperimentUsecase
from src.application.commands.experiment.complete_experiment.handler import CompleteExperimentUsecase
from src.application.commands.experiment.create_experiment.handler import CreateExperimentUsecase
from src.application.commands.experiment.pause_experiment.handler import PauseExperimentUsecase
from src.application.commands.experiment.reopen_experiment.handler import ReopenExperimentUsecase
from src.application.commands.experiment.resume_experiment.handler import ResumeExperimentUsecase
from src.application.commands.experiment.review_experiment.handler import ReviewExperimentUsecase
from src.application.commands.experiment.start_experiment.handler import StartExperimentUsecase
from src.application.commands.experiment.submit_for_review.handler import SubmitForReviewUsecase
from src.application.commands.experiment.update_experiment.handler import UpdateExperimentUsecase
from src.application.commands.feature_flag.archive_feature_flag.handler import (
    ArchiveFeatureFlagUsecase,
)
from src.application.commands.feature_flag.create_feature_flag.handler import (
    CreateFeatureFlagUsecase,
)
from src.application.commands.feature_flag.update_feature_flag.handler import (
    UpdateFeatureFlagUsecase,
)
from src.application.commands.guardrail.archive_guardrail.handler import ArchiveGuardrailUsecase
from src.application.commands.guardrail.create_guardrail.handler import CreateGuardrailUsecase
from src.application.commands.guardrail.update_guardrail.handler import UpdateGuardrailUsecase
from src.application.commands.metric.create_metric.handler import CreateMetricUsecase
from src.application.commands.metric.update_metric.handler import UpdateMetricUsecase
from src.application.commands.report.generate_report.handler import GenerateReportUsecase
from src.application.commands.user.add_approver.handler import AddApproverUsecase
from src.application.commands.user.create_user.handler import CreateUserUsecase
from src.application.commands.user.deactivate_user.handler import DeactivateUserUsecase
from src.application.commands.user.remove_approver.handler import RemoveApproverUsecase
from src.application.commands.user.update_user.handler import UpdateUserUsecase
from src.application.commands.user.update_user_roles.handler import UpdateUserRolesUsecase
from src.application.interfaces.password_hasher import PasswordHasher
from src.application.interfaces.targeting import TargetingRuleParser
from src.application.ports.conflict_stats_computer import ConflictStatsComputer
from src.application.ports.decision_cache import DecisionCache
from src.application.ports.decision_log_writer import DecisionLogWriter
from src.application.ports.event_occurrence import EventOccurrenceWriter
from src.application.ports.metric_computer import MetricComputer
from src.application.ports.metric_log_writer import MetricLogReader
from src.application.ports.notification_dispatcher import NotificationDispatcher
from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class UserUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_user_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        password_hasher: PasswordHasher,
    ) -> CreateUserUsecase:
        return CreateUserUsecase(uow=uow, password_hasher=password_hasher)

    @provide
    def get_update_user_usecase(self, uow: SqlAlchemyUnitOfWork) -> UpdateUserUsecase:
        return UpdateUserUsecase(uow=uow)

    @provide
    def get_update_user_roles_usecase(self, uow: SqlAlchemyUnitOfWork) -> UpdateUserRolesUsecase:
        return UpdateUserRolesUsecase(uow=uow)

    @provide
    def get_deactivate_user_usecase(self, uow: SqlAlchemyUnitOfWork) -> DeactivateUserUsecase:
        return DeactivateUserUsecase(uow=uow)

    @provide
    def get_add_approver_usecase(self, uow: SqlAlchemyUnitOfWork) -> AddApproverUsecase:
        return AddApproverUsecase(uow=uow)

    @provide
    def get_remove_approver_usecase(self, uow: SqlAlchemyUnitOfWork) -> RemoveApproverUsecase:
        return RemoveApproverUsecase(uow=uow)


class FeatureFlagUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_feature_flag_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> CreateFeatureFlagUsecase:
        return CreateFeatureFlagUsecase(uow=uow)

    @provide
    def get_update_feature_flag_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> UpdateFeatureFlagUsecase:
        return UpdateFeatureFlagUsecase(uow=uow)

    @provide
    def get_archive_feature_flag_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ArchiveFeatureFlagUsecase:
        return ArchiveFeatureFlagUsecase(uow=uow)


class MetricUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_metric_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> CreateMetricUsecase:
        return CreateMetricUsecase(uow=uow)

    @provide
    def get_update_metric_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> UpdateMetricUsecase:
        return UpdateMetricUsecase(uow=uow)


class GuardrailUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_guardrail_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> CreateGuardrailUsecase:
        return CreateGuardrailUsecase(uow=uow)

    @provide
    def get_update_guardrail_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> UpdateGuardrailUsecase:
        return UpdateGuardrailUsecase(uow=uow)

    @provide
    def get_archive_guardrail_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> ArchiveGuardrailUsecase:
        return ArchiveGuardrailUsecase(uow=uow)


class ExperimentUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_experiment_usecase(self, uow: SqlAlchemyUnitOfWork) -> CreateExperimentUsecase:
        return CreateExperimentUsecase(uow=uow)

    @provide
    def get_update_experiment_usecase(self, uow: SqlAlchemyUnitOfWork) -> UpdateExperimentUsecase:
        return UpdateExperimentUsecase(uow=uow)

    @provide
    def get_submit_for_review_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> SubmitForReviewUsecase:
        return SubmitForReviewUsecase(uow=uow, dispatcher=dispatcher)

    @provide
    def get_review_experiment_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> ReviewExperimentUsecase:
        return ReviewExperimentUsecase(uow=uow, dispatcher=dispatcher)

    @provide
    def get_start_experiment_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> StartExperimentUsecase:
        return StartExperimentUsecase(uow=uow, dispatcher=dispatcher)

    @provide
    def get_pause_experiment_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> PauseExperimentUsecase:
        return PauseExperimentUsecase(uow=uow, dispatcher=dispatcher)

    @provide
    def get_resume_experiment_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> ResumeExperimentUsecase:
        return ResumeExperimentUsecase(uow=uow, dispatcher=dispatcher)

    @provide
    def get_complete_experiment_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> CompleteExperimentUsecase:
        return CompleteExperimentUsecase(uow=uow, dispatcher=dispatcher)

    @provide
    def get_reopen_experiment_usecase(self, uow: SqlAlchemyUnitOfWork) -> ReopenExperimentUsecase:
        return ReopenExperimentUsecase(uow=uow)

    @provide
    def get_archive_experiment_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        dispatcher: NotificationDispatcher,
    ) -> ArchiveExperimentUsecase:
        return ArchiveExperimentUsecase(uow=uow, dispatcher=dispatcher)


class EventUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_event_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> CreateEventUsecase:
        return CreateEventUsecase(uow=uow)

    @provide
    def get_batch_add_occurrences_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        occurrence_writer: EventOccurrenceWriter,
        decision_cache: DecisionCache,
    ) -> BatchAddEventOccurrencesUsecase:
        return BatchAddEventOccurrencesUsecase(
            uow=uow,
            occurrence_writer=occurrence_writer,
            decision_cache=decision_cache,
        )


class ConflictDomainUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_create_conflict_domain_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
    ) -> CreateConflictDomainUseCase:
        return CreateConflictDomainUseCase(uow=uow)


class DecisionUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_make_decision_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        decision_cache: DecisionCache,
        decision_log_writer: DecisionLogWriter,
        targeting_rule_parser: TargetingRuleParser,
    ) -> MakeDecisionUseCase:
        return MakeDecisionUseCase(
            uow=uow,
            decision_cache=decision_cache,
            decision_log_writer=decision_log_writer,
            targeting_rule_parser=targeting_rule_parser,
        )


class ReportUseCaseProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_generate_report_usecase(
        self,
        uow: SqlAlchemyUnitOfWork,
        metric_computer: MetricComputer,
        conflict_stats_computer: ConflictStatsComputer,
        metric_log_reader: MetricLogReader,
    ) -> GenerateReportUsecase:
        return GenerateReportUsecase(
            uow=uow,
            metric_computer=metric_computer,
            conflict_stats_computer=conflict_stats_computer,
            metric_log_reader=metric_log_reader,
        )
