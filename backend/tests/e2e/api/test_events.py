from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID

if TYPE_CHECKING:
    from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def _uid() -> str:
    return str(uuid4())


def _occurrence(event_type_key: str, **overrides: Any) -> dict[str, Any]:
    return {
        "decisionId": _uid(),
        "eventTypeKey": event_type_key,
        "eventId": _uid(),
        "eventTime": datetime.now(tz=UTC).isoformat(),
        "subjectId": _uid(),
        **overrides,
    }


class TestCreateEventType:
    async def test_happy_path(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        key = f"page_view_{uuid4().hex[:8]}"

        resp = await client.post(
            "/event/type",
            headers=admin_headers,
            json={"key": key, "name": "Page View", "description": "User viewed a page"},
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body == {
            "id": IsUUID(),
            "key": key,
            "name": "Page View",
            "description": "User viewed a page",
            "isArchived": False,
            "createdAt": IsDatetime(iso_string=True),
            "updatedAt": IsDatetime(iso_string=True),
        }

    async def test_minimal(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post(
            "/event/type",
            headers=admin_headers,
            json={"key": f"min_{uuid4().hex[:8]}", "name": "Minimal"},
        )
        assert resp.status_code == 201
        assert resp.json()["description"] is None

    async def test_duplicate_key(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        key = f"dup_{uuid4().hex[:8]}"
        await client.post("/event/type", headers=admin_headers, json={"key": key, "name": "First"})

        resp = await client.post("/event/type", headers=admin_headers, json={"key": key, "name": "Second"})

        assert resp.status_code == 409
        assert resp.json()["code"] == "EVENT_ALREADY_EXISTS"

    @pytest.mark.parametrize("bad_key", ["ab", "BadKey", "1_bad"])
    async def test_invalid_key(self, client: AsyncClient, admin_headers: dict[str, str], bad_key: str) -> None:
        resp = await client.post("/event/type", headers=admin_headers, json={"key": bad_key, "name": "X"})
        assert resp.status_code == 422

    async def test_missing_key(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post("/event/type", headers=admin_headers, json={"name": "No Key"})
        assert resp.status_code == 422

    async def test_missing_name(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post("/event/type", headers=admin_headers, json={"key": f"nk_{uuid4().hex[:8]}"})
        assert resp.status_code == 422

    async def test_empty_name(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        resp = await client.post(
            "/event/type", headers=admin_headers, json={"key": f"en_{uuid4().hex[:8]}", "name": ""}
        )
        assert resp.status_code == 422

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post("/event/type", json={"key": "noauth_event", "name": "X"})
        assert resp.status_code == 401

    async def test_viewer_forbidden(self, client: AsyncClient, viewer_headers: dict[str, str]) -> None:
        resp = await client.post(
            "/event/type",
            headers=viewer_headers,
            json={"key": f"v_{uuid4().hex[:8]}", "name": "X"},
        )
        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"


class TestBatchAddEventOccurrences:
    async def test_empty_list(self, client: AsyncClient) -> None:
        resp = await client.post("/event/occurence", json={"occurrences": []})

        assert resp.status_code == 201
        body = resp.json()
        assert body["acceptedCount"] == 0
        assert body["duplicatedCount"] == 0
        assert body["rejectedCount"] == 0

    async def test_unknown_event_type(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/event/occurence",
            json={"occurrences": [_occurrence("nonexistent_type", payload={})]},
        )

        assert resp.status_code == 207
        body = resp.json()
        assert body["rejectedCount"] == 1
        assert body["errors"][0]["reason"] == "UNKNOWN_EVENT_TYPE"

    async def test_missing_required_fields(self, client: AsyncClient) -> None:
        resp = await client.post("/event/occurence", json={"occurrences": [{"eventTypeKey": "x"}]})
        assert resp.status_code == 422

    @pytest.mark.parametrize(
        ("field", "bad_value"),
        [("eventId", "not-a-uuid"), ("decisionId", "not-a-uuid")],
    )
    async def test_invalid_uuid_field(self, client: AsyncClient, field: str, bad_value: str) -> None:
        occ = _occurrence("some_type")
        occ[field] = bad_value
        resp = await client.post("/event/occurence", json={"occurrences": [occ]})
        assert resp.status_code == 422

    async def test_dedup_within_batch(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        key = f"dd_{uuid4().hex[:8]}"
        await client.post("/event/type", headers=admin_headers, json={"key": key, "name": "DD"})

        shared_id = _uid()
        resp = await client.post(
            "/event/occurence",
            json={
                "occurrences": [
                    _occurrence(key, eventId=shared_id),
                    _occurrence(key, eventId=shared_id),
                ],
            },
        )
        assert resp.json()["duplicatedCount"] >= 1

    async def test_mix_valid_and_unknown(self, client: AsyncClient, admin_headers: dict[str, str]) -> None:
        key = f"mx_{uuid4().hex[:8]}"
        await client.post("/event/type", headers=admin_headers, json={"key": key, "name": "MX"})

        resp = await client.post(
            "/event/occurence",
            json={"occurrences": [_occurrence(key), _occurrence("totally_unknown")]},
        )

        assert resp.status_code == 207
        body = resp.json()
        assert body["rejectedCount"] >= 1
        assert any(e["reason"] == "UNKNOWN_EVENT_TYPE" for e in body["errors"])

    async def test_malformed_json(self, client: AsyncClient) -> None:
        resp = await client.post("/event/occurence", content=b"{bad", headers={"Content-Type": "application/json"})
        assert resp.status_code == 400

    async def test_missing_occurrences_key(self, client: AsyncClient) -> None:
        resp = await client.post("/event/occurence", json={"something": "else"})
        assert resp.status_code == 422
