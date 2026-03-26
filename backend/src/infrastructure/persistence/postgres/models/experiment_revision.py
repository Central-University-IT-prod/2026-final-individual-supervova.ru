import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.many_to_many_tables import (
    revision_guardrails,
    revision_metrics,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel
    from src.infrastructure.persistence.postgres.models.metric import MetricModel
    from src.infrastructure.persistence.postgres.models.targeting_rule import (
        TargetingRuleModel,
    )
    from src.infrastructure.persistence.postgres.models.variant import VariantModel


class ExperimentRevisionModel(Base):
    __tablename__ = "experiment_revisions"

    experiment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("experiments.id"),
    )
    name: Mapped[str]
    config_version: Mapped[int]
    status: Mapped[ExperimentStatus]
    audience_share: Mapped[Decimal]
    description: Mapped[str | None]
    is_rolling_back: Mapped[bool] = mapped_column(default=False)
    primary_metric_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("metrics.id"),
        nullable=True,
    )

    variants: Mapped[list["VariantModel"]] = relationship(
        back_populates="revision",
        cascade="all, delete-orphan",
    )
    targeting_rule: Mapped["TargetingRuleModel | None"] = relationship(
        back_populates="revision",
        uselist=False,
        cascade="all, delete-orphan",
    )
    metrics: Mapped[list["MetricModel"]] = relationship(
        secondary=revision_metrics,
    )
    guardrails: Mapped[list["GuardrailModel"]] = relationship(
        secondary=revision_guardrails,
    )
