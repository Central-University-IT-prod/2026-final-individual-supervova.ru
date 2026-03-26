from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.common.value_objects.value_type import ValueType
from src.infrastructure.persistence.postgres.models.base import Base


class EventModel(Base):
    __tablename__ = "events"

    key: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    description: Mapped[str | None]
    is_archived: Mapped[bool] = mapped_column(default=False)
    required_params: Mapped[dict[str, ValueType] | None] = mapped_column(JSONB, default=None)
