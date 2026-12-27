"""Exercise the application against a disposable synthetic Keycloak realm."""

import asyncio
import json
import os
from datetime import date
from html.parser import HTMLParser
from http import HTTPStatus
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import httpx
import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app import life_api
from app.adviser_access import SESSION_COOKIE, require_adviser
from app.main import app

ORIGIN = "https://advisorone.test"


class LoginForm(HTMLParser):
    action: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "form" and attributes.get("id") == "kc-form-login":
            self.action = attributes.get("action")


def request_with_session(cookie: str) -> Request:
    return Request(
        {"type": "http", "headers": [(b"cookie", cookie.encode())], "app": app}
    )


def test_adviser_sign_in_scope_and_logout(
    monkeypatch: pytest.MonkeyPatch, release_directory: Path
) -> None:
    issuer = os.environ.get("AE24_TEST_OIDC_ISSUER")
    if not issuer:
        pytest.skip("Disposable synthetic identity provider is not configured")
    secret = os.environ["AE24_TEST_OIDC_CLIENT_SECRET"]
    password = os.environ["AE24_TEST_OIDC_PASSWORD"]
    advisers = {
        "00000000-0000-4000-8000-000000000001": {"adviser_id": "first", "active": True},
        "00000000-0000-4000-8000-000000000002": {
            "adviser_id": "second",
            "active": True,
        },
    }
    monkeypatch.setenv("ADVISOR_OIDC_ISSUER", issuer)
    monkeypatch.setenv("ADVISOR_PUBLIC_ORIGIN", ORIGIN)
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_ID", "advisorone")
    monkeypatch.setenv("ADVISOR_OIDC_CLIENT_SECRET", secret)
    monkeypatch.setenv("ADVISOR_OIDC_ADVISERS", json.dumps(advisers))
    fixtures = json.loads(
        (
            Path(__file__).resolve().parents[1] / "fixtures/synthetic_life_pricing.json"
        ).read_text()
    )
    monkeypatch.setenv("ADVISOR_LIFE_RELEASE_DIR", str(release_directory))
    monkeypatch.setenv(
        "ADVISOR_LIFE_RELEASE_MANIFEST_SHA256", fixtures["manifest_sha256"]
    )
    monkeypatch.setenv("ADVISOR_LIFE_ENGINE_BUILD", "a" * 40)
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: date(2026, 12, 24))
    path = "/api/v1/life-quotes/evaluate"
    quote_request = {
        "schema_version": "1.0",
        "product_id": "SYN_TERM_LIFE",
        "facts": fixtures["defaults"],
    }

    async def sign_in(client: httpx.AsyncClient, username: str) -> str:
        redirect = await client.get("/api/v1/auth/login")
        assert redirect.status_code == HTTPStatus.FOUND
        flow_cookie = redirect.headers["set-cookie"]
        for attribute in ("Secure", "HttpOnly", "SameSite=lax"):
            assert attribute in flow_cookie
        async with httpx.AsyncClient(trust_env=False) as browser:
            login = await browser.get(redirect.headers["location"])
            assert login.status_code == HTTPStatus.OK
            form = LoginForm()
            form.feed(login.text)
            assert form.action is not None
            destination = urljoin(str(login.url), form.action)
            assert urlsplit(destination).netloc == urlsplit(issuer).netloc
            # Browsers allow Secure cookies on the loopback provider. HTTPX's
            # cookie jar does not apply that exception when simulating a browser.
            headers = {}
            if urlsplit(destination).hostname == "127.0.0.1":
                headers["cookie"] = "; ".join(
                    f"{cookie.name}={cookie.value}" for cookie in browser.cookies.jar
                )
            authorised = await browser.post(
                destination,
                data={"username": username, "password": password},
                headers=headers,
            )
        assert authorised.status_code == HTTPStatus.FOUND
        callback_url = authorised.headers["location"]
        assert callback_url.startswith(f"{ORIGIN}/api/v1/auth/callback?")
        result = await client.get(callback_url)
        assert result.status_code == HTTPStatus.SEE_OTHER, result.text
        assert result.headers["location"] == ORIGIN + "/"
        session_cookie = next(
            value
            for value in result.headers.get_list("set-cookie")
            if value.startswith(SESSION_COOKIE)
        )
        for attribute in ("Secure", "HttpOnly", "SameSite=lax"):
            assert attribute in session_cookie
        assert (await client.get(callback_url)).status_code == HTTPStatus.UNAUTHORIZED
        return session_cookie.split(";", 1)[0]

    async def exercise() -> None:
        transport = httpx.ASGITransport(app=app)
        async with (
            httpx.AsyncClient(transport=transport, base_url=ORIGIN) as first,
            httpx.AsyncClient(transport=transport, base_url=ORIGIN) as second,
        ):
            first_cookie = await sign_in(first, "adviser-first")
            second_cookie = await sign_in(second, "adviser-second")
            assert (await first.get("/api/v1/auth/session")).json() == {
                "adviser_id": "first"
            }
            assert (await second.get("/api/v1/auth/session")).json() == {
                "adviser_id": "second"
            }
            require_adviser(request_with_session(first_cookie)).require_owner("first")
            with pytest.raises(HTTPException) as denied:
                require_adviser(request_with_session(second_cookie)).require_owner(
                    "first"
                )
            assert denied.value.status_code == HTTPStatus.NOT_FOUND

            quote = await first.post(
                path, headers={"origin": ORIGIN}, json=quote_request
            )
            assert quote.status_code == HTTPStatus.OK
            assert quote.json()["quote"]["monthly_premium"] == "390.29"

            blocked = await first.post(
                "/api/v1/auth/logout", headers={"origin": "https://other.test"}
            )
            assert blocked.status_code == HTTPStatus.FORBIDDEN
            assert (
                await first.get("/api/v1/auth/session")
            ).status_code == HTTPStatus.OK
            logout = await first.post("/api/v1/auth/logout", headers={"origin": ORIGIN})
            assert logout.status_code == HTTPStatus.NO_CONTENT
            replay = await first.get(
                "/api/v1/auth/session", headers={"cookie": first_cookie}
            )
            assert replay.status_code == HTTPStatus.UNAUTHORIZED
            expired_quote = await first.post(
                path,
                headers={"origin": ORIGIN, "cookie": first_cookie},
                json=quote_request,
            )
            assert expired_quote.status_code == HTTPStatus.UNAUTHORIZED

            advisers["00000000-0000-4000-8000-000000000002"]["active"] = False
            monkeypatch.setenv("ADVISOR_OIDC_ADVISERS", json.dumps(advisers))
            assert (
                await second.get("/api/v1/auth/session")
            ).status_code == HTTPStatus.UNAUTHORIZED

    asyncio.run(exercise())
