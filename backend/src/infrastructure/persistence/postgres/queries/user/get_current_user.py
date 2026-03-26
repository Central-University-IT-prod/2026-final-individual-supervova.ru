from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.application.queries.user.get_current_user.dto import (
    GetCurrentUserOutput,
    UserApproverOutput,
)
from src.application.queries.user.include import UserInclude
from src.domain.user.exceptions.user import UserNotFoundError
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_approver_group import (
    UserApproverGroupModel,
)

if TYPE_CHECKING:
    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


class PostgresGetCurrentUserQuery:
    def __init__(self, uow: SqlAlchemyUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        initiator_id: UserId,
        include: set[UserInclude] | None = None,
    ) -> GetCurrentUserOutput:
        include_set = include or set()

        async with self._uow as uow:
            stmt = select(UserModel).where(UserModel.id == initiator_id.value)

            if UserInclude.ROLES in include_set:
                stmt = stmt.options(selectinload(UserModel.roles))

            stmt = stmt.options(selectinload(UserModel.approver_group))
            if UserInclude.APPROVER_GROUP in include_set:
                stmt = stmt.options(
                    selectinload(UserModel.approver_group).joinedload(
                        UserApproverGroupModel.approver
                    ),
                )

            result = await uow.session.scalars(stmt)
            model = result.first()

        if model is None:
            msg = f"User with id '{initiator_id}' not found"
            raise UserNotFoundError(msg)

        roles: tuple[UserRole, ...] = ()
        if UserInclude.ROLES in include_set:
            roles = tuple(UserRole(role_model.role) for role_model in model.roles)

        approver_group_ids = tuple(
            UserId(ag.approver_id) for ag in model.approver_group
        )

        approver_group = None
        if UserInclude.APPROVER_GROUP in include_set:
            approver_group = [
                UserApproverOutput(
                    user_id=UserId(ag.approver.id),
                    username=ag.approver.username,
                    email=ag.approver.email,
                    full_name=ag.approver.full_name,
                )
                for ag in model.approver_group
            ]

        return GetCurrentUserOutput(
            user_id=UserId(model.id),
            username=model.username,
            email=model.email,
            full_name=model.full_name,
            roles=roles,
            is_active=model.is_active,
            default_min_approves=model.default_min_approves,
            approver_group_ids=approver_group_ids,
            created_at=model.created_at,
            updated_at=model.updated_at,
            approver_group=approver_group,
        )
