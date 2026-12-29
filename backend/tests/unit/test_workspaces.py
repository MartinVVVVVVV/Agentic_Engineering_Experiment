import asyncio
import json
from time import time
from uuid import UUID

import httpx
import pytest
from starlette.datastructures import State

from app import workspace_repository as repo
from app.adviser_access import SESSION_COOKIE, AdviserSessions, Session
from app.main import app

ORIGIN = "https://advisorone.test"
ISSUER = "https://identity.advisorone.test"
PATH = "/api/v1/workspaces"


@pytest.fixture
def adviser_sessions(monkeypatch: pytest.MonkeyPatch) -> tuple[str, str]:
    monkeypatch.setenv("ADVISOR_PUBLIC_ORIGIN", ORIGIN)
    monkeypatch.setenv("ADVISOR_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_ID", "advisorone")
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_SECRET", "synthetic-fixture")
    monkeypatch.setenv(
        "ADVISOR_OIDC_ADVISERS",
        json.dumps(
            {
                "first": {"adviser_id": "first", "active": True},
                "second": {"adviser_id": "second", "active": True},
            }
        ),
    )
    stores = AdviserSessions()
    monkeypatch.setattr(app, "state", State({"adviser_sessions": stores}))
    return (
        stores.sessions.add(Session(ISSUER, "advisorone", "first"), time() + 60),
        stores.sessions.add(Session(ISSUER, "advisorone", "second"), time() + 60),
    )


def exchange(
    method, path=PATH, *, session=None, origin=ORIGIN, **kwargs
) -> httpx.Response:
    async def run() -> httpx.Response:
        headers = {"origin": origin}
        if session:
            headers["cookie"] = f"{SESSION_COOKIE}={session}"
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url=ORIGIN,
        ) as client:
            return await client.request(method, path, headers=headers, **kwargs)

    return asyncio.run(run())


def test_workspace_requires_adviser_and_same_origin(adviser_sessions) -> None:
    assert exchange("GET").status_code == 401
    response = exchange(
        "POST", session=adviser_sessions[0], origin="https://other.test"
    )
    assert response.status_code == 403


def test_missing_postgres_returns_safe_failure(adviser_sessions, monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = exchange("POST", session=adviser_sessions[0])
    assert response.status_code == 503
    assert response.json() == {"detail": "Workspace storage unavailable"}


@pytest.mark.parametrize("value", [True, 35.0, "35", -1, 121])
def test_reject_invalid_age_without_echoing_it(adviser_sessions, value) -> None:
    response = exchange(
        "PUT",
        PATH + "/1fc799ee-840f-4ffe-9e01-b4f0805b36f6",
        session=adviser_sessions[0],
        json={"version": 1, "draft_age": value},
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Invalid workspace draft"}


def test_reject_unapproved_facts_and_oversized_payload(adviser_sessions) -> None:
    path = PATH + "/1fc799ee-840f-4ffe-9e01-b4f0805b36f6"
    unexpected = {"version": 1, "draft_age": 35, "customer_reference": "not-permitted"}
    invalid = exchange("PUT", path, session=adviser_sessions[0], json=unexpected)
    oversized = exchange("PUT", path, session=adviser_sessions[0], content=b" " * 1025)
    assert invalid.status_code == 422
    assert oversized.status_code == 413


def test_routes_use_the_authenticated_owner(adviser_sessions, monkeypatch) -> None:
    workspace_id = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    initial = repo.Workspace(workspace_id, "draft", None, 1)
    updated = repo.Workspace(workspace_id, "draft", 39, 2)
    seen = []

    def create(owner):
        seen.append(("create", owner))
        return initial

    def lookup(owner, requested):
        seen.append(("read", owner, requested))
        if owner != "first":
            raise repo.WorkspaceNotFound()
        return initial

    def list_for_owner(owner, offset, limit):
        seen.append(("list", owner, offset, limit))
        return [initial, updated]

    def save(owner, requested, version, age):
        seen.append(("save", owner, requested, version, age))
        if version != 1:
            raise repo.WorkspaceStale()
        return updated

    for name, fake in (
        ("create", create),
        ("get_owned", lookup),
        ("list_owned", list_for_owner),
        ("save_owned", save),
    ):
        monkeypatch.setattr(repo, name, fake)
    owner, foreign = adviser_sessions
    created = exchange("POST", session=owner)
    assert created.status_code == 201
    path = created.headers["location"]
    assert created.headers["cache-control"] == "no-store"
    assert exchange("GET", path, session=owner).json()["status"] == "draft"
    denied = exchange("GET", path, session=foreign)
    assert denied.json() == {"detail": "Workspace not found"}
    listing = exchange("GET", PATH + "?offset=0&limit=1", session=owner)
    assert listing.json()["next_offset"] == 1
    saved = exchange("PUT", path, session=owner, json={"version": 1, "draft_age": 39})
    assert saved.json()["draft_age"] == 39
    stale = exchange("PUT", path, session=owner, json={"version": 2, "draft_age": 44})
    assert stale.status_code == 409
    assert seen == [
        ("create", "first"),
        ("read", "first", workspace_id),
        ("read", "second", workspace_id),
        ("list", "first", 0, 2),
        ("save", "first", workspace_id, 1, 39),
        ("save", "first", workspace_id, 2, 44),
    ]


@pytest.mark.parametrize("status", ["DENIED", "NOT_FOUND"])
def test_customer_lookup_returns_same_safe_message(
    adviser_sessions, monkeypatch, status
):
    from app.customer_api import CustomerAdapter, CustomerResult, CustomerStatus

    workspace_id = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    reference = "4a82b4d2-6d9c-45f0-9958-b89a42a82923"
    monkeypatch.setattr(
        repo, "get_owned", lambda owner, key: repo.Workspace(key, "draft", None, 1)
    )

    async def lookup(self, lookup_reference, owner):
        assert (lookup_reference, owner) == (reference, "first")
        return CustomerResult(CustomerStatus(status), workspace_id)

    monkeypatch.setattr(
        CustomerAdapter, "from_environment", lambda: object.__new__(CustomerAdapter)
    )
    monkeypatch.setattr(CustomerAdapter, "lookup", lookup)
    from app import experiment_evidence

    recorded = []
    monkeypatch.setattr(
        experiment_evidence, "record_customer_lookup", lambda *a: recorded.append(a)
    )
    result = exchange(
        "POST",
        f"{PATH}/{workspace_id}/customer-lookup",
        session=adviser_sessions[0],
        json={"reference": reference},
    )
    assert recorded == [("first", workspace_id, workspace_id)]
    assert result.json() == {
        "detail": "Customer facts are unavailable for this reference"
    }
    assert result.status_code == 404


def test_prospect_confirmation_has_no_customer_lookup(adviser_sessions, monkeypatch):
    from app.customer_api import CustomerAdapter

    workspace_id = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    monkeypatch.setattr(
        repo, "get_owned", lambda owner, key: repo.Workspace(key, "draft", None, 1)
    )
    monkeypatch.delenv("DATABASE_URL", raising=False)

    def deny_customer_call():
        pytest.fail("Prospect flow contacted Customer")

    monkeypatch.setattr(CustomerAdapter, "from_environment", deny_customer_call)
    result = exchange(
        "POST",
        f"{PATH}/{workspace_id}/fact-confirmations",
        session=adviser_sessions[0],
        json={"mode": "prospect", "version": 1, "age": None},
    )
    assert result.status_code == 503
    assert result.json() == {"detail": "Workspace storage unavailable"}


def test_unsupported_product_returns_safe_outcome(adviser_sessions, monkeypatch):
    workspace_id = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    monkeypatch.setattr(
        repo, "get_owned", lambda owner, key: repo.Workspace(key, "draft", None, 1)
    )
    response = exchange(
        "POST",
        f"{PATH}/{workspace_id}/product-sessions",
        session=adviser_sessions[0],
        json={"product_id": "other"},
    )
    assert response.status_code == 422
    assert response.json()["reason_codes"] == ["UNSUPPORTED_PRODUCT"]


def test_product_evaluation_checks_foreign_workspace_before_engine(
    adviser_sessions, monkeypatch
):
    workspace_id = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    product_session = "7e357d75-870b-4acc-95e5-f364da947c56"
    checked = []

    def reject(owner, requested):
        checked.append((owner, requested))
        raise repo.WorkspaceNotFound()

    monkeypatch.setattr(repo, "get_owned", reject)
    response = exchange(
        "POST",
        f"{PATH}/{workspace_id}/product-sessions/{product_session}/evaluate",
        session=adviser_sessions[1],
        json={"facts": {}},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Workspace not found"}
    assert checked == [("second", workspace_id)]


def test_revision_scope_pagination_and_edit_questions(
    adviser_sessions, monkeypatch, release
):
    from datetime import date

    from app import life_api, quote_revisions
    from app import product_session_repository as sessions

    workspace = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    product = UUID("7e357d75-870b-4acc-95e5-f364da947c56")
    root = f"{PATH}/{workspace}/product-sessions"
    monkeypatch.setattr(
        repo, "get_owned", lambda owner, key: repo.Workspace(key, "draft", None, 2)
    )
    monkeypatch.setattr(
        sessions,
        "list_owned",
        lambda *args: (
            [sessions.ProductSession(product, workspace, "SYN_TERM_LIFE")] * 21
        ),
    )

    def history(owner, workspace_id, session_id, offset):
        assert (workspace_id, session_id, offset) == (workspace, product, 20)
        if owner != "first":
            raise repo.WorkspaceNotFound()
        return {
            "product_id": "SYN_TERM_LIFE",
            "current_snapshot_id": workspace,
            "revisions": [],
            "next_offset": None,
        }

    monkeypatch.setattr(quote_revisions, "history", history)
    monkeypatch.setattr(
        life_api,
        "evaluation_context",
        lambda: life_api.EvaluationContext(date(2026, 12, 24), release, "a" * 40),
    )
    owner, foreign = adviser_sessions
    index = exchange("GET", root, session=owner)
    assert index.json()["next_offset"] == 20
    assert len(index.json()["sessions"]) == 20
    path = f"{root}/{product}/revisions?offset=20"
    found = exchange("GET", path, session=owner)
    assert found.headers["cache-control"] == "no-store"
    assert found.json()["current_snapshot_id"] == str(workspace)
    assert {"age", "cover_amount", "term_years"} <= {
        question["id"] for question in found.json()["edit_questions"]
    }
    assert exchange("GET", path, session=foreign).status_code == 404


def test_revision_evaluation_requires_paired_context_and_rejects_stale_replay(
    adviser_sessions, monkeypatch
):
    from app import product_session_repository as sessions
    from app import quote_revisions

    workspace = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    product = UUID("7e357d75-870b-4acc-95e5-f364da947c56")
    monkeypatch.setattr(
        repo, "get_owned", lambda owner, key: repo.Workspace(key, "draft", None, 2)
    )
    monkeypatch.setattr(
        sessions,
        "get_owned",
        lambda *args: sessions.ProductSession(product, workspace, "SYN_TERM_LIFE"),
    )

    def evaluate(
        owner, workspace_id, session_id, facts, snapshot, request, correlation
    ):
        assert (owner, workspace_id, session_id, facts, snapshot, request) == (
            "first",
            workspace,
            product,
            {"age": 35},
            workspace,
            product,
        )
        assert correlation
        raise quote_revisions.EvaluationStale()

    monkeypatch.setattr(quote_revisions, "evaluate", evaluate)
    path = f"{PATH}/{workspace}/product-sessions/{product}/evaluate"
    body = {"facts": {"age": 35}, "snapshot_id": str(workspace)}
    assert (
        exchange("POST", path, session=adviser_sessions[0], json=body).status_code
        == 422
    )
    response = exchange(
        "POST",
        path,
        session=adviser_sessions[0],
        json={**body, "request_id": str(product)},
    )
    assert response.status_code == 409
    assert response.headers["cache-control"] == "no-store"


def test_preference_routes_bind_scope_and_hide_stale_selection(
    adviser_sessions, monkeypatch
):
    from datetime import date

    from app import product_session_repository as sessions
    from app import quote_preferences

    workspace = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    session = UUID("7e357d75-870b-4acc-95e5-f364da947c56")
    revision = UUID("4a82b4d2-6d9c-45f0-9958-b89a42a82923")
    endpoint = f"{PATH}/{workspace}/product-sessions/{session}/preference"

    def owned(owner, workspace_id, session_id):
        assert (workspace_id, session_id) == (workspace, session)
        if owner != "first":
            raise repo.WorkspaceNotFound()
        return sessions.ProductSession(session, workspace, "SYN_TERM_LIFE")

    def read(owner, workspace_id, session_id):
        owned(owner, workspace_id, session_id)
        return quote_preferences._view(
            {"request_id": revision}, False, date(2026, 12, 29)
        )

    def select(owner, workspace_id, session_id, candidate, attempt, expected):
        assert owned(owner, workspace_id, session_id).id == session
        assert (candidate, attempt, expected) == (revision, session, None)
        raise quote_preferences.PreferenceConflict()

    monkeypatch.setattr(sessions, "get_owned", owned)
    monkeypatch.setattr(quote_preferences, "read", read)
    monkeypatch.setattr(quote_preferences, "select", select)
    first, foreign = adviser_sessions
    assert exchange("GET", endpoint, session=foreign).status_code == 404
    found = exchange("GET", endpoint, session=first)
    assert found.status_code == 200
    assert found.json() == {
        "version": str(revision),
        "current": None,
        "valuation_date": "2026-12-29",
    }
    assert found.headers["cache-control"] == "no-store"
    payload = {
        "revision_id": str(revision),
        "request_id": str(session),
        "expected_preference": None,
    }
    denied = exchange(
        "POST", endpoint, session=first, origin="https://other.test", json=payload
    )
    assert denied.status_code == 403
    assert (
        exchange(
            "POST", endpoint, session=first, json={**payload, "actor": "second"}
        ).status_code
        == 422
    )
    stale = exchange("POST", endpoint, session=first, json=payload)
    assert stale.status_code == 409
    assert stale.headers["cache-control"] == "no-store"
    assert str(revision) not in stale.text


def test_recovery_requires_an_explicit_operator_grant(adviser_sessions, monkeypatch):
    monkeypatch.delenv("ADVISOR_RECOVERY_OPERATORS", raising=False)
    response = exchange(
        "GET",
        f"{PATH}/1fc799ee-840f-4ffe-9e01-b4f0805b36f6/processing-exceptions",
        session=adviser_sessions[0],
    )
    assert response.status_code == 403
    assert response.json() == {"detail": "Recovery operation denied"}


def test_customer_failure_with_store_unavailable_preserves_safe_result(
    adviser_sessions, monkeypatch, caplog
):
    from app import recovery_store
    from app.customer_api import CustomerAdapter, CustomerResult, CustomerStatus

    workspace_id = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
    reference = "4a82b4d2-6d9c-45f0-9958-b89a42a82923"
    correlation = UUID("c87f9019-d45b-4713-b82a-fc335d46c04c")
    monkeypatch.setattr(
        repo, "get_owned", lambda owner, key: repo.Workspace(key, "draft", None, 1)
    )

    async def timeout(self, requested_reference, owner):
        assert (requested_reference, owner) == (reference, "first")
        return CustomerResult(
            CustomerStatus.TECHNICAL_FAILURE,
            correlation,
            failure_code="CUSTOMER_TIMEOUT",
        )

    def unavailable():
        raise repo.WorkspaceUnavailable()

    monkeypatch.setattr(
        CustomerAdapter, "from_environment", lambda: object.__new__(CustomerAdapter)
    )
    monkeypatch.setattr(CustomerAdapter, "lookup", timeout)
    monkeypatch.setattr(recovery_store, "_connect", unavailable)
    response = exchange(
        "POST",
        f"{PATH}/{workspace_id}/customer-lookup",
        session=adviser_sessions[0],
        json={"reference": reference},
    )
    assert response.status_code == 503
    assert response.headers["x-correlation-id"] == str(correlation)
    assert response.json() == {
        "detail": "Customer service unavailable. Retry this lookup."
    }
    assert str(correlation) in caplog.text
    assert "Recovery evidence unavailable" in caplog.text
    assert reference not in response.text + caplog.text
