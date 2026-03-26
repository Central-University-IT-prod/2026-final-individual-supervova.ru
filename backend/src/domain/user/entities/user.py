from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from email_validator import EmailNotValidError, validate_email

from src.domain.common.base import BaseEntity
from src.domain.user.exceptions import CantEditApproverFieldsError, InvalidUserDataError
from src.domain.user.value_objects.role import UserRole

if TYPE_CHECKING:
    from src.domain.common.value_objects.hashed_string import HashedString
    from src.domain.user.value_objects.user_id import UserId


USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_-]{3,40}$")


@dataclass
class User(BaseEntity):
    id: UserId | None
    username: str
    email: str
    full_name: str
    hashed_password: HashedString
    roles: set[UserRole]
    is_active: bool = True  # TODO: add everywhere check that user is active
    metadata: dict[str, str] | None = None
    approver_group_ids: set[UserId] = field(default_factory=set)
    default_min_approves: int | None = None

    def __post_init__(self) -> None:
        if not self.roles:
            msg = "User must have at least one role"
            raise InvalidUserDataError(msg)
        self._validate_and_normalize_username()
        self._validate_and_normalize_email()
        self._validate_experimenter_approver_group()

    def _validate_experimenter_approver_group(self) -> None:
        has_approver_fields = bool(self.approver_group_ids) or self.default_min_approves is not None
        if UserRole.EXPERIMENTER not in self.roles:
            if has_approver_fields:
                msg = "Approver group and default_min_approves can only be set for experimenters"
                raise CantEditApproverFieldsError(msg)
            return
        has_group = bool(self.approver_group_ids)
        has_min = self.default_min_approves is not None
        if has_group and not has_min:
            msg = "Experimenter with approver group must have default_min_approves field"
            raise InvalidUserDataError(msg)
        if has_min and not has_group:
            msg = "Experimenter with default_min_approves must have approver group"
            raise InvalidUserDataError(msg)
        if has_min and (
            self.default_min_approves < 1  # type: ignore[operator]
            or self.default_min_approves > len(self.approver_group_ids)  # type: ignore[operator]
        ):
            msg = "default_min_approves must be between 1 and approver group size"
            raise InvalidUserDataError(msg)

    def _validate_and_normalize_username(self) -> None:
        stripped_username = self.username.strip()
        if not re.fullmatch(USERNAME_REGEX, stripped_username):
            msg = (
                "Username must contain "
                "only letters, numbers, hyphens and underscores "
                "and be between 3 and 40 characters long"
            )
            raise InvalidUserDataError(msg)
        self.username = stripped_username

    def _validate_and_normalize_email(self) -> None:
        try:
            email = validate_email(self.email, check_deliverability=False)
            self.email = email.normalized.lower()
        except EmailNotValidError as e:
            raise InvalidUserDataError(str(e)) from None

    def set_roles(self, new_roles: set[UserRole]) -> None:
        if not new_roles:
            msg = "User must have at least one role"
            raise InvalidUserDataError(msg)
        self.roles = set(new_roles)
        self.updated_at = datetime.now(UTC)

    def add_role(self, role: UserRole) -> None:
        self.roles.add(role)
        self.updated_at = datetime.now(UTC)

    def remove_role(self, role: UserRole) -> None:
        self.roles.discard(role)
        if not self.roles:
            msg = "User must have at least one role"
            raise InvalidUserDataError(msg)
        self.updated_at = datetime.now(UTC)

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.now(UTC)

    def update_profile(
        self,
        *,
        full_name: str | None = None,
        metadata: dict[str, str] | None = None,
        username: str | None = None,
    ) -> None:
        if full_name is not None:
            self.full_name = full_name
        if metadata is not None:
            self.metadata = metadata
        if username is not None:
            self.username = username
            self._validate_and_normalize_username()
        self.updated_at = datetime.now(UTC)

    def update_approver_group(
        self,
        *,
        approver_group_ids: set[UserId] | None = None,
        default_min_approves: int | None = None,
    ) -> None:
        if approver_group_ids is not None:
            self.approver_group_ids = set(approver_group_ids)
        if default_min_approves is not None:
            self.default_min_approves = default_min_approves
        self._validate_experimenter_approver_group()
        self.updated_at = datetime.now(UTC)

    def clear_experimenter_config(self) -> None:
        self.approver_group_ids = set()
        self.default_min_approves = None
        self.updated_at = datetime.now(UTC)
