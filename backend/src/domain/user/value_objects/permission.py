from enum import StrEnum


class Permission(StrEnum):
    MANAGE_USERS = "manage_users"
    MANAGE_APPROVER_GROUPS = "manage_approver_groups"

    CONFIGURE_REVIEW_RULES = "configure_review_rules"
    MANAGE_FEATURE_FLAGS = "manage_feature_flags"

    CREATE_EXPERIMENTS = "create_experiments"
    MANAGE_EXPERIMENTS = "manage_experiments"  # TODO: think about deletion
    SUBMIT_FOR_REVIEW = "submit_for_review"
    REVIEW_EXPERIMENTS = "review_experiments"
    APPROVE_EXPERIMENTS = "approve_experiments"
    REJECT_EXPERIMENTS = "reject_experiments"
    VIEW_EXPERIMENTS = "view_experiments"

    VIEW_REPORTS = "view_reports"

    MANAGE_EVENT_TYPES = "manage_event_types"
    VIEW_EVENT_TYPES = "view_event_types"

    MANAGE_METRICS = "manage_metrics"
    VIEW_METRICS = "view_metrics"
