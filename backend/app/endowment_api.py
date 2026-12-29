"""Bounded HTTP client for the isolated synthetic Endowment service."""

import asyncio
import os
from logging import getLogger

import httpx

from app.customer_api import isolated_mock_origin, valid_service_token
from app.endowment_contract import PRODUCT, Outcome
from app.life_release import strict_json

PATH = "/v1/endowment/evaluate"
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1", "endowment-mock"}
ATTEMPT_SECONDS = 1
MAX_RESPONSE_BYTES = 4096
logger = getLogger(__name__)


def _failure(correlation: str, reason: str) -> Outcome:
    logger.warning(
        "Endowment evaluation failed correlation=%s reason=%s", correlation, reason
    )
    result = Outcome(status="TECHNICAL_ERROR")
    result._failure_code = reason
    return result


def _decode(body: bytes, status_code: int) -> Outcome:
    envelope = strict_json(body)
    if (
        not isinstance(envelope, dict)
        or envelope.get("schema_version") != "1.0"
        or envelope.get("synthetic_only") is not True
    ):
        raise ValueError("Invalid Endowment envelope version")
    result = Outcome.model_validate_json(body)
    if status_code == 200 and result.status in {
        "QUOTED",
        "INFORMATION_REQUIRED",
        "UNAVAILABLE",
    }:
        return result
    if status_code == 422 and result.status == "INVALID_REQUEST":
        return result
    raise ValueError("Endowment status and outcome disagree")


async def evaluate(facts: dict, correlation: str) -> Outcome:
    try:
        origin = isolated_mock_origin(
            os.getenv("ADVISOR_ENDOWMENT_API_ORIGIN", ""), ALLOWED_HOSTS
        )
        token = os.getenv("ADVISOR_ENDOWMENT_SERVICE_TOKEN", "")
        if not valid_service_token(token):
            raise ValueError("Invalid Endowment workload configuration")
    except ValueError:
        return _failure(correlation, "ENDOWMENT_CONFIGURATION")

    body = bytearray()
    try:
        async with (
            asyncio.timeout(ATTEMPT_SECONDS),
            httpx.AsyncClient(
                timeout=ATTEMPT_SECONDS, trust_env=False, follow_redirects=False
            ) as client,
            client.stream(
                "POST",
                f"{origin}{PATH}",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept-Encoding": "identity",
                    "X-Correlation-ID": correlation,
                },
                json={"schema_version": "1.0", "product_id": PRODUCT, "facts": facts},
            ) as response,
        ):
            if response.status_code in {502, 503, 504}:
                return _failure(correlation, "ENDOWMENT_TEMPORARY_OUTAGE")
            if response.status_code in {401, 403}:
                return _failure(correlation, "ENDOWMENT_CONFIGURATION")
            if response.status_code not in {200, 422}:
                return _failure(correlation, "ENDOWMENT_INVALID_RESPONSE")
            content_type = (
                response.headers.get("content-type", "")
                .partition(";")[0]
                .strip()
                .lower()
            )
            if (
                content_type != "application/json"
                or response.headers.get("content-encoding", "identity") != "identity"
            ):
                return _failure(correlation, "ENDOWMENT_INVALID_RESPONSE")
            async for chunk in response.aiter_raw(chunk_size=MAX_RESPONSE_BYTES):
                if len(body) + len(chunk) > MAX_RESPONSE_BYTES:
                    return _failure(correlation, "ENDOWMENT_INVALID_RESPONSE")
                body.extend(chunk)
            return _decode(bytes(body), response.status_code)
    except (TimeoutError, httpx.TimeoutException):
        return _failure(correlation, "ENDOWMENT_TIMEOUT")
    except httpx.NetworkError:
        return _failure(correlation, "ENDOWMENT_TEMPORARY_OUTAGE")
    except httpx.HTTPError:
        return _failure(correlation, "ENDOWMENT_INVALID_RESPONSE")
    except (ValueError, RecursionError):
        return _failure(correlation, "ENDOWMENT_INVALID_RESPONSE")
