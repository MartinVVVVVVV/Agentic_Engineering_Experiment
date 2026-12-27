import asyncio
import json
from collections.abc import Iterator
from pathlib import Path
from time import time

import httpx
import psycopg
import pytest
from pytest_bdd import given, scenarios, then, when
from starlette.datastructures import State
from test_foundation import POSTGRES_IMAGE, pin_cleanup_image  # noqa: F401
from testcontainers.community.postgres import PostgresContainer

from app.adviser_access import SESSION_COOKIE, AdviserSessions, Session
from app.main import app

scenarios("../features/workspace.feature")

ORIGIN = "https://advisorone.test"
ISSUER = "https://identity.advisorone.test"
PATH = "/api/v1/workspaces"


@pytest.fixture
def database_url() -> Iterator[str]:
    migration = (
        Path(__file__).resolve().parents[2]
        / "migrations/001_create_quote_workspace.sql"
    )
    with PostgresContainer(POSTGRES_IMAGE, driver=None) as postgres:
        url = postgres.get_connection_url()
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(migration.read_text())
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
