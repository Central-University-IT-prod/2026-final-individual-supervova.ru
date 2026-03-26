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


async def _post_flag(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    value_type: str = "boolean",
    default_value: Any = False,
    **extra: Any,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "key": _unique_key(),
        "valueType": value_type,
        "defaultValue": default_value,
        **extra,
    }
    resp = await client.post("/feature-flags/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


class TestCreateFeatureFlag:
    @pytest.mark.parametrize(
        ("value_type", "default_value"),
        [
            ("boolean", False),
            ("string", "green"),
            ("integer", 42),
            ("decimal", 3.14),
            ("list", ["a", "b", "c"]),
            ("dict", {"color": "red", "size": 12}),
        ],
    )
    async def test_create_flag(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        value_type: str,
        default_value: Any,
    ) -> None:
        key = _unique_key(value_type)
        resp = await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": key, "valueType": value_type, "defaultValue": default_value},
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == IsUUID()
        assert body["key"] == key
        assert body["valueType"] == value_type
        assert body["defaultValue"] == default_value
        assert body["createdAt"] == IsDatetime(iso_string=True)

    async def test_create_with_owner(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
    ) -> None:
        flag = await _post_flag(client, admin_headers, ownerId=str(admin_user["id"]))
        assert flag["ownerId"] == str(admin_user["id"])

    async def test_create_with_metadata(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        meta = {"team": "growth", "jira": "AB-123"}
        flag = await _post_flag(client, admin_headers, metadata=meta)
        assert flag["metadata"] == meta

    async def test_duplicate_key(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        key = _unique_key()
        await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": key, "valueType": "boolean", "defaultValue": False},
        )
        resp = await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": key, "valueType": "boolean", "defaultValue": True},
        )

        assert resp.status_code == 409
        assert resp.json()["code"] == "FEATURE_FLAG_ALREADY_EXISTS"

    @pytest.mark.parametrize("bad_key", ["AB", "Invalid_Key", "1_bad_key"])
    async def test_invalid_key(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        bad_key: str,
    ) -> None:
        resp = await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": bad_key, "valueType": "boolean", "defaultValue": False},
        )
        assert resp.status_code == 422

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/feature-flags/create",
            json={"key": "noauth_flag", "valueType": "boolean", "defaultValue": False},
        )
        assert resp.status_code == 401

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        viewer_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/feature-flags/create",
            headers=viewer_headers,
            json={"key": _unique_key(), "valueType": "boolean", "defaultValue": False},
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"

    async def test_missing_value_type(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": _unique_key(), "defaultValue": False},
        )
        assert resp.status_code == 422

    async def test_unknown_value_type(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": _unique_key(), "valueType": "unknown_type", "defaultValue": False},
        )
        assert resp.status_code == 422

    async def test_inactive_owner_rejected(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        inactive = await create_test_user(
            uow, username="inactive_o", email="ino@t.com", roles=("viewer",), is_active=False
        )

        resp = await client.post(
            "/feature-flags/create",
            headers=admin_headers,
            json={"key": _unique_key(), "valueType": "boolean", "defaultValue": False, "ownerId": str(inactive["id"])},
        )
        assert resp.status_code == 400
        assert resp.json()["code"] == "OWNER_IS_INACTIVE"


class TestUpdateFeatureFlag:
    async def test_update_default_value(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        flag = await _post_flag(client, admin_headers, value_type="string", default_value="original")

        resp = await client.patch(
            f"/feature-flags/update/{flag['id']}", headers=admin_headers, json={"defaultValue": "updated"}
        )

        assert resp.status_code == 200
        assert resp.json()["defaultValue"] == "updated"
        assert resp.json()["id"] == flag["id"]

    async def test_update_description(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        flag = await _post_flag(client, admin_headers, value_type="string", default_value="v")

        resp = await client.patch(
            f"/feature-flags/update/{flag['id']}", headers=admin_headers, json={"description": "new"}
        )

        assert resp.status_code == 200
        assert resp.json()["description"] == "new"

    async def test_update_metadata(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        flag = await _post_flag(client, admin_headers, value_type="string", default_value="v")

        resp = await client.patch(
            f"/feature-flags/update/{flag['id']}", headers=admin_headers, json={"metadata": {"env": "staging"}}
        )

        assert resp.status_code == 200
        assert resp.json()["metadata"] == {"env": "staging"}

    async def test_nonexistent(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.patch(f"/feature-flags/update/{uuid4()}", headers=admin_headers, json={"defaultValue": "x"})

        assert resp.status_code == 404
        assert resp.json()["code"] == "FEATURE_FLAG_NOT_FOUND"

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        flag = await _post_flag(client, admin_headers, value_type="string", default_value="v")

        resp = await client.patch(
            f"/feature-flags/update/{flag['id']}", headers=viewer_headers, json={"defaultValue": "x"}
        )

        assert resp.status_code == 403


class TestGetFeatureFlag:
    async def test_happy_path(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        flag = await _post_flag(client, admin_headers)

        resp = await client.get(f"/feature-flags/{flag['id']}", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == flag["id"]
        assert body["key"] == flag["key"]
        assert body["isArchived"] is False
        assert body["owner"] is None

    async def test_with_owner_include(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
    ) -> None:
        flag = await _post_flag(client, admin_headers, ownerId=str(admin_user["id"]))

        resp = await client.get(f"/feature-flags/{flag['id']}", headers=admin_headers, params={"include": "owner"})

        assert resp.status_code == 200
        body = resp.json()
        assert body["owner"] is not None
        assert body["owner"]["userId"] == str(admin_user["id"])
        assert body["owner"]["username"] == admin_user["username"]

    async def test_without_include_owner_is_null(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
    ) -> None:
        flag = await _post_flag(client, admin_headers, ownerId=str(admin_user["id"]))

        resp = await client.get(f"/feature-flags/{flag['id']}", headers=admin_headers)

        assert resp.status_code == 200
        assert resp.json()["ownerId"] is not None
        assert resp.json()["owner"] is None

    async def test_with_metadata(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        meta = {"team": "platform"}
        flag = await _post_flag(client, admin_headers, metadata=meta)

        resp = await client.get(f"/feature-flags/{flag['id']}", headers=admin_headers)

        assert resp.status_code == 200
        assert resp.json()["metadata"] == meta

    async def test_nonexistent(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.get(f"/feature-flags/{uuid4()}", headers=admin_headers)

        assert resp.status_code == 404
        assert resp.json()["code"] == "FEATURE_FLAG_NOT_FOUND"

    async def test_without_auth(self, client: AsyncClient) -> None:
        assert (await client.get(f"/feature-flags/{uuid4()}")).status_code == 401

    async def test_viewer_can_read(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        flag = await _post_flag(client, admin_headers)

        resp = await client.get(f"/feature-flags/{flag['id']}", headers=viewer_headers)

        assert resp.status_code == 200
        assert resp.json()["id"] == flag["id"]


class TestArchiveFeatureFlag:
    async def test_archive(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        flag = await _post_flag(client, admin_headers)

        resp = await client.delete(f"/feature-flags/archive/{flag['id']}", headers=admin_headers)

        assert resp.status_code == 204

    async def test_nonexistent(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.delete(f"/feature-flags/archive/{uuid4()}", headers=admin_headers)

        assert resp.status_code == 404

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        flag = await _post_flag(client, admin_headers)

        resp = await client.delete(f"/feature-flags/archive/{flag['id']}", headers=viewer_headers)

        assert resp.status_code == 403
