from typing import Protocol
from uuid import UUID

from src.application.queries.report.get_report.dto import GetReportOutput


class GetReportQueryHandlerInterface(Protocol):
    async def execute(self, report_id: UUID) -> GetReportOutput | None: ...
