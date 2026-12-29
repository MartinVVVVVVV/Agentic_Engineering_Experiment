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
                "002_create_life_release_registry.sql",
                "003_create_confirmed_customer_facts.sql",
                "004_create_product_session.sql",
                "005_create_quote_revision.sql",
                "006_create_quote_preference.sql",
                "007_create_processing_recovery.sql",
                "008_create_experiment_evidence.sql",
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


def test_preference_is_owned_idempotent_and_valid_only_for_current_confirmed_inputs(
    sessions, release_directory, monkeypatch, database_url
):
    path, owner = workspace(sessions)
    confirmation = f"{path}/fact-confirmations"
    confirmed = request(
        "POST", confirmation, owner, json={"mode": "prospect", "version": 1, "age": 35}
    ).json()
    collection = f"{path}/product-sessions"
    product = request(
        "POST", collection, owner, json={"product_id": "SYN_TERM_LIFE"}
    ).json()
    route = f"{collection}/{product['id']}"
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
    today = date.fromisoformat(fixture["valuation_date"])
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: today)

    def evaluate(facts, snapshot=confirmed):
        result = request(
            "POST",
            f"{route}/evaluate",
            owner,
            json={
                "facts": facts,
                "snapshot_id": snapshot["snapshot_id"],
                "request_id": str(uuid4()),
            },
        )
        assert result.status_code == 200
        return request("GET", f"{route}/revisions", owner).json()["revisions"][0]["id"]

    def select(revision, *, expected=None, attempt=None, adviser=owner):
        return request(
            "POST",
            f"{route}/preference",
            adviser,
            json={
                "revision_id": revision,
                "expected_preference": expected,
                "request_id": attempt or str(uuid4()),
            },
        )

    def current():
        response = request("GET", f"{route}/preference", owner)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        return response.json()

    original = evaluate(fixture["defaults"])
    incomplete = evaluate({})
    foreign = key(sessions, "foreign")
    assert request("GET", f"{route}/preference", foreign).status_code == 404
    assert select(original, adviser=foreign).status_code == 404
    assert select(str(uuid4())).status_code == 404
    assert select(incomplete).status_code == 409
    assert current()["current"] is None

    attempt = str(uuid4())
    with ThreadPoolExecutor(max_workers=2) as executor:
        retries = [executor.submit(select, original, attempt=attempt) for _ in range(2)]
    selected, replay = (retry.result() for retry in retries)
    assert selected.status_code == replay.status_code == 200
    assert selected.json() == replay.json()
    previous = current()
    assert previous["current"]["revision_id"] == original
    assert previous["current"]["actor_adviser_id"] == "owner"
    assert previous["current"]["selected_at"]
    assert previous["current"]["reference"]
    assert select(incomplete, expected=previous["version"]).status_code == 409
    assert current() == previous

    newer = request(
        "POST", confirmation, owner, json={"mode": "prospect", "version": 2, "age": 36}
    ).json()
    withheld = current()
    assert withheld["version"] == previous["version"]
    assert withheld["current"] is None
    assert previous["current"]["reference"] not in json.dumps(withheld)
    assert select(original, attempt=attempt).status_code == 409

    revised = evaluate({**fixture["defaults"], "cover_amount": 2_000_000}, newer)
    replacement = select(revised, expected=previous["version"])
    assert replacement.status_code == 200
    assert replacement.json()["current"]["revision_id"] == revised
    assert (
        replacement.json()["current"]["reference"] != previous["current"]["reference"]
    )

    # A change in confirmed product answers also withholds handoff in the same snapshot.
    regenerated = evaluate(fixture["defaults"], newer)
    assert current()["current"] is None
    assert select(revised, expected=replacement.json()["version"]).status_code == 409
    refreshed = select(regenerated, expected=replacement.json()["version"])
    assert refreshed.status_code == 200
    assert request("POST", "/api/v1/auth/logout", owner).status_code == 204
    assert (
        request("GET", f"{route}/preference", key(sessions)).json() == refreshed.json()
    )

    today = date.fromisoformat(fixture["valid_until_exclusive"])
    live = request("GET", f"{route}/preference", key(sessions)).json()
    assert live["current"] is None
    expired = select(regenerated, expected=live["version"], adviser=key(sessions))
    assert expired.status_code == 409
    with psycopg.connect(database_url) as conn:
        history = conn.execute(
            "SELECT reference, actor_adviser_id FROM quote_preference "
            "ORDER BY event_order"
        ).fetchall()
        assert [(str(reference), actor) for reference, actor in history] == [
            (previous["current"]["reference"], "owner"),
            (replacement.json()["current"]["reference"], "owner"),
            (refreshed.json()["current"]["reference"], "owner"),
        ]

    monkeypatch.setenv("ADVISOR_EXPERIMENT_REVIEWERS", '["owner", "foreign"]')
    events = request("GET", "/api/v1/experiment/audit", key(sessions)).json()["events"]
    preference_events = [
        event for event in events if event["action"] == "quote_preference"
    ]
    assert {event["reference"] for event in preference_events} == {
        str(reference) for reference, _ in history
    }
    assert (
        request("GET", "/api/v1/experiment/audit", key(sessions, "foreign")).json()[
            "events"
        ]
        == []
    )


def test_endowment_journey_with_real_mock_preserves_life(
    sessions, release_directory, monkeypatch, endowment_http
):
    path, owner = workspace(sessions)
    snapshot = request(
        "POST",
        f"{path}/fact-confirmations",
        owner,
        json={"mode": "prospect", "version": 1, "age": 35},
    ).json()["snapshot_id"]
    collection = f"{path}/product-sessions"
    fixture = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/synthetic_life_pricing.json"
        ).read_text()
    )
    today = date.fromisoformat(fixture["valuation_date"])
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: today)
    monkeypatch.setenv("ADVISOR_LIFE_RELEASE_DIR", str(release_directory))
    monkeypatch.setenv(
        "ADVISOR_LIFE_RELEASE_MANIFEST_SHA256", fixture["manifest_sha256"]
    )
    monkeypatch.setenv("ADVISOR_LIFE_ENGINE_BUILD", "a" * 40)
    monkeypatch.setenv(
        "ADVISOR_ENDOWMENT_SERVICE_TOKEN", "synthetic-endowment-fixture-only"
    )

    def product_route(product):
        opened = request("POST", collection, owner, json={"product_id": product})
        assert opened.status_code == 200
        return f"{collection}/{opened.json()['id']}"

    def evaluate(route, facts, request_id=None, adviser=owner):
        return request(
            "POST",
            f"{route}/evaluate",
            adviser,
            json={
                "facts": facts,
                "snapshot_id": snapshot,
                "request_id": request_id or str(uuid4()),
            },
        )

    def history(route):
        return request("GET", f"{route}/revisions", owner).json()["revisions"]

    def prefer(route, revision):
        return request(
            "POST",
            f"{route}/preference",
            owner,
            json={
                "revision_id": revision,
                "request_id": str(uuid4()),
                "expected_preference": None,
            },
        )

    life = product_route("SYN_TERM_LIFE")
    priced_life = evaluate(life, fixture["defaults"])
    assert priced_life.json()["quote"]["monthly_premium"] == "390.29"
    life_history = history(life)
    life_preference = prefer(life, life_history[0]["id"]).json()

    endowment = product_route("SYN_ENDOWMENT")
    assert endowment != life
    for product, route in [("SYN_TERM_LIFE", life), ("SYN_ENDOWMENT", endowment)]:
        scoped = request("GET", f"{collection}?product_id={product}", owner).json()[
            "sessions"
        ]
        assert [item["id"] for item in scoped] == [route.rsplit("/", 1)[1]]

    values = {"monthly_contribution": "1000.00", "term_years": 5}
    outbound = []

    def capture(payload, headers):
        outbound.append((payload, {name for name in headers}))

    with endowment_http(observe=capture) as url:
        monkeypatch.setenv(
            "ADVISOR_ENDOWMENT_API_ORIGIN", url.removesuffix("/v1/endowment/evaluate")
        )
        assert evaluate(endowment, values | {"confirmed_age": 80}).status_code == 422
        assert (
            evaluate(endowment, values, adviser=key(sessions, "foreign")).status_code
            == 404
        )
        missing = evaluate(endowment, {})
        assert [q["id"] for q in missing.json()["questions"]] == [
            "monthly_contribution",
            "term_years",
        ]
        attempt = str(uuid4())
        priced = evaluate(endowment, values, attempt)
        assert priced.status_code == 200
        assert evaluate(endowment, values, attempt).json() == priced.json()
        quote = priced.json()["quote"]
        assert quote == {
            "source_quote_id": "SYN-ENDOWMENT-001",
            "currency": "ZAR",
            **values,
            "illustration": "60000.00",
            "valid_until_exclusive": "2028-01-01",
            "conditions": [
                "SYNTHETIC_DEMONSTRATION_ONLY",
                "ILLUSTRATION_NOT_GUARANTEED",
            ],
        }
    assert [body["facts"] for body, _ in outbound] == [
        {"confirmed_age": 35},
        {"confirmed_age": 35, **values},
    ]
    assert all(
        "cookie" not in headers and "x-adviser-scope" not in headers
        for _, headers in outbound
    )
    endowment_history = history(endowment)
    assert len(endowment_history) == 2
    assert prefer(life, endowment_history[0]["id"]).status_code == 404
    preferred = prefer(endowment, endowment_history[0]["id"])
    assert preferred.status_code == 200
    assert (
        preferred.json()["current"]["reference"]
        != life_preference["current"]["reference"]
    )

    other, _ = workspace(sessions)
    unconfirmed = request(
        "POST",
        f"{other}/fact-confirmations",
        owner,
        json={
            "mode": "prospect",
            "version": 1,
            "age": None,
        },
    ).json()["snapshot_id"]
    other_product = request(
        "POST",
        f"{other}/product-sessions",
        owner,
        json={
            "product_id": "SYN_ENDOWMENT",
        },
    ).json()["id"]
    with endowment_http() as url:
        monkeypatch.setenv(
            "ADVISOR_ENDOWMENT_API_ORIGIN", url.removesuffix("/v1/endowment/evaluate")
        )
        missing_age = request(
            "POST",
            f"{other}/product-sessions/{other_product}/evaluate",
            owner,
            json={
                "facts": values,
                "snapshot_id": unconfirmed,
                "request_id": str(uuid4()),
            },
        ).json()
    assert missing_age["status"] == "INFORMATION_REQUIRED"
    assert [q["id"] for q in missing_age["questions"]] == ["confirmed_age"]

    for mode in ("delay", "malformed", "unavailable"):
        with endowment_http(mode) as url:
            monkeypatch.setenv(
                "ADVISOR_ENDOWMENT_API_ORIGIN",
                url.removesuffix("/v1/endowment/evaluate"),
            )
            failed = evaluate(endowment, values)
            assert failed.status_code == 503
            assert failed.json()["status"] == "TECHNICAL_ERROR"
            assert "quote" not in failed.json()
            assert failed.headers["x-correlation-id"]
        assert history(endowment) == endowment_history
        assert history(life) == life_history
        assert request("GET", f"{life}/preference", owner).json() == life_preference

    today = date(2028, 1, 1)
    assert request("GET", f"{endowment}/preference", owner).json()["current"] is None


def test_scoped_processing_recovery_single_effect_and_stale_context(
    sessions, monkeypatch, database_url
):
    from app import endowment_api
    from app.endowment_contract import Outcome
    from app.endowment_mock import FIXTURE_QUOTE

    monkeypatch.setenv("ADVISOR_ENDOWMENT_API_ORIGIN", "http://127.0.0.1:8011")
    monkeypatch.setenv("ADVISOR_RECOVERY_OPERATORS", '["owner","foreign"]')
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: date(2026, 12, 29))
    path, owner = workspace(sessions)
    confirmation = {"mode": "prospect", "version": 1, "age": 35}
    snapshot = request("POST", f"{path}/fact-confirmations", owner, json=confirmation)
    opened = request(
        "POST", f"{path}/product-sessions", owner, json={"product_id": "SYN_ENDOWMENT"}
    )
    quote = f"{path}/product-sessions/{opened.json()['id']}"
    cases = f"{path}/processing-exceptions"
    calls = []
    fault = "ENDOWMENT_TEMPORARY_OUTAGE"

    async def dependency(facts, correlation):
        calls.append(correlation)
        if fault:
            result = Outcome(status="TECHNICAL_ERROR")
            result._failure_code = fault
            return result
        return Outcome(status="QUOTED", quote=FIXTURE_QUOTE)

    monkeypatch.setattr(endowment_api, "evaluate", dependency)

    def evaluate(suffix=None):
        return request(
            "POST",
            f"{quote}/evaluate",
            owner,
            json={
                "request_id": str(suffix or uuid4()),
                "snapshot_id": snapshot.json()["snapshot_id"],
                "facts": {"monthly_contribution": "1000.00", "term_years": 5},
            },
        )

    failed = evaluate()
    assert failed.status_code == 503
    failure_path = f"{cases}/{failed.headers['x-correlation-id']}"
    info = request("GET", failure_path, owner)
    assert info.json()["safe_code"] == "ENDOWMENT_TEMPORARY_OUTAGE"
    assert "1000.00" not in info.text
    assert request("GET", cases, key(sessions, "foreign")).status_code == 404
    assert request("GET", cases, owner).json()["exceptions"][0]["state"] == "OPEN"

    fault = None
    with ThreadPoolExecutor(max_workers=2) as workers:
        posts = list(
            workers.map(
                lambda _: request("POST", f"{failure_path}/retry", owner), range(2)
            )
        )
    assert [response.status_code for response in posts] == [200, 200]
    assert len(calls) == 2
    done = request("GET", failure_path, owner).json()
    assert done["state"] == "RESOLVED" and done["attempts"] == 1
    revision = done["events"][-1]["result_revision_id"]
    history = request("GET", f"{quote}/revisions", owner).json()["revisions"]
    assert history[0]["id"] == revision
    assert history[0]["outcome"]["quote"]["illustration"] == "60000.00"
    assert len(history) == 1

    fault = "ENDOWMENT_INVALID_RESPONSE"
    invalid = evaluate()
    invalid_path = f"{cases}/{invalid.headers['x-correlation-id']}"
    assert request("POST", f"{invalid_path}/retry", owner).status_code == 409
    manual = request("POST", f"{invalid_path}/resolve", owner).json()
    assert manual["state"] == "RESOLVED"
    assert [event["action"] for event in manual["events"]] == ["MANUALLY_RESOLVED"]

    fault = "ENDOWMENT_TIMEOUT"
    stale = evaluate()
    stale_path = f"{cases}/{stale.headers['x-correlation-id']}"
    assert (
        request(
            "POST",
            f"{path}/fact-confirmations",
            owner,
            json=confirmation | {"version": 2, "age": 36},
        ).status_code
        == 201
    )
    assert request("POST", f"{stale_path}/retry", owner).status_code == 409
    assert len(calls) == 4
    assert request("GET", f"{quote}/revisions", owner).json()["revisions"] == history
    with psycopg.connect(database_url) as conn:
        assert conn.execute(
            "SELECT replay IS NULL FROM processing_exception WHERE correlation_id = %s",
            (done["correlation_id"],),
        ).fetchone() == (True,)

    monkeypatch.setenv("ADVISOR_EXPERIMENT_REVIEWERS", '["owner"]')
    events = request("GET", "/api/v1/experiment/audit", owner).json()["events"]
    assert {
        event["action"]
        for event in events
        if event["reference"] == done["correlation_id"]
    } == {"retry_claimed", "retry_succeeded"}
    measured = request("GET", "/api/v1/experiment/measures", owner).json()
    assert measured["outcomes"]["quoted"] == 1
    assert measured["evaluation_latency_ms"]["quoted"]["samples"] == 1
    assert measured["outcomes"]["technical_failure"] == 3


def test_experiment_evidence_is_scoped_safe_and_counts_distinct_outcomes(
    sessions, database_url, monkeypatch, caplog, release_directory
):
    from app import endowment_api
    from app.endowment_contract import Outcome
    from app.endowment_mock import FIXTURE_QUOTE

    root = "/api/v1/experiment"
    monkeypatch.setenv("ADVISOR_EXPERIMENT_REVIEWERS", '["owner", "foreign"]')
    path, owner = workspace(sessions)
    foreign = key(sessions, "foreign")
    foreign_path = request("POST", PATH, foreign).headers["location"]
    product = {"product_id": "SYN_ENDOWMENT"}

    async def lookup(self, reference, scope):
        return CustomerResult(
            CustomerStatus.FOUND,
            uuid4(),
            CustomerFacts(
                synthetic_only=True,
                age=35,
                source="mock",
                source_version="1",
                observed_at=datetime.now(UTC),
            ),
            "FRESH",
        )

    monkeypatch.setattr(
        CustomerAdapter, "from_environment", lambda: object.__new__(CustomerAdapter)
    )
    monkeypatch.setattr(CustomerAdapter, "lookup", lookup)
    raw_reference = str(uuid4())
    for workspace_path, cookie in ((path, owner), (foreign_path, foreign)):
        looked_up = request(
            "POST",
            f"{workspace_path}/customer-lookup",
            cookie,
            json={"reference": raw_reference},
        )
        assert looked_up.status_code == 200

    status = "QUOTED"

    async def evaluate(facts, correlation):
        if status == "QUOTED":
            return Outcome(status="QUOTED", quote=FIXTURE_QUOTE)
        return Outcome(status=status)

    monkeypatch.setattr(endowment_api, "evaluate", evaluate)

    def open_product(version, product_input=product):
        snapshot = request(
            "POST",
            f"{path}/fact-confirmations",
            owner,
            json={"mode": "prospect", "version": version, "age": 35},
        )
        assert snapshot.status_code == 201
        session = request(
            "POST", f"{path}/product-sessions", owner, json=product_input
        ).json()
        return session["id"], snapshot.json()["snapshot_id"]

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
    for version, status in enumerate(
        ("QUOTED", "REFERRAL_REQUIRED", "TECHNICAL_ERROR"), 1
    ):
        referral = status == "REFERRAL_REQUIRED"
        selected = {"product_id": "SYN_TERM_LIFE"} if referral else product
        session, snapshot = open_product(version, selected)
        body = {
            "snapshot_id": snapshot,
            "request_id": str(uuid4()),
            "facts": (fixture["defaults"] | {"occupation": "hazardous"})
            if referral
            else {
                "monthly_contribution": "1000.00",
                "term_years": 5,
            },
        }
        result = request(
            "POST", f"{path}/product-sessions/{session}/evaluate", owner, json=body
        )
        assert result.status_code == (503 if status == "TECHNICAL_ERROR" else 200)
        assert result.json()["status"] == status
        if status == "QUOTED":
            replay = request(
                "POST",
                f"{path}/product-sessions/{session}/evaluate",
                owner,
                json=body,
            )
            assert replay.json() == result.json()

    incomplete, _ = open_product(4)
    open_product(5)
    with psycopg.connect(database_url) as conn:
        conn.execute(
            "UPDATE quote_product_session SET last_activity_at = "
            "clock_timestamp() - INTERVAL '30 minutes' WHERE id = %s",
            (incomplete,),
        )

    with psycopg.connect(database_url) as conn:
        conn.execute(
            """INSERT INTO life_release_event
                   (release_id, manifest_sha256, operation, actor_id,
                    approval_ref, regression_ref)
               VALUES ('synthetic-test', %s, 'activate', 'owner', 'protected',
                       'protected'),
                      ('synthetic-test', %s, 'rollback', 'foreign', 'protected',
                       'protected')""",
            ("a" * 64, "a" * 64),
        )

    support = {"request_id": str(uuid4()), "elapsed_minutes": 12}
    assert request("POST", f"{root}/support", owner, json=support).status_code == 204
    assert request("POST", f"{root}/support", owner, json=support).status_code == 204
    invalid = request(
        "POST", f"{root}/support", owner, json=support | {"notes": raw_reference}
    )
    assert invalid.status_code == 422
    assert invalid.headers["cache-control"] == "no-store"
    assert raw_reference not in invalid.text
    assert (
        request(
            "POST", f"{root}/support", owner, json=support | {"elapsed_minutes": 13}
        ).status_code
        == 409
    )

    audit_response = request("GET", f"{root}/audit", owner)
    assert audit_response.status_code == 200
    events = audit_response.json()["events"]
    assert {event["action"] for event in events} == {
        "customer_lookup",
        "quote_revision",
        "pricing_activate",
    }
    assert len(events) == 4
    workspace_events = [
        event for event in events if event["action"] != "pricing_activate"
    ]
    assert all(
        event["actor"] == "owner"
        and event["scope"] == path.rsplit("/", 1)[-1]
        and event["occurred_at"]
        and event["reference"]
        for event in workspace_events
    )
    assert "protected" not in audit_response.text
    foreign_events = request("GET", f"{root}/audit", foreign).json()["events"]
    assert {event["action"] for event in foreign_events} == {
        "customer_lookup",
        "pricing_rollback",
    }
    assert all(event["actor"] == "foreign" for event in foreign_events)

    measured = request("GET", f"{root}/measures", owner)
    assert measured.status_code == 200
    assert measured.json()["outcomes"] == {
        "quoted": 1,
        "referred": 1,
        "technical_failure": 1,
        "abandoned": 1,
    }
    assert measured.json()["support"] == {"touches": 1, "elapsed_minutes": 12}
    assert measured.json()["evaluation_latency_ms"]["quoted"]["samples"] == 1
    foreign_measures = request("GET", f"{root}/measures", foreign).json()
    assert sum(foreign_measures["outcomes"].values()) == 0
    assert foreign_measures["support"] == {"touches": 0, "elapsed_minutes": 0}
    for output in (measured.text, audit_response.text, caplog.text):
        assert "1000.00" not in output and raw_reference not in output
