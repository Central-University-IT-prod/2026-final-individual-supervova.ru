from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from src.domain.experiment.value_objects.review.review_action import ReviewAction
from src.domain.user.exceptions.permission import NotEnoughPermissionError
from src.domain.user.exceptions.user import (
    ApproversNotFoundError,
    InactiveUserError,
    UserIsNotApproverError,
    UserNotFoundError,
)
from src.domain.user.policies import UserPermissionPolicy
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_active_check_result import UserActiveCheckResult
from src.infrastructure.persistence.postgres.mappers.user import (
    user_entity_to_model,
    user_model_to_entity,
)
from src.infrastructure.persistence.postgres.models.experiment_review import ExperimentReviewModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_approver_group import UserApproverGroupModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from src.domain.user.entities.user import User
    from src.domain.user.value_objects.permission import Permission
    from src.domain.user.value_objects.user_id import UserId


def _user_load_options() -> list[object]:
    return [
        selectinload(UserModel.roles),
        selectinload(UserModel.approver_group),
    ]


class SqlAlchemyUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, user: User) -> None:
        from sqlalchemy import delete

        model = user_entity_to_model(user)

        if user.id is not None:
            await self._session.execute(
                delete(UserRoleModel).where(UserRoleModel.user_id == user.id.value)
            )
            await self._session.execute(
                delete(UserApproverGroupModel).where(
                    UserApproverGroupModel.experimenter_id == user.id.value
                )
            )
            await self._session.flush()

        merged = await self._session.merge(model)

        if user.id is None:
            from src.domain.user.value_objects.user_id import UserId

            user.id = UserId(merged.id)

    async def get_by_id(self, user_id: UserId) -> User | None:
        result = await self._session.scalar(
            select(UserModel).where(UserModel.id == user_id.value).options(*_user_load_options()),
        )
        return user_model_to_entity(result) if result else None

    async def get_by_username(self, username: str) -> User | None:
        result = await self._session.scalar(
            select(UserModel).where(UserModel.username == username).options(*_user_load_options()),
        )
        return user_model_to_entity(result) if result else None

    async def get_by_ids(self, ids: Sequence[UserId]) -> Sequence[User]:
        if not ids:
            return []
        raw_ids = [uid.value for uid in ids]
        stmt = select(UserModel).where(UserModel.id.in_(raw_ids)).options(*_user_load_options())
        result = await self._session.scalars(stmt)
        return [user_model_to_entity(m) for m in result.all()]

    async def check_active(self, ids: Sequence[UserId]) -> UserActiveCheckResult:
        if not ids:
            return UserActiveCheckResult(active_ids=(), inactive_ids=(), not_found_ids=())
        raw_ids = [uid.value for uid in ids]
        stmt = select(UserModel.id, UserModel.is_active).where(UserModel.id.in_(raw_ids))
        result = await self._session.execute(stmt)
        rows = result.all()
        found_map = {row.id: row.is_active for row in rows}
        active: list[UserId] = []
        inactive: list[UserId] = []
        not_found: list[UserId] = []
        for uid in ids:
            if uid.value not in found_map:
                not_found.append(uid)
            elif found_map[uid.value]:
                active.append(uid)
            else:
                inactive.append(uid)
        return UserActiveCheckResult(
            active_ids=tuple(active),
            inactive_ids=tuple(inactive),
            not_found_ids=tuple(not_found),
        )

    async def ensure_permission(self, user_id: UserId, permission: Permission) -> None:
        user_stmt = select(UserModel.is_active).where(UserModel.id == user_id.value)
        user_row = await self._session.scalar(user_stmt)
        if user_row is None:
            msg = f"User with id {user_id.value} not found"
            raise UserNotFoundError(msg)
        if not user_row:
            msg = f"User {user_id.value} is inactive"
            raise InactiveUserError(msg)

        stmt = select(UserRoleModel.role).where(UserRoleModel.user_id == user_id.value)
        result = await self._session.scalars(stmt)
        roles = result.all()
        user_roles = frozenset(UserRole(r) for r in roles)
        if not UserPermissionPolicy(user_roles).has_permission(permission):
            msg = f"User {user_id.value} does not have permission {permission}"
            raise NotEnoughPermissionError(msg)

    async def ensure_approver(self, initiator_id: UserId, owner_id: UserId) -> int:
        stmt = select(UserModel).where(UserModel.id == owner_id.value)
        result = await self._session.scalars(stmt)
        owner = result.first()
        if not owner:
            msg = f"Owner {owner_id.value} not found"
            raise ApproversNotFoundError(msg)
        group_stmt = select(UserApproverGroupModel.id).where(
            UserApproverGroupModel.experimenter_id == owner_id.value,
            UserApproverGroupModel.approver_id == initiator_id.value,
        )
        group_result = await self._session.scalar(group_stmt)
        if not group_result:
            msg = f"User {initiator_id.value} is not an approver for this experiment"
            raise UserIsNotApproverError(msg)
        return owner.default_min_approves or 1

    async def validate_group(self, ids: set[UserId]) -> None:
        if not ids:
            return
        raw_ids = [uid.value for uid in ids]
        stmt = select(UserModel.id, UserModel.is_active).where(UserModel.id.in_(raw_ids))
        result = await self._session.execute(stmt)
        rows = {row.id: row.is_active for row in result.all()}

        not_found = [uid for uid in ids if uid.value not in rows]
        if not_found:
            values = [uid.value for uid in not_found]
            msg = f"Approvers not found: {values}"
            raise ApproversNotFoundError(msg)

        inactive = [uid for uid in ids if not rows.get(uid.value, True)]
        if inactive:
            values = [uid.value for uid in inactive]
            msg = f"Approvers are inactive: {values}"
            raise InactiveUserError(msg, inactive_values=values)

        role_stmt = select(UserRoleModel.user_id).where(
            UserRoleModel.user_id.in_(raw_ids),
            UserRoleModel.role == UserRole.APPROVER.value,
        )
        role_result = await self._session.scalars(role_stmt)
        approver_ids = set(role_result.all())
        not_approver_ids = set(raw_ids) - approver_ids
        if not_approver_ids:
            msg = f"Users {not_approver_ids} are not approvers"
            raise UserIsNotApproverError(msg)

    async def get_approvers_with_least_load(self, limit: int) -> Sequence[User]:
        approve_count = (
            func.count(ExperimentReviewModel.id)
            .filter(ExperimentReviewModel.action == ReviewAction.APPROVED)
            .label("approve_count")
        )

        approver_user_ids = (
            select(UserRoleModel.user_id).where(UserRoleModel.role == UserRole.APPROVER.value).scalar_subquery()
        )

        stmt = (
            select(UserModel, approve_count)
            .outerjoin(ExperimentReviewModel, ExperimentReviewModel.approver_id == UserModel.id)
            .where(
                UserModel.is_active.is_(True),
                UserModel.id.in_(approver_user_ids),
            )
            .group_by(UserModel.id)
            .order_by(approve_count.asc())
            .limit(limit)
            .options(*_user_load_options())
        )

        result = await self._session.execute(stmt)
        return [user_model_to_entity(row[0]) for row in result.all()]
