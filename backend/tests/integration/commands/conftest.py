from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from uuid6 import uuid7

from src.domain.experiment.value_objects.experiment.experiment_status import ExperimentStatus
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.guardrail.value_objects.guardrail_action import GuardrailAction
from src.domain.guardrail.value_objects.guardrail_scope import GuardrailScope
from src.domain.metric.value_objects.aggregation_unit import AggregationUnit
from src.domain.metric.value_objects.computation_type import ComputationType
from src.domain.user.value_objects.role import UserRole
from src.infrastructure.persistence.postgres.models.event import EventModel
from src.infrastructure.persistence.postgres.models.experiment import ExperimentModel
from src.infrastructure.persistence.postgres.models.experiment_revision import ExperimentRevisionModel
from src.infrastructure.persistence.postgres.models.feature_flag import FeatureFlagModel
from src.infrastructure.persistence.postgres.models.guardrail import GuardrailModel
from src.infrastructure.persistence.postgres.models.metric import MetricModel
from src.infrastructure.persistence.postgres.models.user import UserModel
from src.infrastructure.persistence.postgres.models.user_approver_group import UserApproverGroupModel
from src.infrastructure.persistence.postgres.models.user_role import UserRoleModel
from src.infrastructure.persistence.postgres.models.variant import VariantModel

if TYPE_CHECKING:
    from uuid import UUID

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork


async def seed_user(
    uow: SqlAlchemyUnitOfWork,
    *,
    username: str = "test_user",
    email: str = "test@example.com",
    password_hash: str = "hashed_password",
    roles: tuple[UserRole, ...] = (UserRole.ADMIN,),
    is_active: bool = True,
    default_min_approves: int | None = None,
) -> UUID:
    async with uow as u:
        user = UserModel(
            username=username,
            email=email,
            full_name=f"Full Name {username}",
            password_hash=password_hash,
            is_active=is_active,
            default_min_approves=default_min_approves,
        )
        u.session.add(user)
        await u.flush()
        for role in roles:
            u.session.add(UserRoleModel(user_id=user.id, role=role.value))
        await u.commit()
        return user.id


async def seed_admin(uow: SqlAlchemyUnitOfWork, *, suffix: str = "") -> UUID:
    tag = uuid7().hex[:12]
    return await seed_user(
        uow,
        username=f"admin{suffix}_{tag}",
        email=f"admin{suffix}_{tag}@example.com",
        roles=(UserRole.ADMIN, UserRole.EXPERIMENTER, UserRole.APPROVER),
    )


async def seed_viewer(uow: SqlAlchemyUnitOfWork, *, suffix: str = "") -> UUID:
    tag = uuid7().hex[:12]
    return await seed_user(
        uow,
        username=f"viewer{suffix}_{tag}",
        email=f"viewer{suffix}_{tag}@example.com",
        roles=(UserRole.VIEWER,),
    )


async def seed_approver(uow: SqlAlchemyUnitOfWork, *, suffix: str = "") -> UUID:
    tag = uuid7().hex[:12]
    return await seed_user(
        uow,
        username=f"approver{suffix}_{tag}",
        email=f"approver{suffix}_{tag}@example.com",
        roles=(UserRole.APPROVER,),
    )


async def seed_experimenter(uow: SqlAlchemyUnitOfWork, *, suffix: str = "") -> UUID:
    tag = uuid7().hex[:12]
    return await seed_user(
        uow,
        username=f"experimenter{suffix}_{tag}",
        email=f"experimenter{suffix}_{tag}@example.com",
        roles=(UserRole.EXPERIMENTER,),
    )


async def seed_experimenter_with_approver(
    uow: SqlAlchemyUnitOfWork,
) -> tuple[UUID, UUID]:
    approver_id = await seed_approver(uow)
    tag = uuid7().hex[:12]
    experimenter_id = await seed_user(
        uow,
        username=f"experimenter_{tag}",
        email=f"experimenter_{tag}@example.com",
        roles=(UserRole.EXPERIMENTER,),
        default_min_approves=1,
    )
    async with uow as u:
        u.session.add(
            UserApproverGroupModel(
                experimenter_id=experimenter_id,
                approver_id=approver_id,
            )
        )
        await u.commit()
    return experimenter_id, approver_id


async def seed_event(
    uow: SqlAlchemyUnitOfWork,
    *,
    key: str = "page_view",
    name: str = "Page View",
    is_archived: bool = False,
) -> EventModel:
    async with uow as u:
        event = EventModel(key=key, name=name, is_archived=is_archived)
        u.session.add(event)
        await u.commit()
        return event


async def seed_feature_flag(
    uow: SqlAlchemyUnitOfWork,
    *,
    owner_id: UUID,
    key: str = "test_flag",
    value_type: FlagValueType = FlagValueType.BOOLEAN,
    default_value: object = False,
) -> FeatureFlagModel:
    async with uow as u:
        flag = FeatureFlagModel(
            key=key,
            value_type=value_type,
            default_value=default_value,
            owner_id=owner_id,
            description="Test flag",
        )
        u.session.add(flag)
        await u.commit()
        return flag


async def seed_metric(
    uow: SqlAlchemyUnitOfWork,
    *,
    event_id: UUID,
    key: str = "test_metric",
    name: str = "Test Metric",
    computation_type: ComputationType = ComputationType.COUNT,
    aggregation_unit: AggregationUnit = AggregationUnit.EVENT,
) -> MetricModel:
    async with uow as u:
        metric = MetricModel(
            key=key,
            name=name,
            computation_type=computation_type,
            aggregation_unit=aggregation_unit,
            event_id=event_id,
        )
        u.session.add(metric)
        await u.commit()
        return metric


async def seed_guardrail(
    uow: SqlAlchemyUnitOfWork,
    *,
    metric_id: UUID,
    threshold: Decimal = Decimal(100),
    observation_window_seconds: int = 86400,
    action: GuardrailAction = GuardrailAction.PAUSE,
) -> GuardrailModel:
    async with uow as u:
        guardrail = GuardrailModel(
            metric_id=metric_id,
            threshold=threshold,
            observation_window_seconds=observation_window_seconds,
            action=action,
            scope=GuardrailScope.PER_VARIANT,
        )
        u.session.add(guardrail)
        await u.commit()
        return guardrail


async def seed_experiment_with_revision(
    uow: SqlAlchemyUnitOfWork,
    *,
    flag_id: UUID,
    owner_id: UUID,
    status: ExperimentStatus = ExperimentStatus.DRAFT,
    name: str = "test_experiment",
    audience_share: Decimal = Decimal("1.0"),
    metric_id: UUID | None = None,
) -> tuple[ExperimentModel, ExperimentRevisionModel]:
    async with uow as u:
        experiment = ExperimentModel(
            feature_flag_id=flag_id,
            owner_id=owner_id,
        )
        u.session.add(experiment)
        await u.flush()

        revision = ExperimentRevisionModel(
            experiment_id=experiment.id,
            name=name,
            config_version=1,
            status=status,
            audience_share=audience_share,
            description="Test experiment",
            primary_metric_id=metric_id,
        )
        u.session.add(revision)
        await u.flush()

        control_variant = VariantModel(
            revision_id=revision.id,
            name="control",
            value=False,
            weight=Decimal("0.5"),
            is_control=True,
        )
        treatment_variant = VariantModel(
            revision_id=revision.id,
            name="treatment",
            value=True,
            weight=Decimal("0.5"),
            is_control=False,
        )
        u.session.add_all([control_variant, treatment_variant])
        await u.commit()

        return experiment, revision
