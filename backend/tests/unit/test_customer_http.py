import asyncio
import logging
import socket
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from threading import Thread
from time import monotonic, sleep

import httpx
import pytest
import uvicorn
from pytest_bdd import scenarios, then, when

from app.customer_api import CustomerAdapter, CustomerResult, CustomerStatus
from app.customer_mock import create_mock

scenarios("../features/customer_http.feature")

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
TOKEN = "synthetic-customer-fixture-only"


def reference(index: int) -> str:
    return f"f37f0350-f2a5-4a25-8bf4-{index:012d}"


@pytest.fixture(scope="module")
def mock_origin() -> Iterator[str]:
    observed = {
        "age": 36,
        "source": "mock-customer",
        "source_version": "1",
        "observed_at": NOW.isoformat(),
    }
    fixtures = {
        reference(1): observed,
        reference(2): observed | {"age": None},
        reference(3): observed
        | {"observed_at": (NOW - timedelta(days=30)).isoformat()},
        reference(4): observed
        | {"observed_at": (NOW - timedelta(days=30, seconds=1)).isoformat()},
        reference(5): {"fault": "delay"},
        reference(6): {"fault": "malformed"},
        reference(7): {"fault": "unavailable"},
        reference(8): observed,
    }
    app = create_mock(
        TOKEN,
        {"adviser-alpha": [reference(i) for i in range(1, 8)] + [reference(9)]},
        fixtures,
    )
    config = uvicorn.Config(
        app, log_config=None, access_log=True, timeout_graceful_shutdown=2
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
            assert server.started, "The disposable Customer service failed to start"
            yield f"http://127.0.0.1:{listener.getsockname()[1]}"
        finally:
            server.should_exit = True
            thread.join(timeout=5)


@pytest.fixture
def adapter(mock_origin: str) -> CustomerAdapter:
    return CustomerAdapter(mock_origin, TOKEN, clock=lambda: NOW)


def lookup(adapter: CustomerAdapter, value: str) -> CustomerResult:
    return asyncio.run(adapter.lookup(value, "adviser-alpha"))


@when(
    "the adapter looks up an authorised synthetic reference over HTTP",
    target_fixture="found",
)
def lookup_found(adapter: CustomerAdapter) -> CustomerResult:
    return lookup(adapter, reference(1))


@then("it returns only the allowed observed age and source provenance")
def check_found(found: CustomerResult) -> None:
    assert found.status == CustomerStatus.FOUND
    assert found.facts.model_dump() == {
        "age": 36,
        "source": "mock-customer",
        "source_version": "1",
        "observed_at": NOW,
        "synthetic_only": True,
    }


@when(
    "the adapter looks up a missing, denied or invalid reference",
    target_fixture="other",
)
def lookup_rest(adapter: CustomerAdapter) -> list[CustomerResult]:
    return [
        lookup(adapter, value) for value in (reference(9), reference(8), "malformed")
    ]


@then("each outcome is distinct and contains no customer facts")
def check_rest(other: list[CustomerResult]) -> None:
    assert [value.status for value in other] == [
        CustomerStatus.NOT_FOUND,
        CustomerStatus.DENIED,
        CustomerStatus.INVALID_REFERENCE,
    ]
    assert all(value.facts is None for value in other)


@when(
    "the adapter looks up absent, exactly thirty-day-old and older observations",
    target_fixture="observations",
)
def lookup_times(adapter: CustomerAdapter) -> list[CustomerResult]:
    return [lookup(adapter, reference(i)) for i in (2, 3, 4)]


@then("the observation states are missing, fresh and stale in that order")
def check_observations(observations: list[CustomerResult]) -> None:
    assert [outcome.freshness for outcome in observations] == [
        "MISSING",
        "FRESH",
        "STALE",
    ]


@when(
    "the Customer mock delays, returns malformed data or fails", target_fixture="faults"
)
def lookup_faults(adapter, caplog):
    caplog.set_level(logging.INFO)
    started = monotonic()
    timed_out = lookup(adapter, reference(5))
    duration = monotonic() - started
    return [
        timed_out,
        lookup(adapter, reference(6)),
        lookup(adapter, reference(7)),
    ], duration


@then("the adapter returns a safe correlated dependency failure without facts")
def check_faults(faults, caplog) -> None:
    results, duration = faults
    assert 0.85 <= duration < 1.35
    assert all(
        outcome.status == CustomerStatus.TECHNICAL_FAILURE and outcome.facts is None
        for outcome in results
    )
    assert all(str(outcome.correlation_id) in caplog.text for outcome in results)
    assert all(reference(i) not in caplog.text for i in (5, 6, 7))
    assert TOKEN not in caplog.text


def test_workload_credentials_and_grants_are_checked_before_existence(
    mock_origin,
) -> None:
    headers = {"X-Adviser-Scope": "adviser-alpha"}
    with httpx.Client(timeout=2, trust_env=False) as client:
        for i in (1, 10):
            assert (
                client.get(
                    f"{mock_origin}/v1/customers/{reference(i)}", headers=headers
                ).status_code
                == 403
            )
        headers["Authorization"] = f"Bearer {TOKEN}"
        for i in (8, 10):
            denied = client.get(
                f"{mock_origin}/v1/customers/{reference(i)}", headers=headers
            )
            assert denied.status_code == 403
            assert denied.json() == {"detail": "Customer lookup denied"}
        assert (
            client.get(
                f"{mock_origin}/v1/customers/not-a-uuid", headers=headers
            ).status_code
            == 400
        )


@pytest.mark.parametrize(
    "origin", ["http://other.test", "http://user@127.0.0.1", "http://127.0.0.1/other"]
)
def test_reject_unsafe_or_unexpected_mock_origins(origin: str) -> None:
    with pytest.raises(ValueError):
        CustomerAdapter(origin, TOKEN, clock=lambda: NOW)
