import asyncio
from datetime import UTC, date, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from app import (
    endowment_api,
    life_api,
    processing_recovery,
    quote_revisions,
    recovery_store,
)
from app import workspace_repository as workspaces
from app.customer_api import (
    CustomerAdapter,
    CustomerFacts,
    CustomerResult,
    CustomerStatus,
)
from app.endowment_contract import Outcome
from app.endowment_mock import FIXTURE_QUOTE

WORKSPACE, CASE, SESSION, SNAPSHOT, REQUEST, REVISION = (uuid4() for _ in range(6))
NOW = datetime(2026, 12, 29, tzinfo=UTC)
TODAY = date(2026, 12, 29)
CASEDATA = {
    "correlation_id": CASE,
    "workspace_id": WORKSPACE,
    "session_id": SESSION,
    "operation": "endowment",
    "safe_code": "ENDOWMENT_TIMEOUT",
    "created_at": NOW,
    "state": "OPEN",
    "attempts": 0,
    "replay": {"workspace_version": 4},
}
ARGS = ("owner", WORKSPACE, CASE)


@pytest.fixture
def db(monkeypatch):
    connection = MagicMock()
    entered = connection.__enter__.return_value
    cursor = entered.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(recovery_store, "_connect", lambda: connection)
    return entered, cursor


def test_record_storage_failure_returns_safe_correlation(db, caplog):
    conn, _ = db
    conn.execute.side_effect = workspaces.WorkspaceUnavailable
    recovery_store.record(
        *ARGS,
        "endowment",
        "ENDOWMENT_TIMEOUT",
        session=SESSION,
        replay={"answers": {"monthly_contribution": "1000.00"}},
    )
    assert str(CASE) in caplog.text
    assert "1000.00" not in caplog.text


def test_record_uses_owner_and_case_state(db):
    conn, _ = db
    conn.execute.return_value.rowcount = 1
    recovery_store.record(*ARGS, "life", "NO_EFFECTIVE_RELEASE", session=SESSION)
    assert conn.execute.call_args.args[1] == (
        CASE,
        SESSION,
        "life",
        "NO_EFFECTIVE_RELEASE",
        "MANUAL_REQUIRED",
        None,
        None,
        WORKSPACE,
        "owner",
    )


def test_read_protected_case_does_not_expose_replay(db):
    _, cursor = db
    cursor.execute.return_value.fetchone.side_effect = [{"version": 4}, CASEDATA]
    cursor.execute.return_value.fetchall.return_value = [{"action": "RETRY_CLAIMED"}]
    result = recovery_store.detail(*ARGS)
    assert "replay" not in result
    assert result["events"] == [{"action": "RETRY_CLAIMED"}]
    cursor.execute.return_value.fetchone.side_effect = [{"version": 4}]
    assert recovery_store.list_owned("owner", WORKSPACE, 0) == [
        {"action": "RETRY_CLAIMED"}
    ]


@pytest.mark.parametrize("first", [None, {"version": 4}])
def test_returns_same_scope_error_for_missing_workspace_or_case(db, first):
    _, cursor = db
    cursor.execute.return_value.fetchone.side_effect = [first, None]
    with pytest.raises(workspaces.WorkspaceNotFound):
        recovery_store.detail(*ARGS)


def test_claim_and_finish_linked_record_only_one_retry(db):
    _, cursor = db
    cursor.execute.return_value.fetchone.side_effect = [
        {"version": 4},
        CASEDATA,
        {"version": 4},
        CASEDATA | {"attempts": 1, "state": "RETRYING"},
    ]
    assert recovery_store.claim(*ARGS) == CASEDATA
    assert recovery_store.claim(*ARGS) is None
    recovery_store.finish_linked(cursor, CASE, "owner", REVISION)
    labels = [
        call.args[1][2]
        for call in cursor.execute.call_args_list
        if "INSERT INTO processing_exception_event" in call.args[0]
    ]
    assert labels == ["RETRY_CLAIMED", "RETRY_SUCCEEDED"]


@pytest.mark.parametrize(
    "case,version",
    [
        (CASEDATA | {"state": "MANUAL_REQUIRED"}, 4),
        (CASEDATA, 5),
    ],
)
def test_denies_retry_when_ineligible_or_stale(db, case, version):
    _, cursor = db
    cursor.execute.return_value.fetchone.side_effect = [{"version": version}, case]
    with pytest.raises(recovery_store.RecoveryConflict):
        recovery_store.claim(*ARGS)


@pytest.mark.parametrize(
    "case,action,conflict",
    [
        (CASEDATA | {"state": "RETRYING", "active_retry": True}, None, True),
        (
            CASEDATA | {"state": "RETRYING", "active_retry": False},
            "MANUALLY_RESOLVED",
            False,
        ),
        (CASEDATA | {"state": "RESOLVED"}, None, False),
    ],
)
def test_manual_resolution_observes_retry_claim(db, case, action, conflict):
    _, cursor = db
    cursor.execute.return_value.fetchone.side_effect = [{"version": 4}, case]
    if conflict:
        with pytest.raises(recovery_store.RecoveryConflict):
            recovery_store.resolve(*ARGS)
    else:
        recovery_store.resolve(*ARGS)
    labels = [
        call.args[1][2]
        for call in cursor.execute.call_args_list
        if "INSERT INTO processing_exception_event" in call.args[0]
    ]
    assert labels == ([action] if action else [])


@pytest.mark.parametrize(
    "status,result,finishes",
    [
        ("QUOTED", True, False),
        ("TECHNICAL_ERROR", False, True),
    ],
)
def test_endowment_retry_uses_original_context(monkeypatch, status, result, finishes):
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: TODAY)
    monkeypatch.setenv("ADVISOR_ENDOWMENT_API_ORIGIN", "http://127.0.0.1:8011")
    mock = AsyncMock(
        return_value=Outcome(
            status=status, quote=FIXTURE_QUOTE if status == "QUOTED" else None
        )
    )
    monkeypatch.setattr(endowment_api, "evaluate", mock)
    monkeypatch.setattr(
        quote_revisions,
        "prepare_endowment",
        lambda *args: quote_revisions.EndowmentAttempt(
            {"confirmed_age": 35}, 4, None, None
        ),
    )
    save = MagicMock()
    finish = MagicMock()
    monkeypatch.setattr(quote_revisions, "save_endowment", save)
    monkeypatch.setattr(recovery_store, "finish", finish)
    replay = {
        "context": processing_recovery.upstream_context("ENDOWMENT", TODAY),
        "snapshot_id": str(SNAPSHOT),
        "request_id": str(REQUEST),
        "answers": {},
        "last_revision": None,
    }
    case = CASEDATA | {"replay": replay}
    asyncio.run(processing_recovery._perform_retry(*ARGS, case))
    assert mock.await_count == 1
    assert save.called is result
    assert finish.called is finishes
    if result:
        assert save.call_args.kwargs["recovery_case"] == CASE
        assert isinstance(save.call_args.kwargs["started_at"], float)
    monkeypatch.setenv("ADVISOR_ENDOWMENT_API_ORIGIN", "http://127.0.0.1:8012")
    with pytest.raises(recovery_store.RecoveryConflict):
        asyncio.run(processing_recovery._perform_retry(*ARGS, case))
    assert mock.await_count == 1


@pytest.mark.parametrize("operation", ["customer_lookup", "customer_confirmation"])
def test_customer_retry_revalidates_observation(monkeypatch, operation):
    monkeypatch.setattr(processing_recovery, "utc_now", lambda: NOW)
    reference = str(uuid4())
    age = CustomerFacts(
        synthetic_only=True, age=35, observed_at=NOW, source="test", source_version="v1"
    )
    result = CustomerResult(CustomerStatus.FOUND, CASE, age, "FRESH")
    adapter = MagicMock()
    adapter.lookup = AsyncMock(return_value=result)
    monkeypatch.setattr(CustomerAdapter, "from_environment", lambda: adapter)
    monkeypatch.setattr(
        workspaces,
        "get_owned",
        lambda *_: workspaces.Workspace(WORKSPACE, "draft", None, 4),
    )
    confirm, finish = MagicMock(), MagicMock()
    monkeypatch.setattr(workspaces, "confirm_owned", confirm)
    monkeypatch.setattr(recovery_store, "finish", finish)
    payload = {
        "context": processing_recovery.upstream_context("CUSTOMER", TODAY),
        "workspace_version": 4,
        "reference": reference,
        "confirmation": {
            "mode": "customer",
            "version": 4,
            "age": 35,
            "reference": reference,
            "observation": {
                "source": "test",
                "source_version": "v1",
                "age": 35,
                "observed_at": NOW.isoformat(),
                "freshness": "FRESH",
            },
        },
    }
    case = CASEDATA | {"operation": operation, "replay": payload}
    assert asyncio.run(processing_recovery._retry_customer(*ARGS, case))
    adapter.lookup.assert_awaited_once_with(reference, "owner")
    assert confirm.called == (operation == "customer_confirmation")
    assert finish.called == (operation == "customer_lookup")
    if confirm.called:
        assert confirm.call_args.kwargs == {"recovery_case": CASE}
        payload["confirmation"]["observation"]["source_version"] = "older"
        with pytest.raises(recovery_store.RecoveryConflict):
            asyncio.run(processing_recovery._retry_customer(*ARGS, case))
        assert confirm.call_count == 1
