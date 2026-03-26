from __future__ import annotations

from typing import TYPE_CHECKING

from src.application.commands.user.update_user_roles.dto import UpdateUserRolesOutput

if TYPE_CHECKING:
    from src.domain.user.entities import User


def entity_to_output(user: User) -> UpdateUserRolesOutput:
    return UpdateUserRolesOutput(
        user_id=user.id,  # type: ignore[arg-type]
        roles=tuple(user.roles),
        default_min_approves=user.default_min_approves,
        approver_group_ids=tuple(user.approver_group_ids),
    )
