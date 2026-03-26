import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.many_to_many_tables import (
    experiment_conflict_domains,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.completion_decision import (
        CompletionDecisionModel,
    )
    from src.infrastructure.persistence.postgres.models.conflict_domain import (
        ConflictDomainModel,
    )
    from src.infrastructure.persistence.postgres.models.user import UserModel


class ExperimentModel(Base):
    __tablename__ = "experiments"

    feature_flag_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("feature_flags.id"),
    )
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"),
    )
    owner: Mapped["UserModel"] = relationship()
    priority: Mapped[int] = mapped_column(default=0)
    bid: Mapped[Decimal | None] = mapped_column(default=None)

    completion_decision: Mapped["CompletionDecisionModel | None"] = relationship(
        back_populates="experiment",
        uselist=False,
        cascade="all, delete-orphan",
    )
    conflict_domains: Mapped[list["ConflictDomainModel"]] = relationship(
        secondary=experiment_conflict_domains,
    )
