import asyncio
from http import HTTPStatus

import httpx
import pytest
from pytest_bdd import given, scenarios, then, when

from app.main import app

scenarios("../features/adviser_access.feature")


def api_get(path: str) -> httpx.Response:
    async def request() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://testserver"
        ) as client:
            return await client.get(path)

    return asyncio.run(request())


@given("the adviser identity provider is not configured")
def clear_identity_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ADVISOR_OIDC_ISSUER", raising=False)


@when(
    "an anonymous caller requests the current adviser session",
    target_fixture="adviser_session",
)
def request_session() -> httpx.Response:
    return api_get("/api/v1/auth/session")


@then("the API denies access without returning adviser data")
def deny_session(adviser_session: httpx.Response) -> None:
    assert adviser_session.status_code == HTTPStatus.UNAUTHORIZED
    assert adviser_session.json() == {"detail": "Authentication required"}


@when("a caller tries to start adviser sign-in", target_fixture="sign_in")
def start_sign_in() -> httpx.Response:
    return api_get("/api/v1/auth/login")


@then("adviser sign-in is unavailable and the API sends no redirect")
def deny_sign_in(sign_in: httpx.Response) -> None:
    assert sign_in.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert "location" not in sign_in.headers
