import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.experiment_revision import (
        ExperimentRevisionModel,
    )


class TargetingRuleModel(Base):
    __tablename__ = "targeting_rules"

    revision_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiment_revisions.id", ondelete="CASCADE"), unique=True
    )
    raw: Mapped[str] = mapped_column(Text)

    revision: Mapped["ExperimentRevisionModel"] = relationship(back_populates="targeting_rule")
