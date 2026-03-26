import uuid

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.experiment.value_objects.review.review_action import ReviewAction
from src.infrastructure.persistence.postgres.models.base import Base


class ExperimentReviewModel(Base):
    __tablename__ = "experiment_reviews"

    experiment_revision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("experiment_revisions.id"))
    action: Mapped[ReviewAction]
    approver_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    comment: Mapped[str | None] = mapped_column(Text)
