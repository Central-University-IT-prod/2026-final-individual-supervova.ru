import logging
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.application.ports.guardrail_checker import GuardrailChecker
from src.application.ports.metric_computer import AGGREGATED_VARIANT_KEY
from src.application.ports.metric_log_writer import MetricLogReader
from src.application.ports.notification_dispatcher import NotificationDispatcher
from src.application.ports.notification_sender import NotificationMessage
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope
from src.domain.metric.value_objects.metric_id import MetricId
from src.domain.notification.value_objects import TRIGGER_SEVERITY_MAP, NotificationTrigger
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel
from src.infrastructure.persistence.postgres.models.guardrail_trigger import (
    GuardrailTriggerModel,
)

logger = logging.getLogger(__name__)
_GUARDRAIL_TRIGGER = NotificationTrigger.GUARDRAIL_TRIGGERED

_GuardrailsByMetric = dict[uuid.UUID, list[tuple[uuid.UUID, GuardrailModel]]]


class _GuardrailEvaluation:
    def __init__(self) -> None:
        self.to_pause: set[uuid.UUID] = set()
        self.to_rollback: set[uuid.UUID] = set()
        self.trigger_records: list[GuardrailTriggerModel] = []


class SqlAlchemyGuardrailChecker(GuardrailChecker):
    def __init__(
        self,
        session: AsyncSession,
        metric_log_reader: MetricLogReader,
        dispatcher: NotificationDispatcher | None = None,
    ) -> None:
        self._session = session
        self._metric_log_reader = metric_log_reader
        self._dispatcher = dispatcher

    async def check_active_guardrails(self) -> None:
        revisions = await self._load_running_revisions_with_guardrails()
        if not revisions:
            return

        now = datetime.now(UTC)
        evaluation = _GuardrailEvaluation()

        metric_id_to_guardrails: _GuardrailsByMetric = defaultdict(list)
        experiment_metric_ids: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)

        for rev in revisions:
            for guardrail in rev.guardrails:
                metric_id_to_guardrails[guardrail.metric_id].append(
                    (rev.experiment_id, guardrail),
                )
                experiment_metric_ids[rev.experiment_id].add(guardrail.metric_id)

        for exp_id, metric_ids in experiment_metric_ids.items():
            entries = await self._metric_log_reader.read_latest(
                experiment_id=exp_id,
                metric_ids=list(metric_ids),
            )
            if not entries:
                continue

            for scope in (GuardrailScope.PER_VARIANT, GuardrailScope.PER_EXPERIMENT):
                group_by_variant = scope == GuardrailScope.PER_VARIANT
                result_dict = self._entries_to_result_dict(
                    entries,
                    group_by_variant,
                )

                if group_by_variant:
                    for variant_metrics in result_dict.values():
                        self._check_thresholds(
                            exp_id,
                            variant_metrics,
                            metric_id_to_guardrails,
                            evaluation,
                            now,
                            scope,
                        )
                else:
                    aggregated = result_dict.get(AGGREGATED_VARIANT_KEY)
                    if aggregated:
                        self._check_thresholds(
                            exp_id,
                            aggregated,
                            metric_id_to_guardrails,
                            evaluation,
                            now,
                            scope,
                        )

        await self._apply_evaluation(evaluation, now)
        await self._dispatch_guardrail_notifications(evaluation)

    async def _load_running_revisions_with_guardrails(
        self,
    ) -> list[ExperimentRevisionModel]:
        stmt = (
            select(ExperimentRevisionModel)
            .where(ExperimentRevisionModel.status == ExperimentStatus.RUNNING)
            .options(selectinload(ExperimentRevisionModel.guardrails))
        )
        result = await self._session.scalars(stmt)
        return [r for r in result.all() if r.guardrails]

    @staticmethod
    def _entries_to_result_dict(
        entries: list,
        group_by_variant: bool,
    ) -> dict[str, dict[MetricId, Decimal | None]]:
        """Convert MetricLogEntry list into nested dict.

        Produces ``{variant_id_str: {MetricId: value}}``.
        Entries with ``variant_id IS NULL`` are placed under AGGREGATED_VARIANT_KEY.
        """
        result: dict[str, dict[MetricId, Decimal | None]] = {}
        for entry in entries:
            if group_by_variant:
                if entry.variant_id is None:
                    continue
                variant_key = str(entry.variant_id)
            else:
                if entry.variant_id is not None:
                    continue
                variant_key = AGGREGATED_VARIANT_KEY

            if variant_key not in result:
                result[variant_key] = {}
            result[variant_key][MetricId(entry.metric_id)] = entry.value
        return result

    @staticmethod
    def _check_thresholds(
        exp_id: uuid.UUID,
        computed_metrics: dict[MetricId, Decimal | None],
        metric_id_to_guardrails: _GuardrailsByMetric,
        evaluation: _GuardrailEvaluation,
        now: datetime,
        scope: GuardrailScope,
    ) -> None:
        for metric_id, value in computed_metrics.items():
            if value is None:
                continue

            for g_exp_id, guardrail in metric_id_to_guardrails.get(metric_id.value, []):
                if g_exp_id != exp_id or guardrail.scope != scope:
                    continue
                if value < guardrail.threshold:
                    continue

                evaluation.trigger_records.append(
                    GuardrailTriggerModel(
                        guardrail_id=guardrail.id,
                        experiment_id=exp_id,
                        metric_id=guardrail.metric_id,
                        threshold=guardrail.threshold,
                        observation_window_seconds=guardrail.observation_window_seconds,
                        action=guardrail.action,
                        actual_metric_value=value,
                        triggered_at=now,
                    ),
                )

                if guardrail.action == GuardrailAction.PAUSE:
                    evaluation.to_pause.add(exp_id)
                elif guardrail.action == GuardrailAction.ROLLBACK_TO_CONTROL:
                    evaluation.to_rollback.add(exp_id)

    async def _apply_evaluation(
        self,
        evaluation: _GuardrailEvaluation,
        now: datetime,
    ) -> None:
        for record in evaluation.trigger_records:
            self._session.add(record)

        if evaluation.to_pause:
            stmt_pause = (
                update(ExperimentRevisionModel)
                .where(
                    ExperimentRevisionModel.experiment_id.in_(evaluation.to_pause),
                    ExperimentRevisionModel.status == ExperimentStatus.RUNNING,
                )
                .values(status=ExperimentStatus.PAUSED, updated_at=now)
            )
            await self._session.execute(stmt_pause)

        if evaluation.to_rollback:
            stmt_rollback = (
                update(ExperimentRevisionModel)
                .where(
                    ExperimentRevisionModel.experiment_id.in_(evaluation.to_rollback),
                    ExperimentRevisionModel.status == ExperimentStatus.RUNNING,
                )
                .values(is_rolling_back=True, updated_at=now)
            )
            await self._session.execute(stmt_rollback)

        has_changes = evaluation.trigger_records or evaluation.to_pause or evaluation.to_rollback
        if has_changes:
            await self._session.flush()

    async def _dispatch_guardrail_notifications(self, evaluation: _GuardrailEvaluation) -> None:
        if not self._dispatcher or not evaluation.trigger_records:
            return
        for record in evaluation.trigger_records:
            try:
                await self._dispatcher.notify(
                    trigger=_GUARDRAIL_TRIGGER,
                    message=NotificationMessage(
                        trigger=_GUARDRAIL_TRIGGER,
                        severity=TRIGGER_SEVERITY_MAP[_GUARDRAIL_TRIGGER],
                        experiment_id=str(record.experiment_id),
                        experiment_name="",
                        metric_name=str(record.metric_id),
                        actual_value=str(record.actual_metric_value),
                        threshold=str(record.threshold),
                        extra={
                            "metric_id": str(record.metric_id),
                            "action": record.action.value,
                        },
                    ),
                    experiment_id=record.experiment_id,
                )
            except Exception:
                logger.exception("Guardrail notification dispatch failed for experiment %s", record.experiment_id)
