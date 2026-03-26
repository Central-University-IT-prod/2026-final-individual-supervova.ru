from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    EXPERIMENTER = "experimenter"
    APPROVER = "approver"
    VIEWER = "viewer"
