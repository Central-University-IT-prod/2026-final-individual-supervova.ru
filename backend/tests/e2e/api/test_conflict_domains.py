from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID

if TYPE_CHECKING:
    from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def _unique_name() -> str:
    return f"domain_{uuid4().hex[:8]}"


async def _post_conflict_domain(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    name: str | None = None,
    policy: str = "mutual_exclusion",
    description: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "name": name or _unique_name(),
        "policy": policy,
    }
    if description is not None:
        payload["description"] = description
    resp = await client.post("/conflict-domains/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


class TestCreateConflictDomain:
    async def test_create_success(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        name = _unique_name()
        resp = await client.post(
            "/conflict-domains/create",
            headers=admin_headers,
            json={"name": name, "policy": "mutual_exclusion"},
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == IsUUID()
        assert body["name"] == name
        assert body["policy"] == "mutual_exclusion"
        assert body["createdAt"] == IsDatetime(iso_string=True)
        assert body["updatedAt"] == IsDatetime(iso_string=True)

    async def test_create_with_description(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        cd = await _post_conflict_domain(
            client,
            admin_headers,
            description="Test domain description",
        )
        assert cd["description"] == "Test domain description"

    async def test_create_priority_tiers(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        cd = await _post_conflict_domain(client, admin_headers, policy="priority_tiers")
        assert cd["policy"] == "priority_tiers"

    async def test_create_bid_based(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        cd = await _post_conflict_domain(client, admin_headers, policy="bid_based")
        assert cd["policy"] == "bid_based"

    async def test_empty_name_rejected(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/conflict-domains/create",
            headers=admin_headers,
            json={"name": "", "policy": "mutual_exclusion"},
        )
        assert resp.status_code == 422

    async def test_invalid_policy_rejected(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/conflict-domains/create",
            headers=admin_headers,
            json={"name": _unique_name(), "policy": "invalid_policy"},
        )
        assert resp.status_code == 422

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/conflict-domains/create",
            json={"name": _unique_name(), "policy": "mutual_exclusion"},
        )
        assert resp.status_code == 401

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        viewer_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/conflict-domains/create",
            headers=viewer_headers,
            json={"name": _unique_name(), "policy": "mutual_exclusion"},
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"

    async def test_missing_required_fields(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/conflict-domains/create",
            headers=admin_headers,
            json={"name": _unique_name()},
        )
        assert resp.status_code == 422


class TestGetConflictDomain:
    async def test_get_by_id(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        cd = await _post_conflict_domain(client, admin_headers)

        resp = await client.get(f"/conflict-domains/{cd['id']}", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == cd["id"]
        assert body["name"] == cd["name"]
        assert body["policy"] == cd["policy"]

    async def test_get_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get(
            f"/conflict-domains/{uuid4()}",
            headers=admin_headers,
        )
        assert resp.status_code == 404
        assert resp.json()["code"] == "CONFLICT_DOMAIN_NOT_FOUND"

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get(f"/conflict-domains/{uuid4()}")
        assert resp.status_code == 401


class TestListConflictDomains:
    async def test_empty_list(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get("/conflict-domains", headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["items"] == []
        assert body["total"] == 0

    async def test_returns_created_domains(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        cd1 = await _post_conflict_domain(client, admin_headers)
        cd2 = await _post_conflict_domain(client, admin_headers)

        resp = await client.get("/conflict-domains", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 2
        ids = {item["id"] for item in body["items"]}
        assert cd1["id"] in ids
        assert cd2["id"] in ids

    async def test_pagination(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        await _post_conflict_domain(client, admin_headers)
        await _post_conflict_domain(client, admin_headers)

        resp = await client.get(
            "/conflict-domains",
            headers=admin_headers,
            params={"limit": 1, "offset": 0},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert len(body["items"]) == 1
        assert body["total"] == 2

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get("/conflict-domains")
        assert resp.status_code == 401
