import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.infrastructure.persistence.postgres.models.base import Base

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.models.user import UserModel


class UserApproverGroupModel(Base):
    __tablename__ = "user_approver_groups"
    __table_args__ = (
        UniqueConstraint(
            "experimenter_id",
            "approver_id",
            name="uq_user_approver_groups_experimenter_approver",
        ),
    )

    experimenter_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    approver_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    experimenter: Mapped["UserModel"] = relationship(
        back_populates="approver_group",
        foreign_keys=[experimenter_id],
    )
    approver: Mapped["UserModel"] = relationship(
        foreign_keys=[approver_id],
    )
