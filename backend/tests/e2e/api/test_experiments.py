from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID

from tests.e2e.conftest import create_test_user

if TYPE_CHECKING:
    from httpx import AsyncClient

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


def _unique_key(prefix: str = "flag") -> str:
    return f"{prefix}_{uuid4().hex[:8]}"


async def _create_flag(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    value_type: str = "boolean",
    default_value: Any = False,
) -> dict[str, Any]:
    payload = {
        "key": _unique_key(),
        "valueType": value_type,
        "defaultValue": default_value,
    }
    resp = await client.post("/feature-flags/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


async def _create_experiment(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    flag_key: str,
    name: str = "Test Experiment",
    audience_share: str = "1",
    variants: list[dict[str, Any]] | None = None,
    **extra: Any,
) -> dict[str, Any]:
    if variants is None:
        variants = [
            {"name": "control", "value": False, "weight": "0.5", "isControl": True},
            {"name": "treatment", "value": True, "weight": "0.5", "isControl": False},
        ]
    payload: dict[str, Any] = {
        "flagKey": flag_key,
        "name": name,
        "audienceShare": audience_share,
        "variants": variants,
        **extra,
    }
    resp = await client.post("/experiments/create", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestCreateExperiment:
    async def test_create_simple(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        resp = await client.post(
            "/experiments/create",
            headers=admin_headers,
            json={
                "flagKey": flag["key"],
                "name": "My Experiment",
                "audienceShare": "1",
                "variants": [
                    {"name": "control", "value": False, "weight": "0.5", "isControl": True},
                    {"name": "treatment", "value": True, "weight": "0.5", "isControl": False},
                ],
            },
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["experimentId"] == IsUUID()
        assert body["revisionId"] == IsUUID()
        assert body["name"] == "My Experiment"
        assert body["status"] == "draft"
        assert body["configVersion"] == 1
        assert len(body["variants"]) == 2
        assert body["createdAt"] == IsDatetime(iso_string=True)

    async def test_create_with_description(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            description="Testing experiment description",
        )
        assert exp["description"] == "Testing experiment description"

    async def test_flag_not_found(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/experiments/create",
            headers=admin_headers,
            json={
                "flagKey": "nonexistent_flag_key",
                "name": "Ghost Flag",
                "audienceShare": "1",
                "variants": [
                    {"name": "control", "value": False, "weight": "1", "isControl": True},
                ],
            },
        )
        assert resp.status_code == 404
        assert resp.json()["code"] == "FEATURE_FLAG_NOT_FOUND"

    async def test_weights_must_equal_share(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        resp = await client.post(
            "/experiments/create",
            headers=admin_headers,
            json={
                "flagKey": flag["key"],
                "name": "Bad Weights",
                "audienceShare": "1",
                "variants": [
                    {"name": "control", "value": False, "weight": "0.3", "isControl": True},
                    {"name": "treatment", "value": True, "weight": "0.3", "isControl": False},
                ],
            },
        )
        assert resp.status_code == 422

    async def test_must_have_one_control(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        resp = await client.post(
            "/experiments/create",
            headers=admin_headers,
            json={
                "flagKey": flag["key"],
                "name": "No Control",
                "audienceShare": "1",
                "variants": [
                    {"name": "a", "value": False, "weight": "0.5", "isControl": False},
                    {"name": "b", "value": True, "weight": "0.5", "isControl": False},
                ],
            },
        )
        assert resp.status_code == 422

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/experiments/create",
            json={
                "flagKey": "any",
                "name": "No Auth",
                "audienceShare": "1",
                "variants": [{"name": "c", "value": False, "weight": "1", "isControl": True}],
            },
        )
        assert resp.status_code == 401

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        resp = await client.post(
            "/experiments/create",
            headers=viewer_headers,
            json={
                "flagKey": flag["key"],
                "name": "Forbidden",
                "audienceShare": "1",
                "variants": [{"name": "c", "value": False, "weight": "1", "isControl": True}],
            },
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"

    async def test_missing_required_fields(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/experiments/create",
            headers=admin_headers,
            json={"flagKey": "test"},
        )
        assert resp.status_code == 422

    async def test_name_too_short(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        resp = await client.post(
            "/experiments/create",
            headers=admin_headers,
            json={
                "flagKey": flag["key"],
                "name": "ab",
                "audienceShare": "1",
                "variants": [{"name": "c", "value": False, "weight": "1", "isControl": True}],
            },
        )
        assert resp.status_code == 422


class TestUpdateExperiment:
    async def test_update_name(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.patch(
            f"/experiments/update/{exp['experimentId']}",
            headers=admin_headers,
            json={"name": "Updated Name"},
        )

        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Name"

    async def test_update_description(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.patch(
            f"/experiments/update/{exp['experimentId']}",
            headers=admin_headers,
            json={"description": "New desc"},
        )

        assert resp.status_code == 200
        assert resp.json()["description"] == "New desc"

    async def test_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.patch(
            f"/experiments/update/{uuid4()}",
            headers=admin_headers,
            json={"name": "Ghost"},
        )
        assert resp.status_code == 404
        assert resp.json()["code"] == "EXPERIMENT_NOT_FOUND"

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.patch(
            f"/experiments/update/{exp['experimentId']}",
            headers=viewer_headers,
            json={"name": "Hacked"},
        )
        assert resp.status_code == 403


class TestExperimentLifecycle:
    async def _full_lifecycle_setup(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> tuple[dict[str, Any], dict[str, str]]:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        approver = await create_test_user(
            uow,
            username="approver",
            email="approver@test.com",
            roles=("approver", "experimenter"),
        )
        from tests.e2e.conftest import _login

        tokens = await _login(client, approver["username"], approver["password"])
        approver_headers = {"Authorization": f"Bearer {tokens['accessToken']}"}

        await client.post(
            "/users/approver-group/add-approver",
            headers=admin_headers,
            json={
                "targetUserId": str(admin_user["id"]),
                "approverId": str(approver["id"]),
            },
        )

        return exp, approver_headers

    async def test_submit_for_review(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/submit-for-review",
            headers=admin_headers,
        )
        assert resp.status_code == 204

    async def test_submit_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            f"/experiments/{uuid4()}/submit-for-review",
            headers=admin_headers,
        )
        assert resp.status_code == 404

    async def test_review_approve(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(
            f"/experiments/{exp['experimentId']}/submit-for-review",
            headers=admin_headers,
        )

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "approved"},
        )
        assert resp.status_code == 204

    async def test_start_experiment(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(
            f"/experiments/{exp['experimentId']}/submit-for-review",
            headers=admin_headers,
        )
        await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "approved"},
        )

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/start",
            headers=admin_headers,
        )
        assert resp.status_code == 204

    async def test_pause_and_resume(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(f"/experiments/{exp['experimentId']}/submit-for-review", headers=admin_headers)
        await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "approved"},
        )
        await client.post(f"/experiments/{exp['experimentId']}/start", headers=admin_headers)

        pause_resp = await client.post(
            f"/experiments/{exp['experimentId']}/pause",
            headers=admin_headers,
        )
        assert pause_resp.status_code == 204

        resume_resp = await client.post(
            f"/experiments/{exp['experimentId']}/resume",
            headers=admin_headers,
        )
        assert resume_resp.status_code == 204

    async def test_complete_with_rollback(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(f"/experiments/{exp['experimentId']}/submit-for-review", headers=admin_headers)
        await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "approved"},
        )
        await client.post(f"/experiments/{exp['experimentId']}/start", headers=admin_headers)

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/complete",
            headers=admin_headers,
            json={"reason": "rollback", "comment": "Bad results"},
        )
        assert resp.status_code == 204

    async def test_complete_with_winner(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(f"/experiments/{exp['experimentId']}/submit-for-review", headers=admin_headers)
        await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "approved"},
        )
        await client.post(f"/experiments/{exp['experimentId']}/start", headers=admin_headers)

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/complete",
            headers=admin_headers,
            json={
                "reason": "rollout_winner",
                "comment": "Treatment won",
                "winnerVariantName": "treatment",
            },
        )
        assert resp.status_code == 204

    async def test_complete_rollout_winner_requires_variant_name(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/complete",
            headers=admin_headers,
            json={"reason": "rollout_winner", "comment": "No winner specified"},
        )
        assert resp.status_code == 422

    async def test_invalid_transition(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/start",
            headers=admin_headers,
        )
        assert resp.status_code == 409
        assert resp.json()["code"] == "INVALID_EXPERIMENT_TRANSITION"

    async def test_archive_completed_experiment(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(f"/experiments/{exp['experimentId']}/submit-for-review", headers=admin_headers)
        await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "approved"},
        )
        await client.post(f"/experiments/{exp['experimentId']}/start", headers=admin_headers)
        await client.post(
            f"/experiments/{exp['experimentId']}/complete",
            headers=admin_headers,
            json={"reason": "no_effect", "comment": "No significant change"},
        )

        resp = await client.delete(
            f"/experiments/{exp['experimentId']}/archive",
            headers=admin_headers,
        )
        assert resp.status_code == 204

    async def test_reopen_rejected(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp, approver_headers = await self._full_lifecycle_setup(client, admin_headers, admin_user, uow)

        await client.post(f"/experiments/{exp['experimentId']}/submit-for-review", headers=admin_headers)
        await client.post(
            f"/experiments/{exp['experimentId']}/review",
            headers=approver_headers,
            json={"action": "rejected", "comment": "Needs work"},
        )

        resp = await client.post(
            f"/experiments/{exp['experimentId']}/reopen",
            headers=admin_headers,
        )
        assert resp.status_code == 204


class TestGetExperiment:
    async def test_get_by_id(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        exp = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.get(
            f"/experiments/{exp['experimentId']}",
            headers=admin_headers,
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["experimentId"] == exp["experimentId"]
        assert body["name"] == exp["name"]
        assert body["status"] == "draft"

    async def test_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get(f"/experiments/{uuid4()}", headers=admin_headers)
        assert resp.status_code == 404
        assert resp.json()["code"] == "EXPERIMENT_NOT_FOUND"

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get(f"/experiments/{uuid4()}")
        assert resp.status_code == 401


class TestListExperiments:
    async def test_empty_list(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get("/experiments", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["items"] == []
        assert body["total"] == 0
        assert body["limit"] == 50
        assert body["offset"] == 0

    async def test_returns_created_experiments(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag1 = await _create_flag(client, admin_headers)
        flag2 = await _create_flag(client, admin_headers)
        e1 = await _create_experiment(client, admin_headers, flag_key=flag1["key"], name="Experiment One")
        e2 = await _create_experiment(client, admin_headers, flag_key=flag2["key"], name="Experiment Two")

        resp = await client.get("/experiments", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 2
        ids = {item["experimentId"] for item in body["items"]}
        assert e1["experimentId"] in ids
        assert e2["experimentId"] in ids

    async def test_pagination(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag1 = await _create_flag(client, admin_headers)
        flag2 = await _create_flag(client, admin_headers)
        await _create_experiment(client, admin_headers, flag_key=flag1["key"], name="First")
        await _create_experiment(client, admin_headers, flag_key=flag2["key"], name="Second")

        resp = await client.get(
            "/experiments",
            headers=admin_headers,
            params={"limit": 1, "offset": 0},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["limit"] == 1
        assert body["total"] == 2
        assert len(body["items"]) == 1

    async def test_filter_by_status(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await client.get(
            "/experiments",
            headers=admin_headers,
            params={"status": "draft"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] >= 1
        assert all(item["status"] == "draft" for item in body["items"])

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get("/experiments")
        assert resp.status_code == 401
