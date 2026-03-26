from asynch.connection import Connection
from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.ports.conflict_stats_computer import ConflictStatsComputer
from src.application.ports.decision_log_writer import DecisionLogWriter
from src.application.ports.event_occurrence import EventOccurrenceWriter
from src.application.ports.guardrail_checker import GuardrailChecker
from src.application.ports.metric_computer import MetricComputer
from src.application.ports.metric_log_writer import MetricLogReader, MetricLogWriter
from src.application.ports.metric_refresher import MetricRefresher
from src.application.ports.notification_dispatcher import NotificationDispatcher
from src.infrastructure.persistence.clickhouse.conflict_stats_computer import ClickHouseConflictStatsComputer
from src.infrastructure.persistence.clickhouse.decision_log_writer import ClickHouseDecisionLogWriter
from src.infrastructure.persistence.clickhouse.metric_computer import ClickHouseMetricComputer
from src.infrastructure.persistence.clickhouse.metric_log_reader import ClickHouseMetricLogReader
from src.infrastructure.persistence.clickhouse.metric_log_writer import ClickHouseMetricLogWriter
from src.infrastructure.persistence.clickhouse.occurrence_writer import ClickHouseEventOccurrenceWriter
from src.infrastructure.persistence.postgres.gateways.guardrail_checker import (
    SqlAlchemyGuardrailChecker,
)
from src.infrastructure.persistence.postgres.gateways.metric_refresher import (
    SqlAlchemyMetricRefresher,
)


class EventGatewayProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_sqlalchemy_guardrail_checker(
        self,
        session: AsyncSession,
        metric_log_reader: MetricLogReader,
        dispatcher: NotificationDispatcher,
    ) -> GuardrailChecker:
        return SqlAlchemyGuardrailChecker(session, metric_log_reader, dispatcher)

    @provide
    def get_metric_refresher(
        self,
        session: AsyncSession,
        metric_computer: MetricComputer,
        metric_log_writer: MetricLogWriter,
    ) -> MetricRefresher:
        return SqlAlchemyMetricRefresher(session, metric_computer, metric_log_writer)


class ClickHouseGatewayProvider(Provider):
    scope = Scope.REQUEST

    @provide
    def get_decision_log_writer(self, connection: Connection) -> DecisionLogWriter:
        return ClickHouseDecisionLogWriter(connection)

    @provide
    def get_event_occurrence_writer(self, connection: Connection) -> EventOccurrenceWriter:
        return ClickHouseEventOccurrenceWriter(connection)

    @provide
    def get_metric_computer(self, connection: Connection) -> MetricComputer:
        return ClickHouseMetricComputer(connection)

    @provide
    def get_conflict_stats_computer(self, connection: Connection) -> ConflictStatsComputer:
        return ClickHouseConflictStatsComputer(connection)

    @provide
    def get_metric_log_writer(self, connection: Connection) -> MetricLogWriter:
        return ClickHouseMetricLogWriter(connection)

    @provide
    def get_metric_log_reader(self, connection: Connection) -> MetricLogReader:
        return ClickHouseMetricLogReader(connection)
