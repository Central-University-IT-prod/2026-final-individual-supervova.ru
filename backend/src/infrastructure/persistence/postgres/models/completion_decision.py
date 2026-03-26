import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.experiment.value_objects.experiment.completion_reason import CompletionReason
from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel
    from src.infrastructure.persistence.postgres.models.variant import VariantModel


class CompletionDecisionModel(Base):
    __tablename__ = "completion_decisions"

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiments.id", ondelete="CASCADE"),
        unique=True,
    )
    reason: Mapped[CompletionReason]
    comment: Mapped[str] = mapped_column(Text)
    winner_variant_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("variants.id", ondelete="SET NULL"),
        nullable=True,
    )

    experiment: Mapped["ExperimentModel"] = relationship(back_populates="completion_decision")
    winner_variant: Mapped["VariantModel | None"] = relationship(lazy="joined")
