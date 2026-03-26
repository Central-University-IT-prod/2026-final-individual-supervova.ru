from typing import Any

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base
from src.infrastructure.persistence.postgres.models.user_approver_group import (
    UserApproverGroupModel,
)
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel


class UserModel(Base):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    full_name: Mapped[str]
    password_hash: Mapped[str]
    default_min_approves: Mapped[int | None]
    is_active: Mapped[bool] = mapped_column(default=True)
    user_metadata: Mapped[dict[str, Any] | None] = mapped_column(
        "metadata",
        JSONB,
        default=None,
        nullable=True,
    )
    roles: Mapped[list[UserRoleModel]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    approver_group: Mapped[list[UserApproverGroupModel]] = relationship(
        back_populates="experimenter",
        foreign_keys=[UserApproverGroupModel.experimenter_id],
        cascade="all, delete-orphan",
    )
