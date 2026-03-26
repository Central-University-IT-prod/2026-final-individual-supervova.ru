from unittest.mock import AsyncMock, MagicMock

from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.user.entities import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_active_check_result import (
    UserActiveCheckResult,
)
from src.domain.user.value_objects.user_id import UserId


def make_user_id() -> UserId:
    return UserId(uuid7())


def make_user(
    user_id: UserId | None = None,
    username: str = "alice",
    email: str = "alice@example.com",
    full_name: str = "Alice",
    hashed_password: str = "hash",
    roles: set[UserRole] | None = None,
    *,
    is_active: bool = True,
) -> User:
    if roles is None:
        roles = {UserRole.VIEWER}
    return User(
        id=user_id or make_user_id(),
        username=username,
        email=email,
        full_name=full_name,
        hashed_password=HashedString(hashed_password),
        roles=roles,
        is_active=is_active,
        metadata=None,
    )


def make_admin_user() -> User:
    return User(
        id=make_user_id(),
        username="admin",
        email="admin@example.com",
        full_name="Admin User",
        hashed_password=HashedString("hash"),
        roles={UserRole.ADMIN},
        metadata=None,
    )


def make_experimenter_user(
    *,
    approver_group_ids: set[UserId] | None = None,
    default_min_approves: int | None = 1,
) -> User:
    aid = make_user_id()
    ids = approver_group_ids or {aid}
    return User(
        id=make_user_id(),
        username="experimenter",
        email="exp@example.com",
        full_name="Experimenter",
        hashed_password=HashedString("hash"),
        roles={UserRole.EXPERIMENTER},
        metadata=None,
        approver_group_ids=ids,
        default_min_approves=default_min_approves or 1,
    )


def mock_uow() -> MagicMock:
    uow = MagicMock()
    uow.users = MagicMock()
    uow.users.get_by_id = AsyncMock()
    uow.users.exists = AsyncMock(return_value=False)
    uow.users.get_roles_by_user_id = AsyncMock(return_value=None)
    uow.users.get_by_username = AsyncMock()
    uow.users.save = AsyncMock()
    uow.users.get_by_ids = AsyncMock(return_value=[])
    uow.users.ensure_permission = AsyncMock(return_value=None)
    uow.users.check_active = AsyncMock(
        return_value=UserActiveCheckResult(active_ids=(), inactive_ids=(), not_found_ids=()),
    )
    uow.users.ensure_approver = AsyncMock(return_value=1)
    uow.users.validate_group = AsyncMock(return_value=None)
    uow.users.get_approvers_with_least_load = AsyncMock(return_value=[])
    uow.reports = MagicMock()
    uow.reports.save = AsyncMock()
    uow.reports.get_by_id = AsyncMock(return_value=None)
    uow.reports.get_by_experiment_id = AsyncMock(return_value=[])
    uow.refresh_tokens = MagicMock()
    uow.refresh_tokens.save = AsyncMock()
    uow.refresh_tokens.get_by_token_hash = AsyncMock()
    uow.flush = AsyncMock()
    uow.commit = AsyncMock()
    uow.rollback = AsyncMock()
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)
    return uow


def mock_permission_checker_on_uow(
    uow: MagicMock,
    *,
    ok: bool = True,
) -> None:
    if ok:
        uow.users.ensure_permission = AsyncMock(return_value=None)
    else:
        from src.domain.user.exceptions.permission import NotEnoughPermissionError

        uow.users.ensure_permission = AsyncMock(side_effect=NotEnoughPermissionError("no permission"))


def mock_user_active_checker_on_uow(
    uow: MagicMock,
    *,
    ok: bool = True,
    active_ids: tuple[UserId, ...] = (),
    inactive_ids: tuple[UserId, ...] = (),
    not_found_ids: tuple[UserId, ...] = (),
) -> None:
    if ok:
        result = UserActiveCheckResult(active_ids=active_ids, inactive_ids=(), not_found_ids=())
    else:
        result = UserActiveCheckResult(active_ids=active_ids, inactive_ids=inactive_ids, not_found_ids=not_found_ids)
    uow.users.check_active = AsyncMock(return_value=result)
