from decimal import Decimal
from uuid import UUID

from uuid6 import uuid7

from src.application.commands.report.generate_report.dto import (
    GenerateReportInput,
    GenerateReportOutput,
)
from src.application.commands.report.generate_report.mapper import entity_to_output
from src.application.interfaces.uow import UnitOfWork
from src.application.ports.conflict_stats_computer import ConflictStatsComputer
from src.application.ports.metric_computer import AGGREGATED_VARIANT_KEY, MetricComputer
from src.application.ports.metric_log_writer import MetricLogReader
from src.domain.experiment.exceptions import ExperimentNotFoundError
from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
from src.domain.metric.entities import Metric
from src.domain.report.entities import Report
from src.domain.report.value_objects.metric_result import MetricResult
from src.domain.report.value_objects.report_id import ReportId
from src.domain.report.value_objects.report_observation_window import ReportObservationWindow
from src.domain.user.value_objects.user_id import UserId


class GenerateReportUsecase:
    def __init__(
        self,
        uow: UnitOfWork,
        metric_computer: MetricComputer,
        conflict_stats_computer: ConflictStatsComputer,
        metric_log_reader: MetricLogReader,
    ) -> None:
        self._uow = uow
        self._metric_computer = metric_computer
        self._conflict_stats_computer = conflict_stats_computer
        self._metric_log_reader = metric_log_reader

    async def execute(
        self,
        _initiator_id: UserId,
        dto: GenerateReportInput,
    ) -> GenerateReportOutput:
        experiment_id = ExperimentId(value=dto.experiment_id)

        async with self._uow as uow:
            experiment = await uow.experiments.get_by_id(experiment_id)
            if experiment is None:
                msg = f"Experiment {dto.experiment_id} not found"
                raise ExperimentNotFoundError(msg)

            revision = await uow.experiment_revisions.get_current_revision_by_experiment_id(
                experiment_id,
            )

            metrics: list[Metric] = []
            if revision is not None and revision.metric_ids:
                metrics = list(await uow.metrics.get_by_ids(revision.metric_ids))

            metric_results = await self._compute_metrics(metrics, dto, experiment_id)

            conflict_stats = await self._conflict_stats_computer.compute_conflict_stats(
                experiment_id=experiment_id.value,
                start=dto.from_,
                end=dto.to,
            )

            observation_window = ReportObservationWindow(from_=dto.from_, to=dto.to)

            report = Report(
                id=ReportId(value=uuid7()),
                experiment_id=experiment_id,
                observation_window=observation_window,
                metric_results=metric_results,
                conflict_stats=conflict_stats,
            )

            await uow.reports.save(report)
            await uow.commit()

            full_report = await uow.reports.get_by_id(report.id)  # type: ignore[arg-type]
            if full_report is None:
                full_report = report

        metric_ids = list({mr.metric_id.value for mr in full_report.metric_results})
        dynamics = await self._metric_log_reader.read_history(
            experiment_id=experiment_id.value,
            metric_ids=metric_ids,
        )

        return entity_to_output(full_report, dynamics)

    async def _compute_metrics(
        self,
        metrics: list[Metric],
        dto: GenerateReportInput,
        experiment_id: ExperimentId,
    ) -> list[MetricResult]:
        if not metrics:
            return []

        computed_per_variant = await self._metric_computer.compute_for_period(
            metrics=metrics,
            start=dto.from_,
            end=dto.to,
            experiment_id=experiment_id.value,
            group_by_variant=True,
        )
        computed_aggregate = await self._metric_computer.compute_for_period(
            metrics=metrics,
            start=dto.from_,
            end=dto.to,
            experiment_id=experiment_id.value,
            group_by_variant=False,
        )

        results: list[MetricResult] = []

        for variants in computed_per_variant.values():
            for variant_key, variant_metrics in variants.items():
                if variant_key == AGGREGATED_VARIANT_KEY:
                    continue
                try:
                    variant_uuid: UUID | None = UUID(variant_key)
                except ValueError:
                    variant_uuid = None
                for metric_id, value in variant_metrics.items():
                    sanitized = _sanitize(value)
                    results.append(MetricResult(metric_id=metric_id, variant_id=variant_uuid, value=sanitized))

        for variants in computed_aggregate.values():
            agg_metrics = variants.get(AGGREGATED_VARIANT_KEY, {})
            for metric_id, value in agg_metrics.items():
                sanitized = _sanitize(value)
                results.append(MetricResult(metric_id=metric_id, variant_id=None, value=sanitized))

        return results


def _sanitize(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, Decimal) and value.is_nan():
        return None
    return value
