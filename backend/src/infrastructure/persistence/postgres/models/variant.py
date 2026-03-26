import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.experiment_revision import (
        ExperimentRevisionModel,
    )


class VariantModel(Base):
    __tablename__ = "variants"

    revision_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("experiment_revisions.id", ondelete="CASCADE"))
    name: Mapped[str]
    value: Mapped[dict[str, Any] | list[Any] | str | bool | Decimal] = mapped_column(JSONB)
    weight: Mapped[Decimal]
    is_control: Mapped[bool] = mapped_column(default=False)

    revision: Mapped["ExperimentRevisionModel"] = relationship(back_populates="variants")
