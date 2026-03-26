from src.domain.common.exceptions import DomainError


class InvalidReportDataError(DomainError):
    pass


class ReportNotFoundError(DomainError):
    pass
