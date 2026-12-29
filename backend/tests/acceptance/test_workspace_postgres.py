import asyncio
import json
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from pathlib import Path
from time import time
from uuid import uuid4

import httpx
import psycopg
import pytest
from pytest_bdd import given, scenarios, then, when
from starlette.datastructures import State
from test_foundation import POSTGRES_IMAGE, pin_cleanup_image  # noqa: F401
from testcontainers.community.postgres import PostgresContainer

from app import life_api
from app.adviser_access import SESSION_COOKIE, AdviserSessions, Session
from app.customer_api import (
    CustomerAdapter,
    CustomerFacts,
    CustomerResult,
    CustomerStatus,
)
from app.main import app

scenarios("../features/workspace.feature")

ORIGIN = "https://advisorone.test"
ISSUER = "https://identity.advisorone.test"
PATH = "/api/v1/workspaces"


@pytest.fixture
def database_url() -> Iterator[str]:
    migrations = Path(__file__).resolve().parents[2] / "migrations"
    with PostgresContainer(POSTGRES_IMAGE, driver=None) as postgres:
        url = postgres.get_connection_url()
        with psycopg.connect(url, autocommit=True) as conn:
            for name in (
                "001_create_quote_workspace.sql",
                "003_create_confirmed_customer_facts.sql",
                "004_create_product_session.sql",
                "005_create_quote_revision.sql",
            ):
                conn.execute((migrations / name).read_text())
        yield url


@pytest.fixture
def sessions(monkeypatch: pytest.MonkeyPatch, database_url: str) -> AdviserSessions:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ADVISOR_PUBLIC_ORIGIN", ORIGIN)
    monkeypatch.setenv("ADVISOR_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_ID", "advisorone")
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_SECRET", "synthetic-test-only")
    monkeypatch.setenv(
        "ADVISOR_OIDC_ADVISERS",
        json.dumps(
            {
                "owner": {"adviser_id": "owner", "active": True},
                "foreign": {"adviser_id": "foreign", "active": True},
            }
        ),
    )
    stores = AdviserSessions()
    monkeypatch.setattr(app, "state", State({"adviser_sessions": stores}))
    return stores


def key(stores: AdviserSessions, subject: str = "owner") -> str:
    return stores.sessions.add(Session(ISSUER, "advisorone", subject), time() + 60)


def request(method: str, path: str, session: str, **kwargs) -> httpx.Response:
    async def run() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=ORIGIN
        ) as client:
            return await client.request(
                method,
                path,
                headers={
                    "origin": ORIGIN,
                    "cookie": f"{SESSION_COOKIE}={session}",
                },
                **kwargs,
            )

    return asyncio.run(run())


@given("an authorised adviser with a new workspace", target_fixture="workspace")
@given(
    "a saved workspace and a user outside its authorised scope",
    target_fixture="workspace",
)
@given(
    "two views of a saved workspace and a successful update from one",
    target_fixture="workspace",
)
def workspace(sessions: AdviserSessions) -> tuple[str, str]:
    owner = key(sessions)
    created = request("POST", PATH, owner)
    assert created.status_code == 201
    return created.headers["location"], owner


@when(
    "the adviser saves permitted draft facts, signs out and signs back in",
    target_fixture="result",
)
def save_and_resume(workspace, sessions):
    path, owner = workspace
    saved = request("PUT", path, owner, json={"version": 1, "draft_age": 35})
    assert saved.status_code == 200
    assert request("POST", "/api/v1/auth/logout", owner).status_code == 204
    assert request("GET", path, owner).status_code == 401
    next_session = key(sessions)
    listed = request("GET", PATH, next_session)
    assert listed.json()["workspaces"] == [saved.json()]
    return request("GET", path, next_session)


@then("the same workspace opens with the saved data and status")
def check_resumed(result) -> None:
    assert result.status_code == 200
    assert result.json()["draft_age"] == 35
    assert result.json()["status"] == "draft"
    assert result.json()["version"] == 2


@when("the user attempts to reopen it", target_fixture="denials")
def use_foreign_scope(workspace, sessions):
    path, _ = workspace
    outsider = key(sessions, "foreign")
    return (
        request("GET", path, outsider),
        request("PUT", path, outsider, json={"version": 1, "draft_age": 50}),
        request("GET", PATH, outsider),
    )


@then("no workspace data is disclosed")
def check_scope(denials) -> None:
    assert [result.status_code for result in denials] == [404, 404, 200]
    assert denials[0].json() == {"detail": "Workspace not found"}
    assert denials[1].json() == {"detail": "Workspace not found"}
    assert denials[2].json()["workspaces"] == []


@when("the other attempts to save its stale state", target_fixture="stale_result")
def use_old_version(workspace):
    path, owner = workspace
    initial = request("GET", path, owner).json()
    assert (
        request(
            "PUT", path, owner, json={"version": initial["version"], "draft_age": 38}
        ).status_code
        == 200
    )
    stale = request(
        "PUT", path, owner, json={"version": initial["version"], "draft_age": 55}
    )
    return stale, request("GET", path, owner)


@then("the service rejects the stale write and keeps the last accepted state")
def check_stale(stale_result) -> None:
    rejected, current = stale_result
    assert rejected.status_code == 409
    assert current.json()["draft_age"] == 38
    assert current.json()["version"] == 2


def test_confirmations_preserve_older_snapshots_and_owner_scope(
    sessions, database_url, monkeypatch
):
    path, owner = workspace(sessions)
    foreign = key(sessions, "foreign")
    endpoint = f"{path}/fact-confirmations"
    prospect = {"mode": "prospect", "version": 1, "age": None}

    def unexpected_lookup():
        pytest.fail("A prospect or unauthorised request must not contact Customer")

    monkeypatch.setattr(CustomerAdapter, "from_environment", unexpected_lookup)
    assert request("POST", endpoint, foreign, json=prospect).status_code == 404
    first = request("POST", endpoint, owner, json=prospect)
    assert first.status_code == 201
    assert request("POST", endpoint, owner, json=prospect).status_code == 409
    second = request("POST", endpoint, owner, json=prospect | {"version": 2, "age": 37})
    assert second.status_code == 201

    with psycopg.connect(database_url) as conn:
        rows = conn.execute(
            """SELECT id::text, workspace_version, mode, confirmed_age
               FROM confirmed_fact_snapshot ORDER BY workspace_version"""
        ).fetchall()
        assert rows == [
            (first.json()["snapshot_id"], 2, "prospect", None),
            (second.json()["snapshot_id"], 3, "prospect", 37),
        ]
        with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
            conn.execute("UPDATE confirmed_fact_snapshot SET confirmed_age = 38")
        conn.rollback()


def test_customer_confirmation_rechecks_observation_and_records_safe_failure(
    sessions, database_url, monkeypatch
):
    path, owner = workspace(sessions)
    reference = "4a82b4d2-6d9c-45f0-9958-b89a42a82923"
    timestamp = datetime.now(UTC)
    source = CustomerFacts(
        synthetic_only=True,
        age=36,
        source="mock",
        source_version="1",
        observed_at=timestamp,
    )
    correlation = uuid4()
    outcome = CustomerResult(CustomerStatus.FOUND, correlation, source, "STALE")

    async def lookup(self, candidate, scope):
        assert (candidate, scope) == (reference, "owner")
        return outcome

    monkeypatch.setattr(
        CustomerAdapter, "from_environment", lambda: object.__new__(CustomerAdapter)
    )
    monkeypatch.setattr(CustomerAdapter, "lookup", lookup)
    lookup_path = f"{path}/customer-lookup"
    endpoint = f"{path}/fact-confirmations"
    response = request("POST", lookup_path, owner, json={"reference": reference})
    assert response.status_code == 200
    observation = response.json()
    assert observation["freshness"] == "STALE"
    assert observation["age"] == 36
    confirmation = {
        "mode": "customer",
        "version": 1,
        "age": 37,
        "reference": reference,
        "observation": observation,
    }
    updated = source.model_copy(update={"source_version": "2"})
    outcome = CustomerResult(CustomerStatus.FOUND, correlation, updated, "STALE")
    assert request("POST", endpoint, owner, json=confirmation).status_code == 409
    outcome = CustomerResult(CustomerStatus.FOUND, correlation, source, "STALE")
    assert request("POST", endpoint, owner, json=confirmation).status_code == 201
    outcome = CustomerResult(CustomerStatus.TECHNICAL_FAILURE, correlation)
    failure = request("POST", lookup_path, owner, json={"reference": reference})
    assert failure.status_code == 503
    assert failure.headers["x-correlation-id"] == str(correlation)
    assert reference not in failure.text

    with psycopg.connect(database_url) as conn:
        assert conn.execute(
            "SELECT confirmed_age, source_version, freshness "
            "FROM confirmed_fact_snapshot"
        ).fetchall() == [(37, "1", "STALE")]
        assert conn.execute(
            "SELECT correlation_id, operation, attempt, safe_code "
            "FROM customer_processing_exception"
        ).fetchall() == [(correlation, "customer_lookup", 1, "CUSTOMER_UNAVAILABLE")]


def test_life_product_session_scopes_snapshot_and_preserves_exact_pricing(
    sessions, release_directory, monkeypatch
):
    path, owner = workspace(sessions)
    collection = f"{path}/product-sessions"
    product_input = {"product_id": "SYN_TERM_LIFE"}
    assert request("POST", collection, owner, json=product_input).status_code == 409

    snapshot = request(
        "POST",
        f"{path}/fact-confirmations",
        owner,
        json={"mode": "prospect", "version": 1, "age": 35},
    )
    assert snapshot.status_code == 201
    created = request("POST", collection, owner, json=product_input)
    assert created.status_code == 200
    product = created.json()
    assert product["snapshot_id"] == snapshot.json()["snapshot_id"]
    assert request("POST", collection, owner, json=product_input).json() == product
    session_path = f"{collection}/{product['id']}"
    assert request("GET", session_path, owner).json() == product
    foreign = key(sessions, "foreign")
    assert request("GET", session_path, foreign).status_code == 404
    assert (
        request(
            "POST", f"{session_path}/evaluate", foreign, json={"facts": {}}
        ).status_code
        == 404
    )

    fixture = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/synthetic_life_pricing.json"
        ).read_text()
    )
    monkeypatch.setenv("ADVISOR_LIFE_RELEASE_DIR", str(release_directory))
    monkeypatch.setenv(
        "ADVISOR_LIFE_RELEASE_MANIFEST_SHA256", fixture["manifest_sha256"]
    )
    monkeypatch.setenv("ADVISOR_LIFE_ENGINE_BUILD", "a" * 40)
    monkeypatch.setattr(
        life_api,
        "utc_valuation_date",
        lambda: date.fromisoformat(fixture["valuation_date"]),
    )
    empty = request("POST", f"{session_path}/evaluate", owner, json={"facts": {}})
    assert empty.status_code == 200
    assert empty.json()["status"] == "INFORMATION_REQUIRED"
    assert "age" in {question["id"] for question in empty.json()["questions"]}

    quote = request(
        "POST", f"{session_path}/evaluate", owner, json={"facts": fixture["defaults"]}
    )
    baseline = request(
        "POST",
        "/api/v1/life-quotes/evaluate",
        owner,
        json={"schema_version": "1.0", **product_input, "facts": fixture["defaults"]},
    )
    assert quote.status_code == baseline.status_code == 200
    assert quote.json() == baseline.json()
    assert quote.json()["quote"]["monthly_premium"] == "390.29"

    changed = request(
        "POST",
        f"{path}/fact-confirmations",
        owner,
        json={"mode": "prospect", "version": 2, "age": 36},
    )
    assert changed.status_code == 201
    next_session = request("POST", collection, owner, json=product_input).json()
    assert next_session["snapshot_id"] == changed.json()["snapshot_id"]
    assert next_session["id"] != product["id"]
    assert request("GET", session_path, owner).json() == product


def test_owned_quote_revision_history_and_retry(
    sessions, release_directory, monkeypatch
):
    path, owner = workspace(sessions)
    confirmation = f"{path}/fact-confirmations"
    snapshot = request(
        "POST", confirmation, owner, json={"mode": "prospect", "version": 1, "age": 35}
    ).json()
    collection = f"{path}/product-sessions"
    product = request(
        "POST", collection, owner, json={"product_id": "SYN_TERM_LIFE"}
    ).json()
    session_path = f"{collection}/{product['id']}"
    history_path = f"{session_path}/revisions"
    fixture = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/synthetic_life_pricing.json"
        ).read_text()
    )
    monkeypatch.setenv("ADVISOR_LIFE_RELEASE_DIR", str(release_directory))
    monkeypatch.setenv(
        "ADVISOR_LIFE_RELEASE_MANIFEST_SHA256", fixture["manifest_sha256"]
    )
    monkeypatch.setenv("ADVISOR_LIFE_ENGINE_BUILD", "a" * 40)
    monkeypatch.setattr(
        life_api,
        "utc_valuation_date",
        lambda: date.fromisoformat(fixture["valuation_date"]),
    )

    def evaluate(facts, snapshot_id, request_key):
        return request(
            "POST",
            f"{session_path}/evaluate",
            owner,
            json={
                "facts": facts,
                "snapshot_id": snapshot_id,
                "request_id": request_key,
            },
        )

    first_key = str(uuid4())
    first = evaluate(fixture["defaults"], snapshot["snapshot_id"], first_key)
    assert first.status_code == 200
    assert first.json()["quote"]["monthly_premium"] == "390.29"
    assert (
        evaluate(fixture["defaults"], snapshot["snapshot_id"], first_key).json()
        == first.json()
    )
    original = request("GET", history_path, owner).json()["revisions"]
    assert len(original) == 1
    assert original[0]["outcome"] == first.json()

    changed = request(
        "POST", confirmation, owner, json={"mode": "prospect", "version": 2, "age": 36}
    ).json()
    stale = evaluate(fixture["defaults"], snapshot["snapshot_id"], first_key)
    assert stale.status_code == 409

    revised = {**fixture["defaults"], "cover_amount": 1_500_000}
    revised_key = str(uuid4())
    with ThreadPoolExecutor(max_workers=2) as executor:
        attempts = [
            executor.submit(evaluate, revised, changed["snapshot_id"], revised_key)
            for _ in range(2)
        ]
    second, duplicate = (attempt.result() for attempt in attempts)
    assert second.status_code == duplicate.status_code == 200
    assert second.json() == duplicate.json()
    assert second.json()["status"] == "QUOTED"
    assert second.json()["quote"]["monthly_premium"] != "390.29"
    assert (
        evaluate(fixture["defaults"], changed["snapshot_id"], revised_key).status_code
        == 409
    )

    monkeypatch.setenv("ADVISOR_LIFE_ENGINE_BUILD", "b" * 40)
    assert evaluate(revised, changed["snapshot_id"], revised_key).status_code == 409
    monkeypatch.delenv("ADVISOR_LIFE_RELEASE_DIR")
    failed = evaluate(revised, changed["snapshot_id"], str(uuid4()))
    assert failed.status_code == 503
    assert "quote" not in failed.json()

    foreign = key(sessions, "foreign")
    assert request("GET", history_path, foreign).status_code == 404
    assert request("POST", "/api/v1/auth/logout", owner).status_code == 204
    resumed = request("GET", history_path, key(sessions)).json()
    assert resumed["current_snapshot_id"] == changed["snapshot_id"]
    assert len(resumed["revisions"]) == 2
    assert resumed["revisions"][1] == original[0]
    assert resumed["revisions"][0]["outcome"] == second.json()
    assert resumed["revisions"][0]["facts"] == revised
    assert resumed["revisions"][0]["snapshot_id"] == changed["snapshot_id"]
