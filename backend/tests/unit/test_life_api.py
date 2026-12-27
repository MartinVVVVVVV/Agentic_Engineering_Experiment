import asyncio
import json
from datetime import date
from http import HTTPStatus
from pathlib import Path
from time import time

import httpx
import pytest
from pytest_bdd import scenario, then, when
from starlette.datastructures import State

from app import life_api
from app.adviser_access import SESSION_COOKIE, AdviserSessions, Session
from app.main import app

URL = "/api/v1/life-quotes/evaluate"
ORIGIN = "https://advisorone.test"
ISSUER = "https://identity.advisorone.test"
AS_OF = date(2026, 12, 24)
FIXTURE = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures/synthetic_life_pricing.json"
    ).read_text()
)
BODY = {
    "schema_version": "1.0",
    "product_id": "SYN_TERM_LIFE",
    "facts": FIXTURE["defaults"],
}


@pytest.fixture
def api_sessions(
    monkeypatch: pytest.MonkeyPatch, release_directory: Path
) -> dict[str, str]:
    settings = {
        "ADVISOR_PUBLIC_ORIGIN": ORIGIN,
        "ADVISOR_OIDC_ISSUER": ISSUER,
        "ADVISOR_OIDC_CLIENT_ID": "advisorone",
        "ADVISOR_OIDC_CLIENT_SECRET": "synthetic-test-only",
        "ADVISOR_OIDC_ADVISERS": json.dumps(
            {
                "active": {"adviser_id": "first", "active": True},
                "inactive": {"adviser_id": "second", "active": False},
            }
        ),
        "ADVISOR_LIFE_RELEASE_DIR": str(release_directory),
        "ADVISOR_LIFE_RELEASE_MANIFEST_SHA256": FIXTURE["manifest_sha256"],
        "ADVISOR_LIFE_ENGINE_BUILD": "a" * 40,
    }
    for name, value in settings.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: AS_OF)
    stores = AdviserSessions()
    monkeypatch.setattr(app, "state", State({"adviser_sessions": stores}))
    return {
        subject: stores.sessions.add(
            Session(ISSUER, "advisorone", subject), time() + 60
        )
        for subject in ("active", "inactive", "unmapped")
    }


def post(
    session: str | None, *, origin: str = ORIGIN, path: str = URL, **kwargs
) -> httpx.Response:
    async def exchange() -> httpx.Response:
        headers = {"origin": origin, "content-type": "application/json"}
        if session:
            headers["cookie"] = f"{SESSION_COOKIE}={session}"
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=ORIGIN
        ) as client:
            return await client.post(path, headers=headers, **kwargs)

    return asyncio.run(exchange())


@scenario(
    "../features/life_api.feature",
    "Enforce the life evaluation access boundary",
)
def test_life_evaluation_access_boundary() -> None:
    pass


@when(
    "unauthenticated, inactive and unmapped advisers request life evaluation",
    target_fixture="denied_requests",
)
def denied_requests(api_sessions: dict[str, str]) -> tuple[httpx.Response, ...]:
    return tuple(
        post(key, json=BODY)
        for key in (None, api_sessions["inactive"], api_sessions["unmapped"])
    )


@then("the life API denies all three requests without disclosing any evaluation data")
def check_denials(denied_requests: tuple[httpx.Response, ...]) -> None:
    assert len(denied_requests) == 3
    for response in denied_requests:
        assert response.status_code == HTTPStatus.UNAUTHORIZED
        assert response.json() == {"detail": "Authentication required"}


def test_quote_exposes_only_the_allowed_values(api_sessions: dict[str, str]) -> None:
    response = post(api_sessions["active"], json=BODY)
    assert response.status_code == HTTPStatus.OK
    payload = response.json()
    assert payload["status"] == "QUOTED" and payload["synthetic_only"] is True
    assert payload["quote"] == {
        "product_id": "SYN_TERM_LIFE",
        "currency": "ZAR",
        "cover_amount": "1000000.00",
        "term_years": 20,
        "premium_frequency": "MONTHLY",
        "premium_pattern": "LEVEL",
        "monthly_premium": "390.29",
        "valid_until_exclusive": "2027-01-23",
        "conditions": [
            "SYNTHETIC_DEMONSTRATION_ONLY",
            "INDICATIVE_NON_BINDING",
            "SUBJECT_TO_FULL_UNDERWRITING_AND_PRODUCT_TERMS",
            "FIXED_DEATH_BENEFIT_NO_INDEXATION_OR_RIDERS",
        ],
    }
    assert (
        payload["provenance"]["release_manifest_sha256"] == FIXTURE["manifest_sha256"]
    )
    assert payload["provenance"]["engine_build"] == "a" * 40
    assert "inputs" not in payload["provenance"]
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    ("facts", "status", "reason"),
    [
        ({}, "INFORMATION_REQUIRED", "PRODUCT_FACTS_REQUIRED"),
        (
            FIXTURE["defaults"] | {"tobacco": "not_sure"},
            "REFERRAL_REQUIRED",
            "TOBACCO_UNCERTAIN",
        ),
        ({"term_years": 7}, "UNAVAILABLE", "TERM_NOT_SUPPORTED"),
    ],
)
def test_business_outcomes_are_distinct_and_unpriced(
    api_sessions, facts, status, reason
) -> None:
    response = post(api_sessions["active"], json=BODY | {"facts": facts})
    assert response.status_code == HTTPStatus.OK
    payload = response.json()
    assert payload["status"] == status
    assert payload["reason_codes"] == [reason]
    assert "quote" not in payload
    if status == "INFORMATION_REQUIRED":
        assert [question["id"] for question in payload["questions"]] == [
            "age",
            "cover_amount",
            "term_years",
        ]
        assert payload["questions"][1]["validation"]["multipleOf"] == 50_000


@pytest.mark.parametrize(
    ("content", "status"),
    [
        (b'{"facts":', HTTPStatus.BAD_REQUEST),
        (b'{"facts":{},"facts":{}}', HTTPStatus.BAD_REQUEST),
        (b'{"facts":{"age":NaN}}', HTTPStatus.BAD_REQUEST),
        (
            json.dumps(BODY | {"facts": {"age": 35.0}}).encode(),
            HTTPStatus.UNPROCESSABLE_CONTENT,
        ),
        (
            json.dumps(BODY | {"workspace_id": "external"}).encode(),
            HTTPStatus.UNPROCESSABLE_CONTENT,
        ),
        (
            json.dumps(BODY | {"release": "override"}).encode(),
            HTTPStatus.UNPROCESSABLE_CONTENT,
        ),
        (b" " * 8193, HTTPStatus.REQUEST_ENTITY_TOO_LARGE),
    ],
)
def test_reject_unsafe_request_shapes(api_sessions, content, status) -> None:
    response = post(api_sessions["active"], content=content)
    assert response.status_code == status
    assert response.json()["status"] == "INVALID_REQUEST"
    assert "quote" not in response.json()


def test_reject_cross_origin_browser_write(api_sessions) -> None:
    response = post(api_sessions["active"], origin="https://other.test", json=BODY)
    assert response.status_code == HTTPStatus.FORBIDDEN


def test_unavailable_release_uses_only_safe_diagnostics(
    api_sessions, monkeypatch, caplog
) -> None:
    monkeypatch.setenv("ADVISOR_LIFE_RELEASE_MANIFEST_SHA256", "0" * 64)
    response = post(api_sessions["active"], json=BODY)
    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.json()["reason_codes"] == ["NO_EFFECTIVE_RELEASE"]
    reference = response.headers["x-correlation-id"]
    assert reference in caplog.text and "NO_EFFECTIVE_RELEASE" in caplog.text
    assert "health_disclosure" not in caplog.text
    assert "quote" not in response.json()


def test_unexpected_engine_error_is_redacted(api_sessions, monkeypatch, caplog) -> None:
    def failed_evaluation(*_args):
        raise RuntimeError("synthetic protected input sentinel")

    monkeypatch.setattr(life_api, "evaluate_life", failed_evaluation, raising=False)
    response = post(api_sessions["active"], json=BODY)
    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.json()["reason_codes"] == ["EVALUATION_FAILED"]
    assert "synthetic protected input sentinel" not in response.text + caplog.text


def test_only_a_registered_release_operator_can_activate(
    api_sessions, monkeypatch
) -> None:
    path = "/api/v1/life-quotes/releases/synthetic-2026-v1/activate"
    denied = post(api_sessions["active"], path=path)
    assert denied.status_code == HTTPStatus.FORBIDDEN
    monkeypatch.setenv("ADVISOR_LIFE_RELEASE_OPERATORS", '["first"]')
    unapproved = post(api_sessions["active"], path=path)
    assert unapproved.status_code == HTTPStatus.CONFLICT


def test_managed_release_does_not_fall_back_to_the_fixed_pin(
    api_sessions, monkeypatch
) -> None:
    monkeypatch.setenv("ADVISOR_APPROVED_LIFE_RELEASES", "{}")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    unavailable = post(api_sessions["active"], json=BODY)
    assert unavailable.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert unavailable.json()["reason_codes"] == ["NO_EFFECTIVE_RELEASE"]
