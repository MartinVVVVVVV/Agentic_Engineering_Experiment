"""Separate synthetic Endowment fixture service."""

import asyncio
import os
from datetime import date
from hmac import compare_digest
from http import HTTPStatus
from typing import Annotated, Literal

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.customer_api import valid_service_token
from app.life_release import strict_json

NO_STORE = {"Cache-Control": "no-store"}
MAX_BYTES = 2048
PRODUCT = "SYN_ENDOWMENT"
Money = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]{0,8})\.[0-9]{2}$")]


class Facts(BaseModel, extra="forbid", strict=True):
    confirmed_age: Annotated[int, Field(ge=0, le=120)] | None = None
    monthly_contribution: Money | None = None
    term_years: Annotated[int, Field(ge=1, le=60)] | None = None


class EvaluationRequest(BaseModel, extra="forbid", strict=True):
    schema_version: Literal["1.0"]
    product_id: Literal["SYN_ENDOWMENT"]
    facts: Facts


REQUEST_SCHEMA = EvaluationRequest.model_json_schema()
REQUEST_SCHEMA["properties"]["facts"] = REQUEST_SCHEMA.pop("$defs")["Facts"]


class Quote(BaseModel, frozen=True):
    source_quote_id: str
    currency: Literal["ZAR"]
    monthly_contribution: Money
    term_years: int
    illustration: Money
    valid_until_exclusive: date
    conditions: tuple[str, ...]


class Question(BaseModel, frozen=True):
    id: str
    label: str
    type: Literal["integer", "decimal"]


class Outcome(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    synthetic_only: Literal[True] = True
    status: Literal[
        "QUOTED",
        "INFORMATION_REQUIRED",
        "INVALID_REQUEST",
        "UNAVAILABLE",
        "DENIED",
        "TECHNICAL_ERROR",
    ]
    quote: Quote | None = None
    questions: tuple[Question, ...] | None = None


FIXTURE_FACTS = Facts(confirmed_age=35, monthly_contribution="1000.00", term_years=5)
FIXTURE_QUOTE = Quote(
    source_quote_id="SYN-ENDOWMENT-001",
    currency="ZAR",
    monthly_contribution="1000.00",
    term_years=5,
    illustration="60000.00",
    valid_until_exclusive=date(2028, 1, 1),
    conditions=("SYNTHETIC_DEMONSTRATION_ONLY", "ILLUSTRATION_NOT_GUARANTEED"),
)
QUESTIONS = (
    Question(id="confirmed_age", label="Confirmed age in years", type="integer"),
    Question(
        id="monthly_contribution", label="Monthly contribution in ZAR", type="decimal"
    ),
    Question(id="term_years", label="Term in years", type="integer"),
)


def _reply(status: HTTPStatus, outcome: Outcome) -> JSONResponse:
    return JSONResponse(
        outcome.model_dump(mode="json", exclude_none=True),
        status_code=status,
        headers=NO_STORE,
    )


def _evaluate(facts: Facts) -> Outcome:
    missing = tuple(q for q in QUESTIONS if getattr(facts, q.id) is None)
    if missing:
        return Outcome(status="INFORMATION_REQUIRED", questions=missing)
    if facts != FIXTURE_FACTS:
        return Outcome(status="UNAVAILABLE")
    return Outcome(status="QUOTED", quote=FIXTURE_QUOTE)


def create_mock(service_token: str, mode: str = "normal") -> FastAPI:
    if not valid_service_token(service_token):
        raise ValueError("Endowment mock service credential is missing or invalid")
    if mode not in {"normal", "delay", "malformed", "unavailable"}:
        raise ValueError("Endowment mock fault mode is invalid")
    expected = f"Bearer {service_token}".encode()
    app = FastAPI(title="AdvisorOne synthetic Endowment mock")

    @app.post(
        "/v1/endowment/evaluate",
        response_model=Outcome,
        responses={
            403: {"model": Outcome},
            413: {"model": Outcome},
            422: {"model": Outcome},
            503: {"model": Outcome},
        },
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {"schema": REQUEST_SCHEMA},
                },
            }
        },
    )
    async def evaluate(request: Request) -> Response:
        credentials = request.headers.getlist("authorization")
        if len(credentials) != 1 or not compare_digest(
            credentials[0].encode(), expected
        ):
            return _reply(HTTPStatus.FORBIDDEN, Outcome(status="DENIED"))
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_BYTES:
                return _reply(
                    HTTPStatus.CONTENT_TOO_LARGE, Outcome(status="INVALID_REQUEST")
                )
            body.extend(chunk)
        try:
            payload = EvaluationRequest.model_validate(strict_json(bytes(body)))
        except (ValueError, RecursionError):
            return _reply(
                HTTPStatus.UNPROCESSABLE_CONTENT, Outcome(status="INVALID_REQUEST")
            )

        if mode == "delay":
            await asyncio.sleep(1.5)
        if mode == "malformed":
            return Response(b"{", media_type="application/json", headers=NO_STORE)
        if mode in {"delay", "unavailable"}:
            return _reply(
                HTTPStatus.SERVICE_UNAVAILABLE, Outcome(status="TECHNICAL_ERROR")
            )
        return _reply(HTTPStatus.OK, _evaluate(payload.facts))

    return app


def create_mock_from_environment() -> FastAPI:
    return create_mock(
        os.getenv("ADVISOR_ENDOWMENT_SERVICE_TOKEN", ""),
        os.getenv("ADVISOR_ENDOWMENT_MOCK_MODE", "normal"),
    )
