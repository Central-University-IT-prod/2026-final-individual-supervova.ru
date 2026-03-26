from src.application.commands.user.authenticate.dto import AuthenticateOutput
from src.domain.user.entities import User


def entity_to_output(
    user: User,
    access_token: str,
    refresh_token: str,
) -> AuthenticateOutput:
    return AuthenticateOutput(
        access_token=access_token,
        refresh_token=refresh_token,
        user_id=user.id,  # type: ignore[arg-type]
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        roles=tuple(user.roles),
        approver_group_ids=tuple(user.approver_group_ids),
        default_min_approves=user.default_min_approves,
        created_at=user.created_at,
    )
