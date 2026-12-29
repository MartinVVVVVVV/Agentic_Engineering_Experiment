"""Versioned synthetic Customer HTTP adapter for the adviser application."""

import asyncio
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from logging import Filter, LogRecord, getLogger
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
from pydantic import AwareDatetime, BaseModel, Field, field_validator

from app.life_release import strict_json

PATH_PREFIX = "/v1/customers/"
MAX_RESULT_BYTES = 4096
ATTEMPT_SECONDS = 1.0
MAX_AGE_OF_FACT = timedelta(days=30)
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1", "customer-mock"}
logger = getLogger(__name__)


class RedactCustomerReference(Filter):
    """Remove the lookup path from HTTPX and Uvicorn request logging."""

    def filter(self, record: LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                f"{PATH_PREFIX}<redacted>"
                if isinstance(value, (str, httpx.URL)) and PATH_PREFIX in str(value)
                else value
                for value in record.args
            )
        return True


getLogger("httpx").addFilter(RedactCustomerReference())


def normalized_reference(value: str) -> str:
    if len(value) != 36:
        raise ValueError("Expected a synthetic UUIDv4")
    parsed = UUID(value)
    if parsed.version != 4 or str(parsed) != value.lower():
        raise ValueError("Expected a synthetic UUIDv4")
    return str(parsed)


def valid_service_token(token: str) -> bool:
    return re.fullmatch(r"[A-Za-z0-9_-]{24,160}", token) is not None


def isolated_mock_origin(value: str, allowed_hosts: set[str]) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.hostname not in allowed_hosts
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or parsed.port == 0
        or any(ord(character) < 33 for character in value)
    ):
        raise ValueError("Expected an isolated synthetic mock origin")
    return value.rstrip("/")


SourceCode = Annotated[
    str, Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
]


class CustomerFacts(BaseModel, strict=True, extra="forbid"):
    synthetic_only: Literal[True]
    age: Annotated[int, Field(ge=0, le=120)] | None = None
    source: SourceCode
    source_version: SourceCode
    observed_at: AwareDatetime

    @field_validator("observed_at")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        if value.utcoffset() != timedelta():
            raise ValueError("Expected a UTC observation timestamp")
        return value


class CustomerStatus(StrEnum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    DENIED = "DENIED"
    INVALID_REFERENCE = "INVALID_REFERENCE"
    TECHNICAL_FAILURE = "TECHNICAL_FAILURE"


@dataclass(frozen=True)
class CustomerResult:
    status: CustomerStatus
    correlation_id: UUID
    facts: CustomerFacts | None = None
    freshness: Literal["MISSING", "FRESH", "STALE"] | None = None
    failure_code: str | None = None


ERROR_STATUS = {
    400: CustomerStatus.INVALID_REFERENCE,
    403: CustomerStatus.DENIED,
    404: CustomerStatus.NOT_FOUND,
}


def utc_now() -> datetime:
    return datetime.now(UTC)


def _failure(correlation: UUID, reason: str) -> CustomerResult:
    logger.warning(
        "Customer lookup failed correlation=%s reason=%s", correlation, reason
    )
    return CustomerResult(
        CustomerStatus.TECHNICAL_FAILURE, correlation, failure_code=reason
    )


class CustomerAdapter:
    def __init__(
        self,
        origin: str,
        service_token: str,
        *,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.origin = isolated_mock_origin(origin, ALLOWED_HOSTS)
        if not valid_service_token(service_token):
            raise ValueError("Customer service credential is missing or invalid")
        self._token = service_token
        self._clock = clock

    @classmethod
    def from_environment(cls) -> "CustomerAdapter":
        return cls(
            os.getenv("ADVISOR_CUSTOMER_API_ORIGIN", ""),
            os.getenv("ADVISOR_CUSTOMER_SERVICE_TOKEN", ""),
        )

    async def lookup(self, reference: str, adviser_id: str) -> CustomerResult:
        correlation = uuid4()
        try:
            reference = normalized_reference(reference)
        except ValueError:
            return CustomerResult(CustomerStatus.INVALID_REFERENCE, correlation)
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", adviser_id):
            return CustomerResult(CustomerStatus.DENIED, correlation)

        headers = {
            "Authorization": f"Bearer {self._token}",
            "X-Adviser-Scope": adviser_id,
            "X-Correlation-ID": str(correlation),
            "Accept-Encoding": "identity",
        }
        try:
            async with (
                asyncio.timeout(ATTEMPT_SECONDS),
                httpx.AsyncClient(
                    timeout=ATTEMPT_SECONDS, follow_redirects=False, trust_env=False
                ) as client,
                client.stream(
                    "GET", f"{self.origin}{PATH_PREFIX}{reference}", headers=headers
                ) as response,
            ):
                if response.status_code in ERROR_STATUS:
                    return CustomerResult(
                        ERROR_STATUS[response.status_code], correlation
                    )
                if response.status_code in {502, 503, 504}:
                    return _failure(correlation, "CUSTOMER_TEMPORARY_OUTAGE")
                if response.status_code != 200:
                    return _failure(correlation, "CUSTOMER_INVALID_RESPONSE")
                media_type = (
                    response.headers.get("content-type", "")
                    .partition(";")[0]
                    .strip()
                    .lower()
                )
                if (
                    media_type != "application/json"
                    or response.headers.get("content-encoding", "identity")
                    != "identity"
                ):
                    return _failure(correlation, "CUSTOMER_INVALID_RESPONSE")
                body = bytearray()
                async for chunk in response.aiter_raw(chunk_size=MAX_RESULT_BYTES):
                    if len(body) + len(chunk) > MAX_RESULT_BYTES:
                        return _failure(correlation, "CUSTOMER_INVALID_RESPONSE")
                    body.extend(chunk)
                strict_json(bytes(body))
                facts = CustomerFacts.model_validate_json(body)
        except (TimeoutError, httpx.TimeoutException):
            return _failure(correlation, "CUSTOMER_TIMEOUT")
        except httpx.NetworkError:
            return _failure(correlation, "CUSTOMER_TEMPORARY_OUTAGE")
        except httpx.HTTPError:
            return _failure(correlation, "CUSTOMER_INVALID_RESPONSE")
        except (ValueError, RecursionError):
            return _failure(correlation, "CUSTOMER_INVALID_RESPONSE")

        elapsed = self._clock() - facts.observed_at
        if elapsed < timedelta():
            return _failure(correlation, "CUSTOMER_INVALID_RESPONSE")
        freshness: Literal["MISSING", "FRESH", "STALE"]
        if facts.age is None:
            freshness = "MISSING"
        elif elapsed > MAX_AGE_OF_FACT:
            freshness = "STALE"
        else:
            freshness = "FRESH"
        return CustomerResult(CustomerStatus.FOUND, correlation, facts, freshness)
