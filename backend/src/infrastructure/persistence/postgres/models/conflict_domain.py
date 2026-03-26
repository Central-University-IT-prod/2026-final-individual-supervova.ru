from sqlalchemy.orm import Mapped, mapped_column

from src.domain.conflict_domain.value_objects.conflict_policy import ConflictPolicy
from src.infrastructure.persistence.postgres.models.base import Base


class ConflictDomainModel(Base):
    __tablename__ = "conflict_domains"

    name: Mapped[str] = mapped_column(unique=True)
    policy: Mapped[ConflictPolicy]
    description: Mapped[str | None] = mapped_column(default=None)
