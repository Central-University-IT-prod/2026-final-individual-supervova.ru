from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.experiment.entities.experiment import Experiment
from src.domain.experiment.entities.review import ExperimentReview
from src.domain.experiment.entities.revision import ExperimentRevision
from src.domain.experiment.value_objects import (
    ExperimentId,
    ExperimentStatus,
    ReviewAction,
    ReviewId,
    RevisionId,
    Variant,
)
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects.feature_flag_id import FeatureFlagId
from src.domain.feature_flag.value_objects.flag_value_type import FlagValueType
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.experiment import SqlAlchemyExperimentRepository
from src.infrastructure.persistence.postgres.repositories.experiment_review import (
    SqlAlchemyExperimentReviewRepository,
)
from src.infrastructure.persistence.postgres.repositories.experiment_revision import SqlAlchemyRevisionRepository
from src.infrastructure.persistence.postgres.repositories.feature_flag import SqlAlchemyFeatureFlagRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyExperimentReviewRepository:
    async def _save_prerequisites(self, session: AsyncSession) -> tuple[RevisionId, UserId]:
        user_id = UserId(uuid7())
        approver_id = UserId(uuid7())

        approver = User(
            id=approver_id,
            username="approver",
            email="approver@example.com",
            full_name="Approver User",
            hashed_password=HashedString("hash"),
            roles={UserRole.ADMIN},
        )
        user = User(
            id=user_id,
            username="reviewowner",
            email="reviewowner@example.com",
            full_name="Review Owner",
            hashed_password=HashedString("hash"),
            roles={UserRole.EXPERIMENTER, UserRole.VIEWER},
            approver_group_ids={approver_id},
            default_min_approves=1,
        )
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(approver)
        await session.flush()
        await user_repo.save(user)
        await session.flush()

        flag_id = FeatureFlagId(uuid7())
        flag = FeatureFlag(
            id=flag_id,
            key="review_flag",
            value_type=FlagValueType.STRING,
            default_value="off",
            owner_id=user_id,
        )
        flag_repo = SqlAlchemyFeatureFlagRepository(session)
        await flag_repo.save(flag)
        await session.flush()

        experiment_id = ExperimentId(uuid7())
        experiment = Experiment(
            id=experiment_id,
            feature_flag_id=flag_id,
            owner_id=user_id,
        )
        exp_repo = SqlAlchemyExperimentRepository(session)
        await exp_repo.save(experiment)
        await session.flush()

        revision_id = RevisionId(uuid7())
        revision = ExperimentRevision(
            id=revision_id,
            experiment_id=experiment_id,
            name="Review Revision",
            config_version=1,
            status=ExperimentStatus.DRAFT,
            audience_share=Decimal("1.0"),
            variants=[
                Variant(name="control", value="off", weight=Decimal("1.0"), is_control=True),
            ],
        )
        rev_repo = SqlAlchemyRevisionRepository(session)
        await rev_repo.save(revision)
        await session.flush()

        return revision_id, approver_id

    async def test_save_and_get_by_revision_id(self, test_session: AsyncSession) -> None:
        revision_id, approver_id = await self._save_prerequisites(test_session)

        repo = SqlAlchemyExperimentReviewRepository(test_session)
        review = ExperimentReview(
            id=ReviewId(uuid7()),
            experiment_revision_id=revision_id,
            action=ReviewAction.APPROVED,
            approver_id=approver_id,
            comment="Looks good",
        )

        await repo.save(review)
        await test_session.flush()

        found = await repo.get_by_revision_id(revision_id)

        assert len(found) == 1
        assert found[0].action == ReviewAction.APPROVED
        assert found[0].comment == "Looks good"

    async def test_count_approvals_for_revision(self, test_session: AsyncSession) -> None:
        revision_id, approver_id = await self._save_prerequisites(test_session)

        repo = SqlAlchemyExperimentReviewRepository(test_session)

        approver2_id = UserId(uuid7())
        approver2 = User(
            id=approver2_id,
            username="approver2",
            email="approver2@example.com",
            full_name="Approver Two",
            hashed_password=HashedString("hash"),
            roles={UserRole.ADMIN},
        )
        approver3_id = UserId(uuid7())
        approver3 = User(
            id=approver3_id,
            username="approver3",
            email="approver3@example.com",
            full_name="Approver Three",
            hashed_password=HashedString("hash"),
            roles={UserRole.ADMIN},
        )
        user_repo = SqlAlchemyUserRepository(test_session)
        await user_repo.save(approver2)
        await user_repo.save(approver3)
        await test_session.flush()

        review_approved_1 = ExperimentReview(
            id=ReviewId(uuid7()),
            experiment_revision_id=revision_id,
            action=ReviewAction.APPROVED,
            approver_id=approver_id,
            comment=None,
        )
        review_approved_2 = ExperimentReview(
            id=ReviewId(uuid7()),
            experiment_revision_id=revision_id,
            action=ReviewAction.APPROVED,
            approver_id=approver2_id,
            comment=None,
        )
        review_rejected = ExperimentReview(
            id=ReviewId(uuid7()),
            experiment_revision_id=revision_id,
            action=ReviewAction.REQUEST_CHANGES,
            approver_id=approver3_id,
            comment="Needs changes",
        )

        await repo.save(review_approved_1)
        await repo.save(review_approved_2)
        await repo.save(review_rejected)
        await test_session.flush()

        count = await repo.count_approvals_for_revision(revision_id)

        assert count == 2
