import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.application.ports.metric_computer import MetricComputer
from src.application.ports.metric_log_writer import MetricLogEntry, MetricLogWriter
from src.application.ports.metric_refresher import MetricRefresher
from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope
from src.domain.metric.entities import Metric
from src.infrastructure.persistence.postgres.mappers.metric import metric_model_to_entity
from src.infrastructure.persistence.postgres.models.experiment_revision import (
    ExperimentRevisionModel,
)
from src.infrastructure.persistence.postgres.models.metric import MetricModel


class SqlAlchemyMetricRefresher(MetricRefresher):
    def __init__(
        self,
        session: AsyncSession,
        metric_computer: MetricComputer,
        metric_log_writer: MetricLogWriter,
    ) -> None:
        self._session = session
        self._metric_computer = metric_computer
        self._metric_log_writer = metric_log_writer

    async def refresh_metrics_for_running_experiments(self) -> None:
        revisions = await self._load_running_revisions()
        if not revisions:
            return

        metric_map = await self._load_metrics(revisions)
        if not metric_map:
            return

        now = datetime.now(UTC)

        for scope in (GuardrailScope.PER_VARIANT, GuardrailScope.PER_EXPERIMENT):
            group_by_variant = scope == GuardrailScope.PER_VARIANT
            windows = self._group_by_window(revisions, scope)

            for window_seconds, (experiment_ids, metric_ids) in windows.items():
                metrics = [metric_map[mid] for mid in metric_ids if mid in metric_map]
                if not metrics:
                    continue

                start = now - timedelta(seconds=window_seconds)
                for exp_id in experiment_ids:
                    computed = await self._metric_computer.compute_for_guardrail(
                        metrics=metrics,
                        start=start,
                        end=now,
                        experiment_id=exp_id,
                        group_by_variant=group_by_variant,
                    )

                    entries = self._build_entries(computed, {exp_id}, now, group_by_variant)
                    if entries:
                        await self._metric_log_writer.write(entries)

    async def _load_running_revisions(self) -> list[ExperimentRevisionModel]:
        stmt = (
            select(ExperimentRevisionModel)
            .where(ExperimentRevisionModel.status == ExperimentStatus.RUNNING)
            .options(selectinload(ExperimentRevisionModel.guardrails))
        )
        result = await self._session.scalars(stmt)
        return [r for r in result.all() if r.guardrails]

    async def _load_metrics(
        self,
        revisions: list[ExperimentRevisionModel],
    ) -> dict[uuid.UUID, Metric]:
        metric_ids = {g.metric_id for r in revisions for g in r.guardrails}
        stmt = (
            select(MetricModel).where(MetricModel.id.in_(metric_ids)).options(selectinload(MetricModel.required_events))
        )
        models = (await self._session.scalars(stmt)).all()
        return {m.id: metric_model_to_entity(m) for m in models}

    @staticmethod
    def _group_by_window(
        revisions: list[ExperimentRevisionModel],
        scope: GuardrailScope,
    ) -> dict[int, tuple[set[uuid.UUID], set[uuid.UUID]]]:
        """Group by observation_window_seconds.

        Returns {window_seconds: (experiment_ids, metric_ids)}.
        """
        windows: dict[int, tuple[set[uuid.UUID], set[uuid.UUID]]] = defaultdict(
            lambda: (set(), set()),
        )
        for rev in revisions:
            for guardrail in rev.guardrails:
                if guardrail.scope != scope:
                    continue
                exp_ids, m_ids = windows[guardrail.observation_window_seconds]
                exp_ids.add(rev.experiment_id)
                m_ids.add(guardrail.metric_id)
        return dict(windows)

    @staticmethod
    def _build_entries(
        computed: dict[str, dict[str, dict[object, object]]],
        relevant_experiment_ids: set[uuid.UUID],
        now: datetime,
        group_by_variant: bool,
    ) -> list[MetricLogEntry]:
        entries: list[MetricLogEntry] = []
        for exp_id_str, variants in computed.items():
            exp_id = uuid.UUID(exp_id_str)
            if exp_id not in relevant_experiment_ids:
                continue
            for variant_key, metric_values in variants.items():
                variant_id: uuid.UUID | None = None
                if group_by_variant:
                    try:
                        variant_id = uuid.UUID(variant_key)
                    except ValueError:
                        variant_id = None

                for metric_id, value in metric_values.items():
                    entries.append(
                        MetricLogEntry(
                            experiment_id=exp_id,
                            variant_id=variant_id,
                            metric_id=metric_id.value,
                            value=value,
                            computed_at=now,
                        ),
                    )
        return entries
