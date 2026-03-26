"""Cross-cutting integration tests: full lifecycle scenarios."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

import pytest
from dirty_equals import IsDatetime, IsUUID
from sqlalchemy import update

from src.domain.common.value_objects.value_type import ValueType
from src.infrastructure.persistence.postgres.models.event import EventModel
from tests.e2e.conftest import _login, create_test_user

if TYPE_CHECKING:
    from httpx import AsyncClient

    from src.infrastructure.persistence.postgres.uow import SqlAlchemyUnitOfWork

pytestmark = pytest.mark.asyncio


def _unique_key(prefix: str = "k") -> str:
    return f"{prefix}_{uuid4().hex[:8]}"


def _past_window() -> tuple[str, str]:
    now = datetime.now(UTC)
    to = now - timedelta(seconds=5)
    from_ = to - timedelta(hours=2)
    return from_.isoformat(), to.isoformat()


async def _create_flag(
    client: AsyncClient,
    headers: dict[str, str],
) -> dict[str, Any]:
    payload = {"key": _unique_key("flag"), "valueType": "boolean", "defaultValue": False}
    resp = await client.post("/feature-flags/create", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _create_event(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    name: str = "Test Event",
) -> dict[str, Any]:
    payload = {"key": _unique_key("evt_"), "name": name}
    resp = await client.post("/event/type", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _add_numeric_param_to_event(
    uow: SqlAlchemyUnitOfWork,
    event_id: str,
    param_name: str,
) -> None:
    async with uow as u:
        stmt = (
            update(EventModel)
            .where(EventModel.id == UUID(event_id))
            .values(required_params={param_name: ValueType.DECIMAL})
        )
        await u.session.execute(stmt)
        await u.session.commit()


async def _create_metric(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    event_id: str,
    computation_type: str = "count",
    aggregation_unit: str = "event",
    name: str = "Test Metric",
    **comp_settings_extra: Any,
) -> dict[str, Any]:
    payload = {
        "key": _unique_key("met"),
        "name": name,
        "computationType": computation_type,
        "aggregationUnit": aggregation_unit,
        "computationSettings": {"eventId": event_id, **comp_settings_extra},
    }
    resp = await client.post("/metrics/create", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _create_guardrail(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    metric_id: str,
    threshold: str = "100",
    action: str = "pause",
    scope: str = "per_experiment",
    observation_window_seconds: int = 3600,
) -> dict[str, Any]:
    payload = {
        "metricId": metric_id,
        "threshold": threshold,
        "observationWindowSeconds": observation_window_seconds,
        "action": action,
        "scope": scope,
    }
    resp = await client.post("/guardrails/create", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _create_experiment(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    flag_key: str,
    metric_ids: list[str] | None = None,
    guardrail_ids: list[str] | None = None,
    primary_metric_id: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "flagKey": flag_key,
        "name": "Integration Experiment",
        "audienceShare": "1",
        "variants": [
            {"name": "control", "value": False, "weight": "0.5", "isControl": True},
            {"name": "treatment", "value": True, "weight": "0.5", "isControl": False},
        ],
    }
    if metric_ids is not None:
        payload["metricIds"] = metric_ids
    if guardrail_ids is not None:
        payload["guardrailIds"] = guardrail_ids
    if primary_metric_id is not None:
        payload["primaryMetricId"] = primary_metric_id
    resp = await client.post("/experiments/create", headers=headers, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _start_experiment(
    client: AsyncClient,
    admin_headers: dict[str, str],
    approver_headers: dict[str, str],
    experiment_id: str,
) -> None:
    resp = await client.post(f"/experiments/{experiment_id}/submit-for-review", headers=admin_headers)
    assert resp.status_code == 204, resp.text
    resp = await client.post(
        f"/experiments/{experiment_id}/review",
        headers=approver_headers,
        json={"action": "approved"},
    )
    assert resp.status_code == 204, resp.text
    resp = await client.post(f"/experiments/{experiment_id}/start", headers=admin_headers)
    assert resp.status_code == 204, resp.text


async def _make_decision(
    client: AsyncClient,
    *,
    flag_key: str,
    subject_id: str | None = None,
) -> dict[str, Any]:
    sid = subject_id or str(uuid4())
    resp = await client.post(
        "/decisions/make",
        json={"subjectId": sid, "flagKeys": [flag_key]},
    )
    assert resp.status_code == 200, resp.text
    return {"body": resp.json(), "subject_id": sid}


async def _send_event_occurrence(
    client: AsyncClient,
    *,
    decision_id: str,
    event_key: str,
    subject_id: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    resp = await client.post(
        "/event/occurence",
        json={
            "occurrences": [
                {
                    "decisionId": decision_id,
                    "eventTypeKey": event_key,
                    "eventId": str(uuid4()),
                    "eventTime": datetime.now(UTC).isoformat(),
                    "subjectId": subject_id,
                    "payload": payload or {},
                }
            ]
        },
    )
    assert resp.status_code in (201, 207), resp.text
    return resp.json()


async def _setup_approver(
    client: AsyncClient,
    admin_headers: dict[str, str],
    admin_user: dict[str, Any],
    uow: SqlAlchemyUnitOfWork,
) -> dict[str, str]:
    approver = await create_test_user(
        uow,
        username=f"integ_appr_{uuid4().hex[:6]}",
        email=f"integ_appr_{uuid4().hex[:6]}@test.com",
        roles=("approver", "experimenter"),
    )
    tokens = await _login(client, approver["username"], approver["password"])
    approver_headers = {"Authorization": f"Bearer {tokens['accessToken']}"}
    await client.post(
        "/users/approver-group/add-approver",
        headers=admin_headers,
        json={"targetUserId": str(admin_user["id"]), "approverId": str(approver["id"])},
    )
    return approver_headers


async def _write_metric_log_entries(
    ch_connection: Any,
    entries: list[Any],
) -> None:
    """Write MetricLogEntry items to ClickHouse metric_log table."""
    from src.infrastructure.persistence.clickhouse.metric_log_writer import (
        ClickHouseMetricLogWriter,
    )

    writer = ClickHouseMetricLogWriter(ch_connection)
    await writer.write(entries)


async def _run_guardrail_checker(
    uow: SqlAlchemyUnitOfWork,
    ch_connection: Any,
) -> None:
    """Run the guardrail checker against current DB state."""
    from src.infrastructure.persistence.clickhouse.metric_log_reader import (
        ClickHouseMetricLogReader,
    )
    from src.infrastructure.persistence.postgres.gateways.guardrail_checker import (
        SqlAlchemyGuardrailChecker,
    )

    reader = ClickHouseMetricLogReader(ch_connection)
    async with uow as u:
        checker = SqlAlchemyGuardrailChecker(u.session, reader)
        await checker.check_active_guardrails()
        await u.session.commit()


async def _run_metric_refresher(
    uow: SqlAlchemyUnitOfWork,
    ch_connection: Any,
) -> None:
    """Invoke the scheduler's MetricRefresher to compute metrics and write to metric_log."""
    from src.infrastructure.persistence.clickhouse.metric_computer import ClickHouseMetricComputer
    from src.infrastructure.persistence.clickhouse.metric_log_writer import ClickHouseMetricLogWriter
    from src.infrastructure.persistence.postgres.gateways.metric_refresher import SqlAlchemyMetricRefresher

    metric_computer = ClickHouseMetricComputer(ch_connection)
    metric_log_writer = ClickHouseMetricLogWriter(ch_connection)

    async with uow as u:
        refresher = SqlAlchemyMetricRefresher(u.session, metric_computer, metric_log_writer)
        await refresher.refresh_metrics_for_running_experiments()
        await u.session.commit()


# ---------------------------------------------------------------------------
# Scenario 1: Full lifecycle with metric results
# ---------------------------------------------------------------------------


class TestFullLifecycleWithMetrics:
    """Full lifecycle: flag → event → metric → experiment → decision → report."""

    async def test_full_lifecycle_count_metric(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)
        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Click Count",
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        for _ in range(3):
            decision = await _make_decision(client, flag_key=flag["key"])
            await _send_event_occurrence(
                client,
                decision_id=decision["body"]["decisionId"],
                event_key=event["key"],
                subject_id=decision["subject_id"],
            )

        f, t = _past_window()
        resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["experimentId"] == exp_id
        assert body["id"] == IsUUID()
        results = body["metricResults"]
        assert isinstance(results, list)
        metric_ids_in_results = {r["metricId"] for r in results}
        assert metric["id"] in metric_ids_in_results
        variant_ids_in_results = {r.get("variantId") for r in results}
        assert None in variant_ids_in_results

    async def test_full_lifecycle_sum_metric_with_payload(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)

        await _add_numeric_param_to_event(uow, event["id"], "amount")

        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="sum",
            aggregation_unit="event",
            name="Revenue Sum",
            eventFieldKey="amount",
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        decision = await _make_decision(client, flag_key=flag["key"])
        decision_id = decision["body"]["decisionId"]
        sid = decision["subject_id"]

        for amount in [10, 20, 30]:
            await _send_event_occurrence(
                client,
                decision_id=decision_id,
                event_key=event["key"],
                subject_id=sid,
                payload={"amount": amount},
            )

        f, t = _past_window()
        resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["experimentId"] == exp_id
        results = body["metricResults"]
        assert isinstance(results, list)
        metric_ids_in_results = {r["metricId"] for r in results}
        assert metric["id"] in metric_ids_in_results
        variant_ids = {r.get("variantId") for r in results}
        assert None in variant_ids

    async def test_multiple_metric_types_in_one_experiment(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        """Create count, sum, and avg metrics all tied to the same experiment."""
        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)

        await _add_numeric_param_to_event(uow, event["id"], "price")

        count_metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Event Count",
        )
        sum_metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="sum",
            aggregation_unit="event",
            name="Price Sum",
            eventFieldKey="price",
        )
        avg_metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="avg",
            aggregation_unit="event",
            name="Price Avg",
            eventFieldKey="price",
        )

        all_metric_ids = [count_metric["id"], sum_metric["id"], avg_metric["id"]]

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=all_metric_ids,
            primary_metric_id=count_metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        decision = await _make_decision(client, flag_key=flag["key"])
        decision_id = decision["body"]["decisionId"]
        sid = decision["subject_id"]

        for price in [100, 200, 300]:
            await _send_event_occurrence(
                client,
                decision_id=decision_id,
                event_key=event["key"],
                subject_id=sid,
                payload={"price": price},
            )

        f, t = _past_window()
        resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["experimentId"] == exp_id
        results = body["metricResults"]
        assert isinstance(results, list)
        returned_metric_ids = {r["metricId"] for r in results}
        for mid in all_metric_ids:
            assert mid in returned_metric_ids
        variant_ids = {r.get("variantId") for r in results}
        assert None in variant_ids


# ---------------------------------------------------------------------------
# Scenario 2: Metric dynamics (time-series) in report
# ---------------------------------------------------------------------------


class TestMetricDynamicsInReport:
    """Verify metric_dynamics (time-series) appear in the report after metric_log entries."""

    async def test_report_includes_metric_dynamics(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        from src.application.ports.metric_log_writer import MetricLogEntry

        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)
        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Dynamics Count",
        )

        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="999999",
            action="pause",
            scope="per_experiment",
            observation_window_seconds=7200,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        for _ in range(5):
            decision = await _make_decision(client, flag_key=flag["key"])
            await _send_event_occurrence(
                client,
                decision_id=decision["body"]["decisionId"],
                event_key=event["key"],
                subject_id=decision["subject_id"],
            )

        now = datetime.now(UTC)
        metric_uuid = UUID(metric["id"])
        exp_uuid = UUID(exp_id)

        dynamics_entries = [
            MetricLogEntry(
                experiment_id=exp_uuid,
                variant_id=None,
                metric_id=metric_uuid,
                value=Decimal(3),
                computed_at=now - timedelta(minutes=10),
            ),
            MetricLogEntry(
                experiment_id=exp_uuid,
                variant_id=None,
                metric_id=metric_uuid,
                value=Decimal(5),
                computed_at=now,
            ),
        ]
        await _write_metric_log_entries(ch_connection, dynamics_entries)

        f, t = _past_window()
        gen_resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert gen_resp.status_code == 201, gen_resp.text
        gen_body = gen_resp.json()
        report_id = gen_body["id"]

        # POST /generate must also return metricDynamics
        assert "metricDynamics" in gen_body, "metricDynamics missing from POST /reports/generate response"
        assert isinstance(gen_body["metricDynamics"], list)
        assert len(gen_body["metricDynamics"]) >= 2
        for point in gen_body["metricDynamics"]:
            assert point["metricId"] == metric["id"]
            assert point["computedAt"] == IsDatetime(iso_string=True)

        get_resp = await client.get(f"/reports/{report_id}", headers=admin_headers)
        assert get_resp.status_code == 200
        body = get_resp.json()

        assert body["id"] == report_id
        assert body["experimentId"] == exp_id
        assert "metricDynamics" in body
        assert isinstance(body["metricDynamics"], list)
        assert len(body["metricDynamics"]) >= 2

        for point in body["metricDynamics"]:
            assert point["metricId"] == metric["id"]
            assert point["computedAt"] == IsDatetime(iso_string=True)
            assert point["value"] is not None

    async def test_dynamics_per_variant(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        """Each variant has separate dynamics points."""
        from src.application.ports.metric_log_writer import MetricLogEntry

        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)
        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
        )

        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="999999",
            scope="per_variant",
            observation_window_seconds=3600,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        decision = await _make_decision(client, flag_key=flag["key"])
        await _send_event_occurrence(
            client,
            decision_id=decision["body"]["decisionId"],
            event_key=event["key"],
            subject_id=decision["subject_id"],
        )

        now = datetime.now(UTC)
        metric_uuid = UUID(metric["id"])
        exp_uuid = UUID(exp_id)
        variant_a = uuid4()
        variant_b = uuid4()

        entries = [
            MetricLogEntry(
                experiment_id=exp_uuid,
                variant_id=variant_a,
                metric_id=metric_uuid,
                value=Decimal(10),
                computed_at=now - timedelta(minutes=5),
            ),
            MetricLogEntry(
                experiment_id=exp_uuid,
                variant_id=variant_b,
                metric_id=metric_uuid,
                value=Decimal(15),
                computed_at=now - timedelta(minutes=5),
            ),
            MetricLogEntry(
                experiment_id=exp_uuid,
                variant_id=variant_a,
                metric_id=metric_uuid,
                value=Decimal(20),
                computed_at=now,
            ),
            MetricLogEntry(
                experiment_id=exp_uuid,
                variant_id=variant_b,
                metric_id=metric_uuid,
                value=Decimal(25),
                computed_at=now,
            ),
        ]
        await _write_metric_log_entries(ch_connection, entries)

        f, t = _past_window()
        gen_resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert gen_resp.status_code == 201
        gen_body = gen_resp.json()
        report_id = gen_body["id"]

        # POST /generate must also return per-variant metricDynamics
        assert "metricDynamics" in gen_body
        assert len(gen_body["metricDynamics"]) >= 4
        variant_ids_in_generate = {p["variantId"] for p in gen_body["metricDynamics"] if p.get("variantId")}
        assert len(variant_ids_in_generate) >= 2

        get_resp = await client.get(f"/reports/{report_id}", headers=admin_headers)
        assert get_resp.status_code == 200
        body = get_resp.json()

        assert len(body["metricDynamics"]) >= 4
        variant_ids_seen = {p["variantId"] for p in body["metricDynamics"] if p.get("variantId")}
        assert len(variant_ids_seen) >= 2


# ---------------------------------------------------------------------------
# Scenario 3: Guardrail triggers
# ---------------------------------------------------------------------------


class TestGuardrailTriggersExperimentPause:
    """Guardrail scenarios: metric_log → checker → trigger → experiment paused."""

    async def test_guardrail_pause_on_threshold_breach(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        from src.application.ports.metric_log_writer import MetricLogEntry

        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)

        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Guardrail Metric",
        )

        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="2",
            action="pause",
            scope="per_experiment",
            observation_window_seconds=7200,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        exp_resp = await client.get(f"/experiments/{exp_id}", headers=admin_headers)
        assert exp_resp.json()["status"] == "running"

        for _ in range(5):
            decision = await _make_decision(client, flag_key=flag["key"])
            await _send_event_occurrence(
                client,
                decision_id=decision["body"]["decisionId"],
                event_key=event["key"],
                subject_id=decision["subject_id"],
            )

        now = datetime.now(UTC)
        entries = [
            MetricLogEntry(
                experiment_id=UUID(exp_id),
                variant_id=None,
                metric_id=UUID(metric["id"]),
                value=Decimal(5),
                computed_at=now,
            ),
        ]
        await _write_metric_log_entries(ch_connection, entries)
        await _run_guardrail_checker(uow, ch_connection)

        exp_resp = await client.get(f"/experiments/{exp_id}", headers=admin_headers)
        assert exp_resp.status_code == 200
        status_after = exp_resp.json()["status"]
        assert status_after == "paused", f"Expected paused, got {status_after}"

    async def test_guardrail_does_not_trigger_below_threshold(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        from src.application.ports.metric_log_writer import MetricLogEntry

        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)

        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Safe Metric",
        )

        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="9999",
            action="pause",
            scope="per_experiment",
            observation_window_seconds=7200,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        decision = await _make_decision(client, flag_key=flag["key"])
        await _send_event_occurrence(
            client,
            decision_id=decision["body"]["decisionId"],
            event_key=event["key"],
            subject_id=decision["subject_id"],
        )

        now = datetime.now(UTC)
        entries = [
            MetricLogEntry(
                experiment_id=UUID(exp_id),
                variant_id=None,
                metric_id=UUID(metric["id"]),
                value=Decimal(1),
                computed_at=now,
            ),
        ]
        await _write_metric_log_entries(ch_connection, entries)
        await _run_guardrail_checker(uow, ch_connection)

        exp_resp = await client.get(f"/experiments/{exp_id}", headers=admin_headers)
        assert exp_resp.status_code == 200
        assert exp_resp.json()["status"] == "running"

    async def test_guardrail_report_shows_triggers_and_dynamics(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        """After guardrail triggers, the report includes trigger records and dynamics."""
        from src.application.ports.metric_log_writer import MetricLogEntry

        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers)

        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Trigger Metric",
        )

        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="1",
            action="pause",
            scope="per_experiment",
            observation_window_seconds=3600,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        decision = await _make_decision(client, flag_key=flag["key"])
        await _send_event_occurrence(
            client,
            decision_id=decision["body"]["decisionId"],
            event_key=event["key"],
            subject_id=decision["subject_id"],
        )

        now = datetime.now(UTC)
        entries = [
            MetricLogEntry(
                experiment_id=UUID(exp_id),
                variant_id=None,
                metric_id=UUID(metric["id"]),
                value=Decimal(10),
                computed_at=now,
            ),
        ]
        await _write_metric_log_entries(ch_connection, entries)
        await _run_guardrail_checker(uow, ch_connection)

        f, t = _past_window()
        gen_resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert gen_resp.status_code == 201
        report_id = gen_resp.json()["id"]

        get_resp = await client.get(f"/reports/{report_id}", headers=admin_headers)
        assert get_resp.status_code == 200
        body = get_resp.json()

        assert len(body["guardrailTriggers"]) >= 1
        trigger = body["guardrailTriggers"][0]
        assert trigger["metricId"] == metric["id"]
        assert trigger["action"] == "pause"
        assert Decimal(trigger["actualMetricValue"]) == Decimal(10)
        assert Decimal(trigger["threshold"]) == Decimal(1)
        assert trigger["triggeredAt"] == IsDatetime(iso_string=True)

        assert "metricDynamics" in body
        assert isinstance(body["metricDynamics"], list)
        assert len(body["metricDynamics"]) >= 1

        dynamics_point = body["metricDynamics"][0]
        assert dynamics_point["metricId"] == metric["id"]
        assert dynamics_point["computedAt"] == IsDatetime(iso_string=True)


# ---------------------------------------------------------------------------
# Scenario 4: Metric dynamics populated via real scheduler (MetricRefresher)
# ---------------------------------------------------------------------------


class TestMetricDynamicsViaScheduler:
    """Metric dynamics populated by calling the real scheduler function.

    Flow: create experiment → send events → call MetricRefresher
    (same function used by ARQ scheduler) → generate report →
    verify metricDynamics in both POST /generate and GET /{id}.
    """

    async def test_scheduler_populates_metric_dynamics(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers, name="Scheduler Event")

        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Scheduler Count Metric",
        )

        # Guardrail with a very high threshold — won't trigger, but its
        # presence makes MetricRefresher pick up this experiment.
        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="999999",
            action="pause",
            scope="per_experiment",
            observation_window_seconds=7200,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        # Send several event occurrences so ClickHouse has data to aggregate.
        for _ in range(4):
            decision = await _make_decision(client, flag_key=flag["key"])
            await _send_event_occurrence(
                client,
                decision_id=decision["body"]["decisionId"],
                event_key=event["key"],
                subject_id=decision["subject_id"],
            )

        # Call the real scheduler function — it computes metrics and writes
        # to metric_log, exactly as the ARQ worker does in production.
        await _run_metric_refresher(uow, ch_connection)

        # Generate the report.
        f, t = _past_window()
        gen_resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert gen_resp.status_code == 201, gen_resp.text
        gen_body = gen_resp.json()
        report_id = gen_body["id"]

        # POST /generate must contain metricDynamics written by the refresher.
        assert "metricDynamics" in gen_body, "metricDynamics missing from POST /reports/generate"
        assert isinstance(gen_body["metricDynamics"], list)
        assert len(gen_body["metricDynamics"]) >= 1, (
            "Expected at least one dynamics point after MetricRefresher ran"
        )
        for point in gen_body["metricDynamics"]:
            assert point["metricId"] == metric["id"]
            assert point["computedAt"] == IsDatetime(iso_string=True)
            assert point["value"] is not None

        # GET /{id} must return the same dynamics.
        get_resp = await client.get(f"/reports/{report_id}", headers=admin_headers)
        assert get_resp.status_code == 200
        get_body = get_resp.json()

        assert "metricDynamics" in get_body
        assert len(get_body["metricDynamics"]) >= 1
        for point in get_body["metricDynamics"]:
            assert point["metricId"] == metric["id"]
            assert point["computedAt"] == IsDatetime(iso_string=True)
            assert point["value"] is not None

    async def test_scheduler_multiple_runs_accumulate_dynamics(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
        ch_connection: Any,
    ) -> None:
        """Each scheduler run appends a new dynamics point; report shows all of them."""
        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        event = await _create_event(client, admin_headers, name="Multi-Run Event")

        metric = await _create_metric(
            client,
            admin_headers,
            event_id=event["id"],
            computation_type="count",
            aggregation_unit="event",
            name="Multi-Run Metric",
        )

        guardrail = await _create_guardrail(
            client,
            admin_headers,
            metric_id=metric["id"],
            threshold="999999",
            action="pause",
            scope="per_experiment",
            observation_window_seconds=7200,
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[metric["id"]],
            guardrail_ids=[guardrail["id"]],
            primary_metric_id=metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        # First batch of events + first scheduler run.
        for _ in range(2):
            decision = await _make_decision(client, flag_key=flag["key"])
            await _send_event_occurrence(
                client,
                decision_id=decision["body"]["decisionId"],
                event_key=event["key"],
                subject_id=decision["subject_id"],
            )
        await _run_metric_refresher(uow, ch_connection)

        # Second batch of events + second scheduler run.
        for _ in range(3):
            decision = await _make_decision(client, flag_key=flag["key"])
            await _send_event_occurrence(
                client,
                decision_id=decision["body"]["decisionId"],
                event_key=event["key"],
                subject_id=decision["subject_id"],
            )
        await _run_metric_refresher(uow, ch_connection)

        f, t = _past_window()
        gen_resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert gen_resp.status_code == 201, gen_resp.text
        gen_body = gen_resp.json()

        assert "metricDynamics" in gen_body
        # Two scheduler runs → at least 2 time-series points.
        dynamics = gen_body["metricDynamics"]
        assert len(dynamics) >= 2, (
            f"Expected ≥2 dynamics points after 2 refresher runs, got {len(dynamics)}"
        )
        # All points must belong to our metric.
        assert all(p["metricId"] == metric["id"] for p in dynamics)
        # Values should be non-null (count of events is always ≥ 0).
        assert all(p["value"] is not None for p in dynamics)


# ---------------------------------------------------------------------------
# Scenario 6: Rate metric computation
# ---------------------------------------------------------------------------


class TestRateMetricComputation:
    """Test rate metric (numerator/denominator) in the full flow."""

    async def test_rate_metric_in_report(
        self,
        client: AsyncClient,
        admin_headers: dict[str, str],
        admin_user: dict[str, Any],
        uow: SqlAlchemyUnitOfWork,
    ) -> None:
        approver_headers = await _setup_approver(client, admin_headers, admin_user, uow)

        flag = await _create_flag(client, admin_headers)
        click_event = await _create_event(client, admin_headers, name="Click Event")
        view_event = await _create_event(client, admin_headers, name="View Event")

        rate_metric = await _create_metric(
            client,
            admin_headers,
            event_id=click_event["id"],
            computation_type="rate",
            aggregation_unit="event",
            name="Click-Through Rate",
            denominatorEventId=view_event["id"],
        )

        experiment = await _create_experiment(
            client,
            admin_headers,
            flag_key=flag["key"],
            metric_ids=[rate_metric["id"]],
            primary_metric_id=rate_metric["id"],
        )
        exp_id = experiment["experimentId"]
        await _start_experiment(client, admin_headers, approver_headers, exp_id)

        decision = await _make_decision(client, flag_key=flag["key"])
        decision_id = decision["body"]["decisionId"]
        sid = decision["subject_id"]

        for _ in range(10):
            await _send_event_occurrence(
                client,
                decision_id=decision_id,
                event_key=view_event["key"],
                subject_id=sid,
            )

        for _ in range(3):
            await _send_event_occurrence(
                client,
                decision_id=decision_id,
                event_key=click_event["key"],
                subject_id=sid,
            )

        f, t = _past_window()
        resp = await client.post(
            "/reports/generate",
            headers=admin_headers,
            json={"experimentId": exp_id, "from": f, "to": t},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["experimentId"] == exp_id
        assert isinstance(body["metricResults"], list)
