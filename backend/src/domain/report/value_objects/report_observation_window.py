from dataclasses import dataclass
from datetime import datetime

from src.domain.report.exceptions import InvalidReportDataError


@dataclass(frozen=True)
class ReportObservationWindow:
    from_: datetime
    to: datetime

    def __post_init__(self) -> None:
        if self.from_ >= self.to:
            msg = "Observation window 'from_' must be before 'to'"
            raise InvalidReportDataError(msg)
