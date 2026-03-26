from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence

    from src.domain.user.entities import User
    from src.domain.user.value_objects.permission import Permission
    from src.domain.user.value_objects.user_active_check_result import UserActiveCheckResult
    from src.domain.user.value_objects.user_id import UserId


class UserRepository(Protocol):
    async def save(self, user: User) -> None: ...

    async def get_by_id(self, user_id: UserId) -> User | None: ...

    async def get_by_username(self, username: str) -> User | None: ...

    async def get_by_ids(self, ids: Sequence[UserId]) -> Sequence[User]: ...

    async def check_active(self, ids: Sequence[UserId]) -> UserActiveCheckResult: ...

    async def ensure_permission(self, user_id: UserId, permission: Permission) -> None: ...

    async def ensure_approver(self, initiator_id: UserId, owner_id: UserId) -> int: ...

    async def validate_group(self, ids: set[UserId]) -> None: ...

    async def get_approvers_with_least_load(self, limit: int) -> Sequence[User]: ...
