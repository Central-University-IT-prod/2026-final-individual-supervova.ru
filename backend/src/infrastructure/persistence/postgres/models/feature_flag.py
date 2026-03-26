import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.user import UserModel


class FeatureFlagModel(Base):
    __tablename__ = "feature_flags"

    key: Mapped[str] = mapped_column(unique=True)
    value_type: Mapped[FlagValueType]
    default_value: Mapped[dict[Any, Any] | list[Any] | str | bool | int] = mapped_column(JSONB)
    description: Mapped[str | None]
    owner_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True, default=None)
    owner: Mapped["UserModel | None"] = relationship()
    flag_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)
    is_archived: Mapped[bool] = mapped_column(default=False)
