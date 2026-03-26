from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from src.domain.experiment.value_objects.experiment.experiment_id import ExperimentId
    from src.domain.report.entities import Report
    from src.domain.report.value_objects.report_id import ReportId


class ReportRepository(Protocol):
    async def save(self, report: Report) -> None: ...

    async def get_by_id(self, report_id: ReportId) -> Report | None: ...

    async def get_by_experiment_id(self, experiment_id: ExperimentId) -> list[Report]: ...
