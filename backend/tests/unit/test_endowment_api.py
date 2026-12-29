import asyncio
import json

import httpx
import pytest

from app import endowment_api
from app.endowment_mock import FIXTURE_QUOTE

HTTP_CLIENT = httpx.AsyncClient
TOKEN = "synthetic-endowment-fixture-only"
QUOTE = {
    "status": "QUOTED",
    "schema_version": "1.0",
    "synthetic_only": True,
    "quote": FIXTURE_QUOTE.model_dump(mode="json"),
}


@pytest.fixture(autouse=True)
def configured_mock(monkeypatch):
    monkeypatch.setenv("ADVISOR_ENDOWMENT_API_ORIGIN", "http://127.0.0.1:8011")
    monkeypatch.setenv("ADVISOR_ENDOWMENT_SERVICE_TOKEN", TOKEN)


def use_response(
    monkeypatch, status, body, *, media="application/json", encoding="identity"
):
    def respond(request):
        assert request.method == "POST"
        assert request.url.path == "/v1/endowment/evaluate"
        assert request.headers["authorization"] == f"Bearer {TOKEN}"
        assert request.headers["x-correlation-id"] == "correlation-fixture"
        assert "cookie" not in request.headers
        assert json.loads(request.content)["facts"] == {"confirmed_age": 35}
        return httpx.Response(
            status,
            headers={"content-type": media, "content-encoding": encoding},
            stream=httpx.ByteStream(body),
        )

    def client(**options):
        assert options["follow_redirects"] is False and options["trust_env"] is False
        return HTTP_CLIENT(**options, transport=httpx.MockTransport(respond))

    monkeypatch.setattr(httpx, "AsyncClient", client)


def evaluate():
    return asyncio.run(
        endowment_api.evaluate({"confirmed_age": 35}, "correlation-fixture")
    )


def test_maps_approved_response_exactly(monkeypatch):
    use_response(monkeypatch, 200, json.dumps(QUOTE).encode())
    assert evaluate().model_dump(mode="json", exclude_none=True) == QUOTE
    invalid = {**QUOTE, "status": "INVALID_REQUEST"}
    invalid.pop("quote")
    use_response(monkeypatch, 422, json.dumps(invalid).encode())
    assert evaluate().status == "INVALID_REQUEST"


@pytest.mark.parametrize(
    "status,body,media,encoding,reason",
    [
        (200, b"{}", "application/json", "identity", "ENDOWMENT_INVALID_RESPONSE"),
        (200, b"null", "application/json", "identity", "ENDOWMENT_INVALID_RESPONSE"),
        (
            200,
            json.dumps({**QUOTE, "quote": None}).encode(),
            "application/json",
            "identity",
            "ENDOWMENT_INVALID_RESPONSE",
        ),
        (
            200,
            b"q" * 4097,
            "application/json",
            "identity",
            "ENDOWMENT_INVALID_RESPONSE",
        ),
        (200, b"{}", "text/plain", "identity", "ENDOWMENT_INVALID_RESPONSE"),
        (200, b"{}", "application/json", "gzip", "ENDOWMENT_INVALID_RESPONSE"),
        (403, b"{}", "application/json", "identity", "ENDOWMENT_CONFIGURATION"),
        (503, b"{}", "application/json", "identity", "ENDOWMENT_TEMPORARY_OUTAGE"),
    ],
)
def test_rejects_invalid_or_untrusted_response(
    monkeypatch, caplog, status, body, media, encoding, reason
):
    use_response(monkeypatch, status, body, media=media, encoding=encoding)
    result = evaluate()
    assert result.status == "TECHNICAL_ERROR" and result.quote is None
    assert reason in caplog.text and "correlation-fixture" in caplog.text
    assert TOKEN not in caplog.text


@pytest.mark.parametrize(
    "origin", ["https://example.test", "http://127.0.0.1:8011/path"]
)
def test_origin_must_be_isolated(monkeypatch, caplog, origin):
    monkeypatch.setenv("ADVISOR_ENDOWMENT_API_ORIGIN", origin)
    assert evaluate().status == "TECHNICAL_ERROR"
    assert "ENDOWMENT_CONFIGURATION" in caplog.text
