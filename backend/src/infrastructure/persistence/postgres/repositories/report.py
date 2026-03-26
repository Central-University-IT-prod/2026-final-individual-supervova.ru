from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.infrastructure.persistence.postgres.mappers.report import (
    report_entity_to_model,
    report_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.guardrail_trigger import (
    GuardrailTriggerModel,
)
from src.infrastructure.persistence.postgres.models.report import ReportModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.report.entities import Report
    from src.domain.report.value_objects.report_id import ReportId


def _report_load_options() -> list[object]:
    return [
        selectinload(ReportModel.metric_results),
        selectinload(ReportModel.conflict_policy_stats),
    ]


class SqlAlchemyReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, report: Report) -> None:
        model = report_entity_to_model(report)
        await self._session.merge(model)

    async def get_by_id(self, report_id: ReportId) -> Report | None:
        stmt = select(ReportModel).where(ReportModel.id == report_id.value).options(*_report_load_options())
        model = await self._session.scalar(stmt)
        if model is None:
            return None

        triggers = await self._load_triggers(model.experiment_id)
        return report_model_to_entity(model, triggers)

    async def get_by_experiment_id(self, experiment_id: ExperimentId) -> list[Report]:
        stmt = (
            select(ReportModel)
            .where(ReportModel.experiment_id == experiment_id.value)
            .options(*_report_load_options())
            .order_by(ReportModel.created_at.desc())
        )
        result = await self._session.scalars(stmt)
        models = result.all()

        if not models:
            return []

        triggers = await self._load_triggers(experiment_id.value)
        return [report_model_to_entity(m, triggers) for m in models]

    async def _load_triggers(self, experiment_id: object) -> list[GuardrailTriggerModel]:
        stmt = (
            select(GuardrailTriggerModel)
            .where(GuardrailTriggerModel.experiment_id == experiment_id)
            .order_by(GuardrailTriggerModel.triggered_at.desc())
        )
        result = await self._session.scalars(stmt)
        return list(result.all())
