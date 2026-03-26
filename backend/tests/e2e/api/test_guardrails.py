from __future__ import annotations

from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID

if TYPE_CHECKING:
    from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def _unique_key(prefix: str = "evt") -> str:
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


async def _create_metric(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    event_id: str,
    key: str | None = None,
) -> dict[str, Any]:
    payload = {
        "key": key or _unique_key("metric"),
        "name": "Test Metric",
        "computationType": "count",
        "aggregationUnit": "event",
        "computationSettings": {"eventId": event_id},
    }
    resp = await client.post("/metrics/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


async def _seed_metric(client: AsyncClient, headers: dict[str, str]) -> str:
    event = await _create_event(client, headers)
    metric = await _create_metric(client, headers, event_id=event["id"])
    return metric["id"]


async def _post_guardrail(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    metric_id: str,
    threshold: str = "0.05",
    observation_window_seconds: int = 3600,
    action: str = "pause",
    scope: str = "per_variant",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "metricId": metric_id,
        "threshold": threshold,
        "observationWindowSeconds": observation_window_seconds,
        "action": action,
        "scope": scope,
    }
    resp = await client.post("/guardrails/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


class TestCreateGuardrail:
    async def test_create_success(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": metric_id,
                "threshold": "0.05",
                "observationWindowSeconds": 3600,
                "action": "pause",
            },
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == IsUUID()
        assert body["metricId"] == metric_id
        assert body["threshold"] == "0.05"
        assert body["observationWindowSeconds"] == 3600
        assert body["action"] == "pause"
        assert body["scope"] == "per_variant"
        assert body["createdAt"] == IsDatetime(iso_string=True)
        assert body["updatedAt"] == IsDatetime(iso_string=True)

    async def test_create_with_custom_scope(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": metric_id,
                "threshold": "1.5",
                "observationWindowSeconds": 120,
                "action": "rollback_to_control",
                "scope": "per_experiment",
            },
        )

        assert resp.status_code == 201
        body = resp.json()
        assert body["action"] == "rollback_to_control"
        assert body["scope"] == "per_experiment"

    async def test_create_nonexistent_metric(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": str(uuid4()),
                "threshold": "0.05",
                "observationWindowSeconds": 3600,
                "action": "pause",
            },
        )

        assert resp.status_code == 422
        assert resp.json()["code"] == "METRIC_NOT_FOUND"

    async def test_create_negative_threshold(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": metric_id,
                "threshold": "-1",
                "observationWindowSeconds": 3600,
                "action": "pause",
            },
        )

        assert resp.status_code == 422

    async def test_create_zero_threshold(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": metric_id,
                "threshold": "0",
                "observationWindowSeconds": 3600,
                "action": "pause",
            },
        )

        assert resp.status_code == 422

    async def test_create_observation_window_too_small(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": metric_id,
                "threshold": "0.05",
                "observationWindowSeconds": 59,
                "action": "pause",
            },
        )

        assert resp.status_code == 422

    async def test_create_observation_window_exactly_60(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={
                "metricId": metric_id,
                "threshold": "0.05",
                "observationWindowSeconds": 60,
                "action": "pause",
            },
        )

        assert resp.status_code == 201
        assert resp.json()["observationWindowSeconds"] == 60

    async def test_create_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)

        resp = await client.post(
            "/guardrails/create",
            headers=viewer_headers,
            json={
                "metricId": metric_id,
                "threshold": "0.05",
                "observationWindowSeconds": 3600,
                "action": "pause",
            },
        )

        assert resp.status_code == 403
        assert resp.json()["code"] == "NOT_ENOUGH_PERMISSION"

    async def test_create_without_auth(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/guardrails/create",
            json={
                "metricId": str(uuid4()),
                "threshold": "0.05",
                "observationWindowSeconds": 3600,
                "action": "pause",
            },
        )
        assert resp.status_code == 401

    async def test_create_missing_required_fields(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.post(
            "/guardrails/create",
            headers=admin_headers,
            json={"threshold": "0.05"},
        )
        assert resp.status_code == 422


class TestUpdateGuardrail:
    async def test_update_threshold(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.patch(
            f"/guardrails/update/{guardrail['id']}",
            headers=admin_headers,
            json={"threshold": "0.10"},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["threshold"] == "0.10"
        assert body["metricId"] == metric_id

    async def test_update_observation_window(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.patch(
            f"/guardrails/update/{guardrail['id']}",
            headers=admin_headers,
            json={"observationWindowSeconds": 7200},
        )

        assert resp.status_code == 200
        assert resp.json()["observationWindowSeconds"] == 7200

    async def test_update_action(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.patch(
            f"/guardrails/update/{guardrail['id']}",
            headers=admin_headers,
            json={"action": "rollback_to_control"},
        )

        assert resp.status_code == 200
        assert resp.json()["action"] == "rollback_to_control"

    async def test_update_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.patch(
            f"/guardrails/update/{uuid4()}",
            headers=admin_headers,
            json={"threshold": "0.10"},
        )

        assert resp.status_code == 404
        assert resp.json()["code"] == "GUARDRAIL_NOT_FOUND"

    async def test_update_invalid_observation_window(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.patch(
            f"/guardrails/update/{guardrail['id']}",
            headers=admin_headers,
            json={"observationWindowSeconds": 30},
        )

        assert resp.status_code == 422

    async def test_update_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.patch(
            f"/guardrails/update/{guardrail['id']}",
            headers=viewer_headers,
            json={"threshold": "0.10"},
        )

        assert resp.status_code == 403


class TestGetGuardrail:
    async def test_get_by_id(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.get(
            f"/guardrails/{guardrail['id']}",
            headers=admin_headers,
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == guardrail["id"]
        assert body["metricId"] == metric_id
        assert body["threshold"] == "0.05"
        assert body["observationWindowSeconds"] == 3600
        assert body["action"] == "pause"
        assert body["scope"] == "per_variant"

    async def test_get_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get(
            f"/guardrails/{uuid4()}",
            headers=admin_headers,
        )

        assert resp.status_code == 404
        assert resp.json()["code"] == "GUARDRAIL_NOT_FOUND"

    async def test_get_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get(f"/guardrails/{uuid4()}")
        assert resp.status_code == 401


class TestListGuardrails:
    async def test_empty_list(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.get("/guardrails", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["items"] == []
        assert body["total"] == 0
        assert body["limit"] == 50
        assert body["offset"] == 0

    async def test_returns_created_guardrails(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        g1 = await _post_guardrail(client, admin_headers, metric_id=metric_id, threshold="0.05")
        g2 = await _post_guardrail(client, admin_headers, metric_id=metric_id, threshold="0.10")

        resp = await client.get("/guardrails", headers=admin_headers)

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 2
        returned_ids = {item["id"] for item in body["items"]}
        assert g1["id"] in returned_ids
        assert g2["id"] in returned_ids

    async def test_pagination(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        await _post_guardrail(client, admin_headers, metric_id=metric_id, threshold="0.01")
        await _post_guardrail(client, admin_headers, metric_id=metric_id, threshold="0.02")

        resp = await client.get(
            "/guardrails",
            headers=admin_headers,
            params={"limit": 1, "offset": 0},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["limit"] == 1
        assert body["total"] == 2
        assert len(body["items"]) == 1

    async def test_filter_by_metric_id(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id_1 = await _seed_metric(client, admin_headers)
        metric_id_2 = await _seed_metric(client, admin_headers)
        await _post_guardrail(client, admin_headers, metric_id=metric_id_1)
        await _post_guardrail(client, admin_headers, metric_id=metric_id_2)

        resp = await client.get(
            "/guardrails",
            headers=admin_headers,
            params={"metricId": metric_id_1},
        )

        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 1
        assert body["items"][0]["metricId"] == metric_id_1

    async def test_list_without_auth(self, client: AsyncClient) -> None:
        resp = await client.get("/guardrails")
        assert resp.status_code == 401


class TestArchiveGuardrail:
    async def test_archive_success(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.delete(
            f"/guardrails/archive/{guardrail['id']}",
            headers=admin_headers,
        )

        assert resp.status_code == 204

    async def test_archive_then_get_returns_404(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        await client.delete(
            f"/guardrails/archive/{guardrail['id']}",
            headers=admin_headers,
        )

        resp = await client.patch(
            f"/guardrails/update/{guardrail['id']}",
            headers=admin_headers,
            json={"threshold": "0.50"},
        )
        assert resp.status_code == 404

    async def test_archive_nonexistent(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        resp = await client.delete(
            f"/guardrails/archive/{uuid4()}",
            headers=admin_headers,
        )

        assert resp.status_code == 404
        assert resp.json()["code"] == "GUARDRAIL_NOT_FOUND"

    async def test_archive_viewer_forbidden(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        viewer_headers: dict[str, str],
    ) -> None:
        metric_id = await _seed_metric(client, admin_headers)
        guardrail = await _post_guardrail(client, admin_headers, metric_id=metric_id)

        resp = await client.delete(
            f"/guardrails/archive/{guardrail['id']}",
            headers=viewer_headers,
        )

        assert resp.status_code == 403
