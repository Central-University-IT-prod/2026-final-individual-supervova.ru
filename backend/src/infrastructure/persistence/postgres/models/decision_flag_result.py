import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.decision import DecisionModel
    from src.infrastructure.persistence.postgres.models.variant import VariantModel


class DecisionFlagResultModel(Base):
    __tablename__ = "decision_flag_results"

    decision_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("decisions.id", ondelete="CASCADE"),
    )
    feature_flag_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("feature_flags.id", ondelete="CASCADE"),
    )
    value: Mapped[dict[str, Any] | list[Any] | str | bool | int] = mapped_column(JSONB)
    experiment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("experiments.id", ondelete="SET NULL"),
        nullable=True,
    )
    variant_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("variants.id", ondelete="SET NULL"),
        nullable=True,
    )

    decision: Mapped["DecisionModel"] = relationship(back_populates="flag_results")
    variant: Mapped["VariantModel | None"] = relationship()
