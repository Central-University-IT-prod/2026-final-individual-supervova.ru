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


def _user_payload(**overrides: Any) -> dict[str, Any]:
    tag = uuid4().hex[:8]
    base: dict[str, Any] = {
        "email": f"u_{tag}@example.com",
        "username": f"u_{tag}",
        "password": "StrongPass1!",
        "fullName": "Test User",
        "roleConfig": {"roles": ["viewer"]},
    }
    base.update(overrides)
    return base


class TestCreateUser:
    async def test_create_viewer(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post("/users/create", headers=admin_headers, json=_user_payload(fullName="New Viewer"))

        assert resp.status_code == 201
        body = resp.json()
        assert body["userId"] == IsUUID()
        assert body["fullName"] == "New Viewer"
        assert "viewer" in body["roles"]
        assert body["isActive"] is True
        assert body["createdAt"] == IsDatetime(iso_string=True)

    async def test_create_experimenter(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        await create_test_user(uow, username="helper_appr", email="happr@t.com", roles=("approver",))

        resp = await client.post(
            "/users/create",
            headers=admin_headers,
            json=_user_payload(fullName="Experimenter", roleConfig={"roles": ["experimenter"]}),
        )
        assert resp.status_code == 201
        assert "experimenter" in resp.json()["roles"]

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post("/users/create", json=_user_payload())
        assert resp.status_code == 401

    async def test_viewer_forbidden(self, client: AsyncClient, viewer_headers: dict[str, str]) -> None:
        resp = await client.post("/users/create", headers=viewer_headers, json=_user_payload())

        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"

    async def test_duplicate_email(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        existing = await create_test_user(uow, username="de_orig", email="dup@example.com", roles=("viewer",))

        resp = await client.post("/users/create", headers=admin_headers, json=_user_payload(email=existing["email"]))

        assert resp.status_code == 409
        assert resp.json()["code"] == "USER_EMAIL_ALREADY_EXISTS"

    async def test_duplicate_username(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        existing = await create_test_user(uow, username="du_orig", email="du@example.com", roles=("viewer",))

        resp = await client.post(
            "/users/create", headers=admin_headers, json=_user_payload(username=existing["username"])
        )

        assert resp.status_code == 409
        assert resp.json()["code"] == "USER_NAME_ALREADY_EXISTS"

    async def test_missing_required_fields(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post("/users/create", headers=admin_headers, json={"email": "x@x.com"})

        assert resp.status_code == 422
        missing = {e["field"] for e in resp.json()["fieldErrors"]}
        assert "username" in missing
        assert "password" in missing

    async def test_invalid_email(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post("/users/create", headers=admin_headers, json=_user_payload(email="not-an-email"))
        assert resp.status_code == 422

    async def test_approver_config_without_experimenter_role(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/users/create",
            headers=admin_headers,
            json=_user_payload(
                roleConfig={"roles": ["viewer"], "approverGroupIds": [str(uuid4())], "defaultMinApproves": 1}
            ),
        )
        assert resp.status_code == 422


class TestGetUser:
    async def test_happy_path(
        self, client: AsyncClient, admin_headers: dict[str, str], admin_user: dict[str, Any]
    ) -> None:
        resp = await client.get(f"/users/{admin_user['id']}", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["userId"] == str(admin_user["id"])
        assert body["username"] == admin_user["username"]
        assert body["isActive"] is True

    async def test_nonexistent(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.get(f"/users/{uuid4()}", headers=admin_headers)

        assert resp.status_code == 404
        assert resp.json()["code"] == "USER_NOT_FOUND"

    async def test_without_auth(self, client: AsyncClient) -> None:
        assert (await client.get(f"/users/{uuid4()}")).status_code == 401

    async def test_with_approver_group_include(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
    ) -> None:
        resp = await client.get(
            f"/users/{admin_user['id']}", headers=admin_headers, params={"include": "approver_group"}
        )
        assert resp.status_code == 200


class TestUpdateMe:
    async def test_update_full_name(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.patch("/users/update/me", headers=admin_headers, json={"fullName": "Updated"})

        assert resp.status_code == 200
        assert resp.json()["fullName"] == "Updated"

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.patch("/users/update/me", json={"fullName": "X"})
        assert resp.status_code == 401


class TestUpdateUser:
    async def test_admin_updates_another(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        target = await create_test_user(uow, username="upd_target", email="updt@t.com", roles=("viewer",))

        resp = await client.patch(f"/users/update/{target['id']}", headers=admin_headers, json={"fullName": "By Admin"})

        assert resp.status_code == 200
        assert resp.json()["fullName"] == "By Admin"

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        viewer_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        target = await create_test_user(uow, username="cant_touch", email="ct@t.com", roles=("viewer",))

        resp = await client.patch(f"/users/update/{target['id']}", headers=viewer_headers, json={"fullName": "X"})

        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"


class TestDeactivateUser:
    async def test_deactivate(
        self, client: AsyncClient, admin_headers: dict[str, str], uow: SqlAlchemyUnitOfWork
    ) -> None:
        target = await create_test_user(uow, username="deact", email="deact@t.com", roles=("viewer",))

        resp = await client.delete(f"/users/deactivate/{target['id']}", headers=admin_headers)

        assert resp.status_code == 204

    async def test_nonexistent(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.delete(f"/users/deactivate/{uuid4()}", headers=admin_headers)
        assert resp.status_code == 404

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        viewer_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        target = await create_test_user(uow, username="no_deact", email="nd@t.com", roles=("viewer",))

        resp = await client.delete(f"/users/deactivate/{target['id']}", headers=viewer_headers)

        assert resp.status_code == 403


class TestApproverGroup:
    async def test_add_and_remove(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp = await create_test_user(uow, username="exp_grp", email="egrp@t.com", roles=("experimenter",))
        appr = await create_test_user(uow, username="appr_grp", email="agrp@t.com", roles=("approver",))
        payload = {"targetUserId": str(exp["id"]), "approverId": str(appr["id"])}

        assert (
            await client.post("/users/approver-group/add-approver", headers=admin_headers, json=payload)
        ).status_code == 204
        assert (
            await client.post("/users/approver-group/remove-approver", headers=admin_headers, json=payload)
        ).status_code == 204

    async def test_add_non_approver_fails(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp = await create_test_user(uow, username="exp_bad", email="ebad@t.com", roles=("experimenter",))
        viewer = await create_test_user(uow, username="v_not_appr", email="vna@t.com", roles=("viewer",))

        resp = await client.post(
            "/users/approver-group/add-approver",
            headers=admin_headers,
            json={"targetUserId": str(exp["id"]), "approverId": str(viewer["id"])},
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == "USER_IS_NOT_APPROVER"

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        viewer_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        exp = await create_test_user(uow, username="exp_vb", email="evb@t.com", roles=("experimenter",))
        appr = await create_test_user(uow, username="appr_vb", email="avb@t.com", roles=("approver",))

        resp = await client.post(
            "/users/approver-group/add-approver",
            headers=viewer_headers,
            json={"targetUserId": str(exp["id"]), "approverId": str(appr["id"])},
        )
        assert resp.status_code == 403
