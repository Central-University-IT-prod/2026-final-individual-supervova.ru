from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID

if TYPE_CHECKING:
    from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def _unique_key(prefix: str = "metric") -> str:
    return f"{prefix}_{uuid4().hex[:8]}"


async def _create_event(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    key: str | None = None,
    name: str = "Test Event",
) -> dict[str, Any]:
    payload = {"key": key or _unique_key("evt"), "name": name}
    resp = await client.post("/event/type", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


_COMPUTATION_SETTINGS_KEYS = frozenset({
    "denominatorEventId",
    "requireEventsIds",
    "percentileValue",
    "eventFieldKey",
    "denominatorEventFieldKey",
})


async def _post_metric(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    event_id: str,
    key: str | None = None,
    name: str = "Test Metric",
    computation_type: str = "count",
    aggregation_unit: str = "event",
    **extra: Any,
) -> dict[str, Any]:
    comp_settings: dict[str, Any] = {"eventId": event_id}
    top_extra: dict[str, Any] = {}
    for k, v in extra.items():
        if k in _COMPUTATION_SETTINGS_KEYS:
            comp_settings[k] = v
        else:
            top_extra[k] = v

    payload: dict[str, Any] = {
        "key": key or _unique_key(),
        "name": name,
        "computationType": computation_type,
        "aggregationUnit": aggregation_unit,
        "computationSettings": comp_settings,
        **top_extra,
    }
    resp = await client.post("/metrics/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


class TestCreateMetric:
    async def test_create_count_metric(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        key = _unique_key("count")

        resp = await client.post(
            "/metrics/create",
            headers=admin_headers,
            json={
                "key": key,
                "name": "Page Views Count",
                "computationType": "count",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": event["id"]},
            },
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == IsUUID()
        assert body["key"] == key
        assert body["name"] == "Page Views Count"
        assert body["computationType"] == "count"
        assert body["aggregationUnit"] == "event"
        cs = body["computationSettings"]
        assert cs["eventId"] == event["id"]
        assert cs["requireEventsIds"] == []
        assert body["createdAt"] == IsDatetime(iso_string=True)
        assert body["updatedAt"] == IsDatetime(iso_string=True)

    async def test_create_rate_metric(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        numerator = await _create_event(client, admin_headers, name="Purchase")
        denominator = await _create_event(client, admin_headers, name="Visit")

        resp = await client.post(
            "/metrics/create",
            headers=admin_headers,
            json={
                "key": _unique_key("rate"),
                "name": "Conversion Rate",
                "computationType": "rate",
                "aggregationUnit": "event",
                "computationSettings": {
                    "eventId": numerator["id"],
                    "denominatorEventId": denominator["id"],
                },
            },
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["computationType"] == "rate"
        assert body["computationSettings"]["denominatorEventId"] == denominator["id"]

    async def test_create_with_description(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        metric = await _post_metric(
            client,
            admin_headers,
            event_id=event["id"],
            description="Tracks total page views",
        )
        assert metric["description"] == "Tracks total page views"

    async def test_create_with_require_events(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        main_event = await _create_event(client, admin_headers)
        req_event = await _create_event(client, admin_headers)

        metric = await _post_metric(
            client,
            admin_headers,
            event_id=main_event["id"],
            requireEventsIds=[req_event["id"]],
        )

        assert req_event["id"] in metric["computationSettings"]["requireEventsIds"]

    async def test_duplicate_key(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        key = _unique_key("dup")
        await _post_metric(client, admin_headers, event_id=event["id"], key=key)

        resp = await client.post(
            "/metrics/create",
            headers=admin_headers,
            json={
                "key": key,
                "name": "Duplicate",
                "computationType": "count",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": event["id"]},
            },
        )

        assert resp.status_code == 409
        assert resp.json()["code"] == "METRIC_KEY_ALREADY_EXISTS"

    @pytest.mark.parametrize("bad_key", ["AB", "Invalid_Key", "1_bad_key"])
    async def test_invalid_key(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        bad_key: str,
    ) -> None:
        event = await _create_event(client, admin_headers)
        resp = await client.post(
            "/metrics/create",
            headers=admin_headers,
            json={
                "key": bad_key,
                "name": "Bad Key Metric",
                "computationType": "count",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": event["id"]},
            },
        )
        assert resp.status_code == 422

    async def test_nonexistent_event(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/metrics/create",
            headers=admin_headers,
            json={
                "key": _unique_key("ghost"),
                "name": "Ghost Event Metric",
                "computationType": "count",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": str(uuid4())},
            },
        )

        assert resp.status_code == 400
        assert resp.json()["code"] == "EVENT_TYPE_NOT_FOUND"

    async def test_rate_without_denominator(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)

        resp = await client.post(
            "/metrics/create",
            headers=admin_headers,
            json={
                "key": _unique_key("badrate"),
                "name": "Bad Rate",
                "computationType": "rate",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": event["id"]},
            },
        )

        assert resp.status_code == 422

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/metrics/create",
            json={
                "key": _unique_key(),
                "name": "No Auth",
                "computationType": "count",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": str(uuid4())},
            },
        )
        assert resp.status_code == 401

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)

        resp = await client.post(
            "/metrics/create",
            headers=viewer_headers,
            json={
                "key": _unique_key(),
                "name": "Forbidden Metric",
                "computationType": "count",
                "aggregationUnit": "event",
                "computationSettings": {"eventId": event["id"]},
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
            "/metrics/create",
            headers=admin_headers,
            json={"key": _unique_key()},
        )
        assert resp.status_code == 422


class TestUpdateMetric:
    async def test_update_name(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        metric = await _post_metric(client, admin_headers, event_id=event["id"])

        resp = await client.patch(
            f"/metrics/update/{metric['key']}",
            headers=admin_headers,
            json={"name": "Updated Name"},
        )

        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated Name"
        assert resp.json()["key"] == metric["key"]

    async def test_update_description(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        metric = await _post_metric(client, admin_headers, event_id=event["id"])

        resp = await client.patch(
            f"/metrics/update/{metric['key']}",
            headers=admin_headers,
            json={"description": "New description"},
        )

        assert resp.status_code == 200
        assert resp.json()["description"] == "New description"

    async def test_nonexistent_key(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.patch(
            "/metrics/update/nonexistent_metric_key",
            headers=admin_headers,
            json={"name": "Ghost"},
        )

        assert resp.status_code == 404
        assert resp.json()["code"] == "METRIC_NOT_FOUND"

    async def test_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        metric = await _post_metric(client, admin_headers, event_id=event["id"])

        resp = await client.patch(
            f"/metrics/update/{metric['key']}",
            headers=viewer_headers,
            json={"name": "Hacked"},
        )

        assert resp.status_code == 403


class TestGetMetric:
    async def test_happy_path(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        metric = await _post_metric(client, admin_headers, event_id=event["id"])

        resp = await client.get(f"/metrics/{metric['key']}", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["key"] == metric["key"]
        assert body["name"] == metric["name"]
        assert body["computationType"] == "count"

    async def test_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get("/metrics/nonexistent_metric_key", headers=admin_headers)

        assert resp.status_code == 404
        assert resp.json()["code"] == "METRIC_NOT_FOUND"

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get("/metrics/any_key")
        assert resp.status_code == 401

    async def test_viewer_can_read(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        metric = await _post_metric(client, admin_headers, event_id=event["id"])

        resp = await client.get(f"/metrics/{metric['key']}", headers=viewer_headers)

        assert resp.status_code == 200
        assert resp.json()["key"] == metric["key"]


class TestListMetrics:
    async def test_empty_list(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get("/metrics", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["items"] == []
        assert body["total"] == 0
        assert body["limit"] == 50
        assert body["offset"] == 0

    async def test_returns_created_metrics(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        m1 = await _post_metric(client, admin_headers, event_id=event["id"], name="Metric One")
        m2 = await _post_metric(client, admin_headers, event_id=event["id"], name="Metric Two")

        resp = await client.get("/metrics", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 2
        returned_keys = {item["key"] for item in body["items"]}
        assert m1["key"] in returned_keys
        assert m2["key"] in returned_keys

    async def test_pagination(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        await _post_metric(client, admin_headers, event_id=event["id"], name="First")
        await _post_metric(client, admin_headers, event_id=event["id"], name="Second")

        resp = await client.get("/metrics", headers=admin_headers, params={"limit": 1, "offset": 0})

        assert resp.status_code == 200
        body = resp.json()
        assert body["limit"] == 1
        assert body["total"] == 2
        assert len(body["items"]) == 1

    async def test_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get("/metrics")
        assert resp.status_code == 401

    async def test_viewer_can_list(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        event = await _create_event(client, admin_headers)
        await _post_metric(client, admin_headers, event_id=event["id"])

        resp = await client.get("/metrics", headers=viewer_headers)

        assert resp.status_code == 200
        assert resp.json()["total"] == 1
