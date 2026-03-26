from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from dirty_equals import IsDatetime, IsStr, IsUUID

from tests.e2e.conftest import create_test_user

if TYPE_CHECKING:
    from httpx import AsyncClient

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


class TestLogin:
    async def test_happy_path(self, client: AsyncClient, admin_user: dict[str, Any]) -> None:
        resp = await client.post(
            "/auth/login",
            json={"username": admin_user["username"], "password": admin_user["password"]},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["accessToken"] == IsStr()
        assert body["refreshToken"] == IsStr()
        assert body["userId"] == IsUUID()
        assert body["username"] == admin_user["username"]
        assert body["email"] == admin_user["email"]
        assert body["fullName"] == admin_user["full_name"]
        assert sorted(body["roles"]) == sorted(admin_user["roles"])
        assert body["defaultMinApproves"] is None
        assert body["createdAt"] == IsDatetime(iso_string=True)

    async def test_wrong_password(self, client: AsyncClient, admin_user: dict[str, Any]) -> None:
        resp = await client.post(
            "/auth/login",
            json={"username": admin_user["username"], "password": "WrongPassword!1"},
        )
        assert resp.status_code == 401
        assert resp.json()["code"] == "INVALID_CREDENTIALS"

    async def test_nonexistent_user(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/login", json={"username": "ghost", "password": "Pass1!"})

        assert resp.status_code == 401
        assert resp.json()["code"] == "INVALID_CREDENTIALS"

    async def test_inactive_user(self, client: AsyncClient, uow: SqlAlchemyUnitOfWork) -> None:
        user = await create_test_user(
            uow, username="inactive", email="inactive@t.com", roles=("viewer",), is_active=False
        )

        resp = await client.post("/auth/login", json={"username": user["username"], "password": user["password"]})

        assert resp.status_code == 403
        assert resp.json()["code"] == "INACTIVE_USER"

    async def test_missing_username(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/login", json={"password": "Pass1!"})

        assert resp.status_code == 422
        assert "username" in [e["field"] for e in resp.json()["fieldErrors"]]

    async def test_missing_password(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/login", json={"username": "someone"})

        assert resp.status_code == 422
        assert "password" in [e["field"] for e in resp.json()["fieldErrors"]]

    async def test_empty_body(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/login", json={})
        assert resp.status_code == 422

    async def test_malformed_json(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/login", content=b"{bad", headers={"Content-Type": "application/json"})
        assert resp.status_code == 400
        assert resp.json()["code"] == "BAD_REQUEST"


class TestRefreshToken:
    async def _login(self, client: AsyncClient, user: dict[str, Any]) -> dict[str, Any]:
        resp = await client.post("/auth/login", json={"username": user["username"], "password": user["password"]})
        return resp.json()

    async def test_happy_path(self, client: AsyncClient, admin_user: dict[str, Any]) -> None:
        tokens = await self._login(client, admin_user)

        resp = await client.post("/auth/refresh", json={"refreshToken": tokens["refreshToken"]})

        assert resp.status_code == 200
        body = resp.json()
        assert body == {"accessToken": IsStr(), "refreshToken": IsStr()}
        assert body["accessToken"] != tokens["accessToken"]

    async def test_invalid_token(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/refresh", json={"refreshToken": "totally.invalid.token"})

        assert resp.status_code == 401
        assert resp.json()["code"] == "INVALID_REFRESH_TOKEN"

    async def test_missing_token(self, client: AsyncClient) -> None:
        resp = await client.post("/auth/refresh", json={})
        assert resp.status_code == 422

    async def test_access_token_rejected_as_refresh(self, client: AsyncClient, admin_user: dict[str, Any]) -> None:
        tokens = await self._login(client, admin_user)

        resp = await client.post("/auth/refresh", json={"refreshToken": tokens["accessToken"]})

        assert resp.status_code == 401
        assert resp.json()["code"] == "INVALID_REFRESH_TOKEN"
