from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID

if TYPE_CHECKING:
    from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


def _unique_key(prefix: str = "flag") -> str:
    return f"{prefix}_{uuid4().hex[:8]}"


async def _create_flag(
    client: AsyncClient,
    headers: dict[str, str],
) -> dict[str, Any]:
    payload = {
        "key": _unique_key(),
        "valueType": "boolean",
        "defaultValue": False,
    }
    resp = await client.post("/feature-flags/create", headers=headers, json=payload)
    assert resp.status_code == 201
    return resp.json()


async def _create_experiment(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    flag_key: str,
) -> dict[str, Any]:
    payload = {
        "flagKey": flag_key,
        "name": "Report Experiment",
        "audienceShare": "1",
        "variants": [
            {"name": "control", "value": False, "weight": "0.5", "isControl": True},
            {"name": "treatment", "value": True, "weight": "0.5", "isControl": False},
        ],
    }
    resp = await client.post("/experiments/create", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _past_window() -> tuple[str, str]:
    now = datetime.now(UTC)
    to = now - timedelta(minutes=5)
    from_ = to - timedelta(hours=1)
    return from_.isoformat(), to.isoformat()


async def _generate_report(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    experiment_id: str,
    from_: str | None = None,
    to: str | None = None,
) -> Any:
    if from_ is None or to is None:
        f, t = _past_window()
        from_ = from_ or f
        to = to or t

    payload = {
        "experimentId": experiment_id,
        "from": from_,
        "to": to,
    }
    return await client.post("/reports/generate", headers=headers, json=payload)


class TestGenerateReport:
    async def test_generate_success(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        experiment = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await _generate_report(client, admin_headers, experiment_id=experiment["experimentId"])

        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == IsUUID()
        assert body["experimentId"] == experiment["experimentId"]
        assert body["from"] == IsDatetime(iso_string=True)
        assert body["to"] == IsDatetime(iso_string=True)
        assert isinstance(body["metricResults"], list)
        assert isinstance(body["guardrailTriggers"], list)

    async def test_generate_returns_metric_results_and_conflict_stats(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        experiment = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        resp = await _generate_report(client, admin_headers, experiment_id=experiment["experimentId"])
        assert resp.status_code == 201
        body = resp.json()
        assert "metricResults" in body
        assert "guardrailTriggers" in body

    async def test_generate_experiment_not_found(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        fake_id = str(uuid4())
        resp = await _generate_report(client, admin_headers, experiment_id=fake_id)
        assert resp.status_code == 404

    async def test_generate_from_after_to(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        experiment = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        now = datetime.now(UTC)
        from_ = now - timedelta(minutes=5)
        to = now - timedelta(hours=2)

        resp = await _generate_report(
            client,
            admin_headers,
            experiment_id=experiment["experimentId"],
            from_=from_.isoformat(),
            to=to.isoformat(),
        )
        assert resp.status_code == 422

    async def test_generate_future_to(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        experiment = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        now = datetime.now(UTC)
        from_ = now - timedelta(hours=1)
        to = now + timedelta(hours=1)

        resp = await _generate_report(
            client,
            admin_headers,
            experiment_id=experiment["experimentId"],
            from_=from_.isoformat(),
            to=to.isoformat(),
        )
        assert resp.status_code == 422

    async def test_generate_without_auth(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        experiment = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        f, t = _past_window()
        resp = await client.post(
            "/reports/generate",
            json={"experimentId": experiment["experimentId"], "from": f, "to": t},
        )
        assert resp.status_code == 401


class TestGetReport:
    async def test_get_by_id(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        flag = await _create_flag(client, admin_headers)
        experiment = await _create_experiment(client, admin_headers, flag_key=flag["key"])

        gen_resp = await _generate_report(client, admin_headers, experiment_id=experiment["experimentId"])
        assert gen_resp.status_code == 201
        report_id = gen_resp.json()["id"]

        resp = await client.get(f"/reports/{report_id}", headers=admin_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["id"] == report_id
        assert body["experimentId"] == experiment["experimentId"]
        assert body["from"] == IsDatetime(iso_string=True)
        assert body["to"] == IsDatetime(iso_string=True)
        assert body["createdAt"] == IsDatetime(iso_string=True)
        assert body["updatedAt"] == IsDatetime(iso_string=True)
        assert isinstance(body["metricResults"], list)
        assert isinstance(body["guardrailTriggers"], list)

    async def test_get_not_found(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
    ) -> None:
        fake_id = str(uuid4())
        resp = await client.get(f"/reports/{fake_id}", headers=admin_headers)
        assert resp.status_code == 404

    async def test_get_without_auth(
        self,
        client: AsyncClient,
    ) -> None:
        fake_id = str(uuid4())
        resp = await client.get(f"/reports/{fake_id}")
        assert resp.status_code == 401
