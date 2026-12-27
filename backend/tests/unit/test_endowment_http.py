import asyncio
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Thread
from time import monotonic, sleep

import httpx
import pytest
import uvicorn
from pytest_bdd import scenarios, then, when

from app.endowment_mock import create_mock

scenarios("../features/endowment_http.feature")

TOKEN = "synthetic-endowment-fixture-only"
PATH = "/v1/endowment/evaluate"
INPUT = {
    "schema_version": "1.0",
    "product_id": "SYN_ENDOWMENT",
    "facts": {"confirmed_age": 35, "monthly_contribution": "1000.00", "term_years": 5},
}


@contextmanager
def run_mock(mode: str = "normal") -> Iterator[str]:
    config = uvicorn.Config(
        create_mock(TOKEN, mode),
        log_config=None,
        access_log=False,
        timeout_graceful_shutdown=2,
    )
    server = uvicorn.Server(config)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            start = monotonic()
            while not server.started and thread.is_alive() and monotonic() - start < 5:
                sleep(0.01)
            assert server.started
            yield f"http://127.0.0.1:{listener.getsockname()[1]}{PATH}"
        finally:
            server.should_exit = True
            thread.join(timeout=5)


@pytest.fixture(scope="module")
def mock_url() -> Iterator[str]:
    with run_mock() as url:
        yield url


def post(url: str, payload: dict, *, authenticated: bool = True) -> httpx.Response:
    async def call() -> httpx.Response:
        headers = {"Authorization": f"Bearer {TOKEN}"} if authenticated else {}
        async with (
            asyncio.timeout(1),
            httpx.AsyncClient(
                timeout=1, follow_redirects=False, trust_env=False
            ) as client,
        ):
            return await client.post(url, json=payload, headers=headers)

    return asyncio.run(call())


@when("the workload sends the approved complete fixture", target_fixture="quoted")
def quote(mock_url: str) -> httpx.Response:
    return post(mock_url, INPUT)


@then("the quote contains the approved source values and no invented fee")
def check_quote(quoted: httpx.Response) -> None:
    assert quoted.status_code == 200
    assert quoted.json() == {
        "schema_version": "1.0",
        "synthetic_only": True,
        "status": "QUOTED",
        "quote": {
            "source_quote_id": "SYN-ENDOWMENT-001",
            "currency": "ZAR",
            "monthly_contribution": "1000.00",
            "term_years": 5,
            "illustration": "60000.00",
            "valid_until_exclusive": "2028-01-01",
            "conditions": [
                "SYNTHETIC_DEMONSTRATION_ONLY",
                "ILLUSTRATION_NOT_GUARANTEED",
            ],
        },
    }


@when(
    "the workload sends missing, invalid and unsupported fixture inputs",
    target_fixture="outcomes",
)
def non_priced(mock_url: str) -> list[httpx.Response]:
    return [
        post(mock_url, INPUT | {"facts": facts})
        for facts in (
            {"confirmed_age": 35},
            {"confirmed_age": True},
            INPUT["facts"] | {"term_years": 10},
        )
    ]


@then("the results are distinct and contain no quote")
def check_non_priced(outcomes: list[httpx.Response]) -> None:
    assert [r.status_code for r in outcomes] == [200, 422, 200]
    results = [response.json() for response in outcomes]
    assert [r["status"] for r in results] == [
        "INFORMATION_REQUIRED",
        "INVALID_REQUEST",
        "UNAVAILABLE",
    ]
    assert [q["id"] for q in results[0]["questions"]] == [
        "monthly_contribution",
        "term_years",
    ]
    assert all("quote" not in r for r in results)


@when("the workload calls each configured fault service", target_fixture="faults")
def configured_faults() -> tuple[bool, httpx.Response, httpx.Response]:
    with run_mock("delay") as url:
        with pytest.raises((TimeoutError, httpx.TimeoutException)):
            post(url, INPUT)
    with run_mock("malformed") as url:
        malformed = post(url, INPUT)
    with run_mock("unavailable") as url:
        failed = post(url, INPUT)
    return True, malformed, failed


@then("timeout, malformed payload and service failure can be observed over HTTP")
def check_faults(faults) -> None:
    timed_out, malformed, failed = faults
    assert timed_out and malformed.status_code == 200
    with pytest.raises(ValueError):
        malformed.json()
    assert failed.status_code == 503


def test_reject_untrusted_workload_and_caller_fault_override(mock_url: str) -> None:
    assert post(mock_url, INPUT, authenticated=False).status_code == 403
    override = post(mock_url, INPUT | {"fault": "delay"})
    assert override.status_code == 422
    assert "quote" not in override.json()
