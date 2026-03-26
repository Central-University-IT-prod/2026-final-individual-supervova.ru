from typing import TYPE_CHECKING, Any

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.decision_flag_result import (
        DecisionFlagResultModel,
    )


class DecisionModel(Base):
    __tablename__ = "decisions"

    subject_id: Mapped[str] = mapped_column(String, index=True)
    subject_attributes: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    flag_results: Mapped[list["DecisionFlagResultModel"]] = relationship(
        back_populates="decision",
        cascade="all, delete-orphan",
    )
