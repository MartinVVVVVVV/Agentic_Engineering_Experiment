import asyncio
from collections.abc import Iterator

import httpx
import psycopg
import pytest
from pytest_bdd import given, scenarios, then, when
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core import testcontainers_config

from app.main import app

scenarios("../features/foundation.feature")

POSTGRES_IMAGE = (
    "postgres:17.12-bookworm@"
    "sha256:b05ed042e6779f57c6a9b67eb475035c254a7ac8b6dfb1280491aa5bd83da3b8"
)


@pytest.fixture(autouse=True)
def pin_cleanup_image(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        testcontainers_config,
        "ryuk_image",
        "testcontainers/ryuk:0.14.0@"
        "sha256:7c1a8a9a47c780ed0f983770a662f80deb115d95cce3e2daa3d12115b8cd28f0",
    )


def api_get(path: str) -> httpx.Response:
    async def request() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get(path)

    return asyncio.run(request())


@given(
    "a clean supported checkout with documented local prerequisites",
    target_fixture="postgres_url",
)
def postgres_url() -> Iterator[str]:
    with PostgresContainer(POSTGRES_IMAGE, driver=None) as postgres:
        yield postgres.get_connection_url()


@when("the applications and integration harness start")
def configured_database(postgres_url: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", postgres_url)


@then("the frontend and backend respond")
def applications_respond() -> None:
    result = httpx.get("http://127.0.0.1:3100/", timeout=5)
    assert result.status_code == 200
    assert "<h1>AdvisorOne</h1>" in result.text
    assert api_get("/health/live").json() == {"status": "ok"}


@then("the database integration check runs against disposable PostgreSQL")
def integration_check() -> None:
    readiness = api_get("/health/ready")
    assert readiness.status_code == 200
    assert readiness.json() == {"status": "ok"}


@given(
    "a required database setting is missing or the database is unavailable",
    target_fixture="invalid_database",
)
def invalid_database(monkeypatch: pytest.MonkeyPatch) -> str:
    secret = "synthetic-test-only-password"
    monkeypatch.setenv("DATABASE_URL", f"invalid_fixture={secret}")
    return secret


@when("the database-dependent check runs", target_fixture="failed_readiness")
def failed_check() -> httpx.Response:
    return api_get("/health/ready")


@then("it reports failure without exposing connection secrets")
def safe_failure(
    failed_readiness: httpx.Response,
    invalid_database: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    assert failed_readiness.status_code == 503
    assert failed_readiness.json() == {"status": "unavailable"}
    assert invalid_database not in failed_readiness.text
    assert invalid_database not in caplog.text


@given(
    "two independent runs from clean test databases", target_fixture="postgres_image"
)
def disposable_image() -> str:
    return POSTGRES_IMAGE


@when("the same setup is exercised", target_fixture="independent_results")
def repeat_setup(postgres_image: str, monkeypatch: pytest.MonkeyPatch) -> list[int]:
    results = []
    for _ in range(2):
        with PostgresContainer(postgres_image, driver=None) as postgres:
            url = postgres.get_connection_url()
            monkeypatch.setenv("DATABASE_URL", url)
            results.append(api_get("/health/ready").status_code)
            with psycopg.connect(url) as connection:
                connection.execute("CREATE TABLE ae6_run_marker (id integer)")
    return results


@then("both runs succeed without depending on data from the other run")
def isolated_runs(independent_results: list[int]) -> None:
    assert independent_results == [200, 200]
