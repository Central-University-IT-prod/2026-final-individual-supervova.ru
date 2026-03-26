from __future__ import annotations

from src.domain.user.value_objects.permission import Permission
from src.domain.user.value_objects.role import UserRole

USER_PERMISSIONS: frozenset[Permission] = frozenset(
    {Permission.VIEW_EXPERIMENTS, Permission.VIEW_REPORTS, Permission.VIEW_EVENT_TYPES, Permission.VIEW_METRICS}
)

APPROVER_PERMISSIONS: frozenset[Permission] = frozenset(
    {
        Permission.REVIEW_EXPERIMENTS,
        Permission.APPROVE_EXPERIMENTS,
        Permission.REJECT_EXPERIMENTS,
    }
    | USER_PERMISSIONS,
)

EXPERIMENTER_PERMISSIONS: frozenset[Permission] = frozenset(
    {
        Permission.SUBMIT_FOR_REVIEW,
        Permission.MANAGE_FEATURE_FLAGS,  # TODO: think 'bout it
        Permission.CREATE_EXPERIMENTS,
        Permission.MANAGE_EXPERIMENTS,
    }
    | USER_PERMISSIONS,
)

ADMIN_PERMISSIONS: frozenset[Permission] = frozenset(
    {
        Permission.MANAGE_USERS,
        Permission.CONFIGURE_REVIEW_RULES,
        Permission.MANAGE_EXPERIMENTS,
        Permission.MANAGE_FEATURE_FLAGS,
        Permission.MANAGE_EVENT_TYPES,
        Permission.MANAGE_METRICS,
    }
    | USER_PERMISSIONS
    | APPROVER_PERMISSIONS
)

ROLE_PERMISSIONS: dict[UserRole, frozenset[Permission]] = {
    UserRole.ADMIN: ADMIN_PERMISSIONS,
    UserRole.EXPERIMENTER: EXPERIMENTER_PERMISSIONS,
    UserRole.APPROVER: APPROVER_PERMISSIONS,
    UserRole.VIEWER: USER_PERMISSIONS,
}


class UserPermissionPolicy:
    def __init__(self, user_roles: frozenset[UserRole]) -> None:
        self.user_roles = user_roles

    def has_permission(self, permission: Permission) -> bool:
        return any(role in self.user_roles and permission in ROLE_PERMISSIONS[role] for role in ROLE_PERMISSIONS)
