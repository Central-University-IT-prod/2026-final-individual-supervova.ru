import pytest
from dirty_equals import IsUUID
from sqlalchemy.ext.asyncio import AsyncSession
from uuid6 import uuid7

from src.domain.common.value_objects.hashed_string import HashedString
from src.domain.decision.entities import Decision
from src.domain.decision.value_objects.decision_id import DecisionId
from src.domain.decision.value_objects.flag_decision_result import FlagDecisionResult
from src.domain.decision.value_objects.subject_context import SubjectContext
from src.domain.feature_flag.entities import FeatureFlag
from src.domain.feature_flag.value_objects import FeatureFlagId, FlagValueType
from src.domain.user.entities.user import User
from src.domain.user.value_objects.role import UserRole
from src.domain.user.value_objects.user_id import UserId
from src.infrastructure.persistence.postgres.repositories.decision import SqlAlchemyDecisionRepository
from src.infrastructure.persistence.postgres.repositories.feature_flag import SqlAlchemyFeatureFlagRepository
from src.infrastructure.persistence.postgres.repositories.user import SqlAlchemyUserRepository

pytestmark = pytest.mark.asyncio


class TestSqlAlchemyDecisionRepository:
    async def _save_owner(self, session: AsyncSession) -> UserId:
        user_id = UserId(uuid7())
        user = User(
            id=user_id,
            username="dec_usr",
            email="dec_usr@example.com",
            full_name="Decision User",
            hashed_password=HashedString("hash"),
            roles={UserRole.VIEWER},
        )
        user_repo = SqlAlchemyUserRepository(session)
        await user_repo.save(user)
        await session.flush()
        return user_id

    async def _save_feature_flag(
        self,
        session: AsyncSession,
        owner_id: UserId,
        suffix: str = "",
    ) -> FeatureFlagId:
        flag_id = FeatureFlagId(uuid7())
        flag = FeatureFlag(
            id=flag_id,
            key=f"dec_flag{suffix}",
            value_type=FlagValueType.BOOLEAN,
            default_value=True,
            owner_id=owner_id,
        )
        flag_repo = SqlAlchemyFeatureFlagRepository(session)
        await flag_repo.save(flag)
        await session.flush()
        return flag_id

    async def test_save_and_get_latest_by_subject(self, test_session: AsyncSession) -> None:
        owner_id = await self._save_owner(test_session)
        flag_id = await self._save_feature_flag(test_session, owner_id)

        repo = SqlAlchemyDecisionRepository(test_session)
        decision = Decision(
            id=DecisionId(uuid7()),
            subject=SubjectContext(subject_id="user_42", attributes={"country": "US"}),
            flag_results=[
                FlagDecisionResult(
                    feature_flag_id=flag_id,
                    value="off",
                ),
            ],
        )

        await repo.save(decision)
        await test_session.flush()

        found = await repo.get_latest_by_subject("user_42")

        assert found is not None
        assert found.id is not None
        assert found.id.value == IsUUID
        assert found.subject.subject_id == "user_42"
        assert found.subject.attributes == {"country": "US"}
        assert len(found.flag_results) == 1
        assert found.flag_results[0].value == "off"

    async def test_get_latest_returns_most_recent(self, test_session: AsyncSession) -> None:
        owner_id = await self._save_owner(test_session)
        flag_id_1 = await self._save_feature_flag(test_session, owner_id, suffix="_1")
        flag_id_2 = await self._save_feature_flag(test_session, owner_id, suffix="_2")

        repo = SqlAlchemyDecisionRepository(test_session)

        older_decision = Decision(
            id=DecisionId(uuid7()),
            subject=SubjectContext(subject_id="user_99", attributes={}),
            flag_results=[
                FlagDecisionResult(feature_flag_id=flag_id_1, value="old"),
            ],
        )
        await repo.save(older_decision)
        await test_session.flush()

        newer_decision = Decision(
            id=DecisionId(uuid7()),
            subject=SubjectContext(subject_id="user_99", attributes={}),
            flag_results=[
                FlagDecisionResult(feature_flag_id=flag_id_2, value="new"),
            ],
        )
        await repo.save(newer_decision)
        await test_session.flush()

        found = await repo.get_latest_by_subject("user_99")

        assert found is not None
        assert found.flag_results[0].value == "new"

    async def test_get_latest_by_subject_not_found(self, test_session: AsyncSession) -> None:
        repo = SqlAlchemyDecisionRepository(test_session)

        found = await repo.get_latest_by_subject("nonexistent_subject")

        assert found is None
