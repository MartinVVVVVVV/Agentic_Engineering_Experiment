import asyncio
import json
import logging
from http import HTTPStatus
from time import time
from urllib.parse import urlencode

import httpx
import pytest
from fastapi import Request
from fastapi.responses import RedirectResponse
from starlette.datastructures import State

from app import adviser_access as access
from app.main import app

ORIGIN = "https://advisorone.test"
ISSUER = "https://identity.advisorone.test"


@pytest.fixture
def configured_access(monkeypatch: pytest.MonkeyPatch) -> None:
    state = State({"adviser_sessions": access.AdviserSessions()})
    monkeypatch.setattr(app, "state", state)
    monkeypatch.setenv("ADVISOR_PUBLIC_ORIGIN", ORIGIN)
    monkeypatch.setenv("ADVISOR_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_ID", "advisorone")
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_SECRET", "synthetic-unit-fixture")
    monkeypatch.setenv(
        "ADVISOR_OIDC_ADVISERS",
        json.dumps({"subject-1": {"adviser_id": "first", "active": True}}),
    )


class StubOidcProvider:
    def __init__(self, claims: dict[str, object]) -> None:
        self.claims = claims

    async def authorize_redirect(
        self, request: Request, callback: str, state: str
    ) -> RedirectResponse:
        assert callback == ORIGIN + access.CALLBACK_PATH
        request.session["provider-state"] = state
        return RedirectResponse(f"{ISSUER}/authorize?{urlencode({'state': state})}")

    async def authorize_access_token(self, request: Request, **kwargs: object) -> dict:
        assert request.session["provider-state"] == request.query_params["state"]
        return {"userinfo": self.claims}


@pytest.mark.parametrize(
    ("overrides", "status"),
    [
        ({}, HTTPStatus.SEE_OTHER),
        ({"aud": ["advisorone"]}, HTTPStatus.SEE_OTHER),
        ({"aud": ["another", "advisorone"], "azp": "advisorone"}, HTTPStatus.SEE_OTHER),
        ({"aud": ["another", "advisorone"]}, HTTPStatus.UNAUTHORIZED),
        ({"aud": "another"}, HTTPStatus.UNAUTHORIZED),
        ({"iss": "https://wrong-issuer.test"}, HTTPStatus.UNAUTHORIZED),
        ({"sub": "unmapped"}, HTTPStatus.UNAUTHORIZED),
        ({"sub": None}, HTTPStatus.UNAUTHORIZED),
        ({"exp": 0}, HTTPStatus.UNAUTHORIZED),
    ],
)
def test_session_requires_trusted_adviser_claims(
    configured_access: None,
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, object],
    status: HTTPStatus,
) -> None:
    claims = {
        "aud": "advisorone",
        "iss": ISSUER,
        "sub": "subject-1",
        "exp": int(time()) + 180,
    }
    stub = StubOidcProvider(claims | overrides)
    monkeypatch.setattr(access, "oauth_client", lambda settings: stub)

    async def exercise() -> None:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=ORIGIN
        ) as client:
            assert (await client.get("/api/v1/auth/session")).status_code == 401
            sign_in = await client.get("/api/v1/auth/login")
            assert sign_in.headers["cache-control"] == "no-store"
            state = httpx.URL(sign_in.headers["location"]).params["state"]
            params = {"code": "synthetic-code", "state": state}
            callback = await client.get(access.CALLBACK_PATH, params=params)
            assert callback.status_code == status
            assert (
                await client.get(access.CALLBACK_PATH, params=params)
            ).status_code == 401
            if status == HTTPStatus.SEE_OTHER:
                cookie = client.cookies[access.SESSION_COOKIE]
                assert (await client.get("/api/v1/auth/session")).json() == {
                    "adviser_id": "first"
                }
                assert (await client.post("/api/v1/auth/logout")).status_code == 403
                assert (
                    await client.post("/api/v1/auth/logout", headers={"origin": ORIGIN})
                ).status_code == 204
                assert (
                    await client.get(
                        "/api/v1/auth/session",
                        headers={"cookie": f"{access.SESSION_COOKIE}={cookie}"},
                    )
                ).status_code == 401

    asyncio.run(exercise())


def test_only_the_owner_can_use_a_scoped_object() -> None:
    adviser = access.Adviser("adviser-1")
    adviser.require_owner("adviser-1")
    with pytest.raises(access.HTTPException) as denied:
        adviser.require_owner("adviser-2")
    assert denied.value.status_code == HTTPStatus.NOT_FOUND


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("ADVISOR_PUBLIC_ORIGIN", "http://advisorone.test"),
        ("ADVISOR_PUBLIC_ORIGIN", "https://advisorone.test:bad"),
        ("ADVISOR_OIDC_ISSUER", "http://identity.advisorone.test"),
        ("ADVISOR_OIDC_ISSUER", "https://id.advisorone.test?unexpected=query"),
        ("ADVISOR_OIDC_CLIENT_ID", ""),
        ("ADVISOR_OIDC_ADVISERS", "{invalid"),
        ("ADVISOR_OIDC_ADVISERS", '{"subject-1":{"adviser_id":"","active":true}}'),
    ],
)
def test_invalid_identity_configuration_fails_closed(
    configured_access: None, monkeypatch: pytest.MonkeyPatch, setting: str, value: str
) -> None:
    monkeypatch.setenv(setting, value)
    with pytest.raises(access.HTTPException) as denied:
        access.load_settings()
    assert denied.value.status_code == HTTPStatus.SERVICE_UNAVAILABLE


def test_inactive_adviser_and_expired_sessions_are_denied(
    configured_access: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = time()
    monkeypatch.setattr(access, "time", lambda: now)
    settings = access.load_settings()
    settings.advisers["subject-1"] = access.AdviserRegistration(
        adviser_id="first", active=False
    )
    with pytest.raises(access.HTTPException) as denied:
        access.resolve_adviser(settings, "subject-1")
    assert denied.value.status_code == HTTPStatus.UNAUTHORIZED

    store = access.ExpiringStore[str]()
    key = store.add("session", now + 10)
    monkeypatch.setattr(access, "time", lambda: now + 10)
    assert store.get(key) is None
    with pytest.raises(access.HTTPException) as expired:
        store.add("session", now + 10)
    assert expired.value.status_code == HTTPStatus.SERVICE_UNAVAILABLE


@pytest.mark.parametrize(
    "path",
    [
        access.CALLBACK_PATH,
        "/api/v1/life-quotes/evaluate",
        "/api/v1/workspaces/synthetic/customer-lookup",
        "/api/v1/experiment/audit",
    ],
)
def test_sensitive_query_is_absent_from_access_log(path: str) -> None:
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("client", "GET", path + "?code=synthetic-code", "1.1", 303),
        None,
    )
    assert access.HideSensitiveQuery().filter(record)
    assert "?" not in record.getMessage()
