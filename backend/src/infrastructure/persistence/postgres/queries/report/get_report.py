from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.application.queries.report.get_report.dto import (
    ConflictPolicyStatsOutput,
    ConflictStatsOutput,
    GetReportOutput,
    GuardrailTriggerOutput,
    MetricDynamicsPointOutput,
    MetricResultOutput,
)
from src.infrastructure.persistence.postgres.models.guardrail_trigger import (
    GuardrailTriggerModel,
)
from src.infrastructure.persistence.postgres.models.report import ReportModel

if TYPE_CHECKING:
    from uuid import UUID

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.application.ports.metric_log_writer import MetricLogReader


class PostgresGetReportQuery:
    def __init__(self, session: AsyncSession, metric_log_reader: MetricLogReader) -> None:
        self._session = session
        self._metric_log_reader = metric_log_reader

    async def execute(self, report_id: UUID) -> GetReportOutput | None:
        stmt = (
            select(ReportModel)
            .where(ReportModel.id == report_id)
            .options(
                selectinload(ReportModel.metric_results),
                selectinload(ReportModel.conflict_policy_stats),
            )
        )
        model = await self._session.scalar(stmt)
        if model is None:
            return None

        triggers = await self._load_triggers(model.experiment_id)

        metric_results = [
            MetricResultOutput(
                metric_id=mr.metric_id,
                variant_id=mr.variant_id,
                value=mr.value,
            )
            for mr in model.metric_results
        ]

        conflict_stats_out: ConflictStatsOutput | None = None
        if model.conflict_policy_stats:
            per_policy = [
                ConflictPolicyStatsOutput(
                    conflict_type=cs.conflict_type.value,
                    win_count=cs.win_count,
                    lose_count=cs.lose_count,
                    win_rate=self._calc_win_rate(cs.win_count, cs.lose_count),
                )
                for cs in model.conflict_policy_stats
            ]
            total_wins = sum(cs.win_count for cs in model.conflict_policy_stats)
            total_losses = sum(cs.lose_count for cs in model.conflict_policy_stats)
            conflict_stats_out = ConflictStatsOutput(
                win_rate=self._calc_win_rate(total_wins, total_losses),
                per_policy=per_policy,
            )

        guardrail_triggers = [
            GuardrailTriggerOutput(
                guardrail_id=t.guardrail_id,
                metric_id=t.metric_id,
                threshold=t.threshold,
                observation_window_seconds=t.observation_window_seconds,
                action=t.action,
                actual_metric_value=t.actual_metric_value,
                triggered_at=t.triggered_at,
            )
            for t in triggers
        ]

        metric_ids = list({mr.metric_id for mr in model.metric_results})
        dynamics_entries = await self._metric_log_reader.read_history(
            experiment_id=model.experiment_id,
            metric_ids=metric_ids,
        )
        metric_dynamics = [
            MetricDynamicsPointOutput(
                metric_id=e.metric_id,
                variant_id=e.variant_id,
                value=e.value,
                computed_at=e.computed_at,
            )
            for e in dynamics_entries
        ]

        return GetReportOutput(
            id=model.id,
            experiment_id=model.experiment_id,
            from_=model.observation_from,
            to=model.observation_to,
            metric_results=metric_results,
            conflict_stats=conflict_stats_out,
            guardrail_triggers=guardrail_triggers,
            metric_dynamics=metric_dynamics,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    async def _load_triggers(self, experiment_id: UUID) -> list[GuardrailTriggerModel]:
        stmt = (
            select(GuardrailTriggerModel)
            .where(GuardrailTriggerModel.experiment_id == experiment_id)
            .order_by(GuardrailTriggerModel.triggered_at.desc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())

    @staticmethod
    def _calc_win_rate(wins: int, losses: int) -> Decimal:
        total = wins + losses
        if total == 0:
            return Decimal(0)
        return Decimal(wins) / Decimal(total)
