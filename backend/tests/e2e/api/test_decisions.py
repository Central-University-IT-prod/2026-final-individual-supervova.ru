from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsUUID

if TYPE_CHECKING:
    from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def _unique_key() -> str:
    return f"flag_{uuid4().hex[:8]}"


def _subject_id() -> str:
    return str(uuid4())


async def _create_flag(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    key: str | None = None,
    value_type: str = "boolean",
    default_value: Any = False,
) -> dict[str, Any]:
    payload = {
        "key": key or _unique_key(),
        "valueType": value_type,
        "defaultValue": default_value,
    }
    resp = await client.post("/feature-flags/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


class TestMakeDecision:
    async def test_make_decision_returns_default(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        sid = _subject_id()

        resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": sid,
                "flagKeys": [flag["key"]],
            },
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["decisionId"] == IsUUID()
        assert body["subjectId"] == sid
        assert len(body["flags"]) == 1
        flag_result = body["flags"][0]
        assert flag_result["flagKey"] == flag["key"]
        assert flag_result["value"] == flag["defaultValue"]
        assert flag_result["isExperimentApplied"] is False

    async def test_make_decision_multiple_flags(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        f1 = await _create_flag(client, admin_headers, default_value=False)
        f2 = await _create_flag(client, admin_headers, value_type="string", default_value="control")

        resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": _subject_id(),
                "flagKeys": [f1["key"], f2["key"]],
            },
        )

        assert resp.status_code == 200
        body = resp.json()
        assert len(body["flags"]) == 2
        keys = {f["flagKey"] for f in body["flags"]}
        assert f1["key"] in keys
        assert f2["key"] in keys

    async def test_make_decision_with_attributes(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        sid = _subject_id()

        resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": sid,
                "flagKeys": [flag["key"]],
                "attributes": {"country": "US", "age": 25},
            },
        )

        assert resp.status_code == 200
        assert resp.json()["subjectId"] == sid

    async def test_empty_flag_keys_rejected(
        self,
        client: AsyncClient,
    ) -> None:
        resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": _subject_id(),
                "flagKeys": [],
            },
        )
        assert resp.status_code == 422

    async def test_empty_subject_id_rejected(
        self,
        client: AsyncClient,
    ) -> None:
        resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": "",
                "flagKeys": ["some_flag"],
            },
        )
        assert resp.status_code == 422

    async def test_duplicate_flag_keys_rejected(
        self,
        client: AsyncClient,
    ) -> None:
        resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": _subject_id(),
                "flagKeys": ["flag_a", "flag_a"],
            },
        )
        assert resp.status_code == 422

    async def test_missing_required_fields(
        self,
        client: AsyncClient,
    ) -> None:
        resp = await client.post(
            "/decisions/make",
            json={"subjectId": _subject_id()},
        )
        assert resp.status_code == 422


class TestGetDecision:
    async def test_get_decision_by_id(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        sid = _subject_id()

        make_resp = await client.post(
            "/decisions/make",
            json={
                "subjectId": sid,
                "flagKeys": [flag["key"]],
            },
        )
        assert make_resp.status_code == 200
        decision_id = make_resp.json()["decisionId"]

        resp = await client.get(f"/decisions/{decision_id}")

        assert resp.status_code == 200
        body = resp.json()
        assert body["decisionId"] == decision_id
        assert body["subjectId"] == sid
        assert len(body["flags"]) >= 1

    async def test_get_nonexistent(
        self,
        client: AsyncClient,
    ) -> None:
        resp = await client.get(f"/decisions/{uuid4()}")
        assert resp.status_code == 404
