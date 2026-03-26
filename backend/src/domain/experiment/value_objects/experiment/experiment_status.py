from enum import StrEnum


class ExperimentStatus(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


VALID_TRANSITIONS: dict[ExperimentStatus, frozenset[ExperimentStatus]] = {
    ExperimentStatus.DRAFT: frozenset({ExperimentStatus.IN_REVIEW}),
    ExperimentStatus.IN_REVIEW: frozenset(
        {
            ExperimentStatus.APPROVED,
            ExperimentStatus.DRAFT,
            ExperimentStatus.REJECTED,
        }
    ),
    ExperimentStatus.APPROVED: frozenset({ExperimentStatus.RUNNING}),
    ExperimentStatus.REJECTED: frozenset({ExperimentStatus.DRAFT}),
    ExperimentStatus.RUNNING: frozenset(
        {
            ExperimentStatus.PAUSED,
            ExperimentStatus.COMPLETED,
        }
    ),
    ExperimentStatus.PAUSED: frozenset(
        {
            ExperimentStatus.RUNNING,
            ExperimentStatus.COMPLETED,
        }
    ),
    ExperimentStatus.COMPLETED: frozenset({ExperimentStatus.ARCHIVED}),
    ExperimentStatus.ARCHIVED: frozenset(),
}
