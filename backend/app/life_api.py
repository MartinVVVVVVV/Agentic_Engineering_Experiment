"""Stateless, authenticated synthetic life evaluation API."""

import os
import re
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from http import HTTPStatus
from logging import getLogger
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.adviser_access import NO_STORE, require_adviser, require_same_origin
from app.life_eligibility import Evaluation, Question, Status
from app.life_pricing import PRECISION, ROUNDING_POLICY, PricedEvaluation, evaluate_life
from app.life_release import Release, ReleaseError, load_release, strict_json
from app.life_release_control import APPROVALS_ENV, selected_release
from app.life_release_operations import router as release_operations

router = APIRouter(prefix="/api/v1/life-quotes", tags=["synthetic life"])
router.include_router(release_operations)
logger = getLogger(__name__)
MAX_BODY_BYTES = 8192


class QuestionValidationView(BaseModel):
    type: Literal["string", "integer"]
    minimum: int | None = None
    maximum: int | None = None
    multiple_of: int | None = Field(default=None, alias="multipleOf")
    currency: str | None = None
    enum: tuple[str | int, ...] | None = None


class QuestionView(BaseModel):
    id: str
    label: str
    required: bool
    validation: QuestionValidationView


class QuoteView(BaseModel):
    product_id: str
    currency: str
    cover_amount: str
    term_years: int
    premium_frequency: Literal["MONTHLY"]
    premium_pattern: Literal["LEVEL"]
    monthly_premium: str
    valid_until_exclusive: date
    conditions: tuple[str, ...]


class ProvenanceView(BaseModel):
    engine_build: str
    release_id: str
    release_manifest_sha256: str
    valuation_date: date
    precision: int
    rounding: str


class EvaluationView(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    synthetic_only: Literal[True] = True
    status: Literal[
        "QUOTED",
        "INFORMATION_REQUIRED",
        "REFERRAL_REQUIRED",
        "UNAVAILABLE",
        "INVALID_REQUEST",
        "TECHNICAL_ERROR",
    ]
    reason_codes: tuple[str, ...]
    provenance: ProvenanceView | None = None
    questions: tuple[QuestionView, ...] | None = None
    quote: QuoteView | None = None


WIRE_REQUEST = {
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["schema_version", "product_id", "facts"],
                    "properties": {
                        "schema_version": {"const": "1.0"},
                        "product_id": {"type": "string", "maxLength": 64},
                        "facts": {"type": "object"},
                    },
                }
            }
        },
    }
}


def utc_valuation_date() -> date:
    return datetime.now(UTC).date()


def configured_release(valuation_date: date) -> Release | None:
    if os.getenv(APPROVALS_ENV) is not None:
        return selected_release(valuation_date)
    path = os.getenv("ADVISOR_LIFE_RELEASE_DIR", "")
    digest = os.getenv("ADVISOR_LIFE_RELEASE_MANIFEST_SHA256", "")
    if (
        not path
        or not Path(path).is_absolute()
        or not re.fullmatch(r"[0-9a-f]{64}", digest)
    ):
        return None
    try:
        return load_release(Path(path), expected_manifest_sha256=digest)
    except ReleaseError:
        return None


def _response(status: HTTPStatus, content: dict, correlation_id: str) -> JSONResponse:
    body = EvaluationView.model_validate(content).model_dump(
        mode="json", exclude_none=True, by_alias=True
    )
    return JSONResponse(
        body,
        status_code=status,
        headers={**NO_STORE, "X-Correlation-ID": correlation_id},
    )


def _error(
    status: HTTPStatus, outcome: Status, reason: str, correlation_id: str
) -> JSONResponse:
    if outcome == Status.TECHNICAL_ERROR:
        logger.warning("Life evaluation %s failed: %s", correlation_id, reason)
    return _response(
        status, {"status": outcome, "reason_codes": [reason]}, correlation_id
    )


def _public_question(question: Question) -> dict:
    data = asdict(question)
    validation = {
        key: value
        for key, value in data["validation"].items()
        if value is not None and value != ()
    }
    if "multiple_of" in validation:
        validation["multipleOf"] = validation.pop("multiple_of")
    data["validation"] = validation
    return data


def _public_quote(quote: PricedEvaluation) -> dict:
    return {
        "product_id": quote.product_id,
        "currency": quote.currency,
        "cover_amount": format(quote.cover_amount, ".2f"),
        "term_years": quote.term_years,
        "premium_frequency": "MONTHLY",
        "premium_pattern": "LEVEL",
        "monthly_premium": str(quote.monthly_premium),
        "valid_until_exclusive": quote.valid_until_exclusive.isoformat(),
        "conditions": quote.conditions,
    }


@dataclass(frozen=True)
class EvaluationContext:
    valuation_date: date
    release: Release | None
    build: str

    def provenance(self) -> dict | None:
        if (
            not self.release
            or not self.build
            or not self.release.start <= self.valuation_date < self.release.end
        ):
            return None
        return {
            "engine_build": self.build,
            "release_id": self.release.release_id,
            "release_manifest_sha256": self.release.digest,
            "valuation_date": self.valuation_date.isoformat(),
            "precision": PRECISION,
            "rounding": ROUNDING_POLICY,
        }


def evaluation_context() -> EvaluationContext:
    valuation_date = utc_valuation_date()
    release = configured_release(valuation_date)
    build = os.getenv("ADVISOR_LIFE_ENGINE_BUILD", "")
    if not re.fullmatch(r"(?:[0-9a-f]{40}|(?:sha256:)?[0-9a-f]{64})", build):
        build = ""
    return EvaluationContext(valuation_date, release, build)


def _evaluate(payload: object, correlation_id: str) -> JSONResponse:
    return evaluate_in_context(payload, correlation_id, evaluation_context())


def evaluate_in_context(
    payload: object, correlation_id: str, context: EvaluationContext
) -> JSONResponse:
    result = evaluate_life(
        payload, context.release, context.valuation_date, context.build
    )
    if isinstance(result, Evaluation) and result.status == Status.TECHNICAL_ERROR:
        return _error(
            HTTPStatus.SERVICE_UNAVAILABLE,
            result.status,
            result.reason_codes[0],
            correlation_id,
        )
    content: dict = {"status": result.status, "reason_codes": []}
    content["provenance"] = context.provenance()
    if isinstance(result, PricedEvaluation):
        content["quote"] = _public_quote(result)
    else:
        content["reason_codes"] = result.reason_codes
        if result.questions:
            content["questions"] = [
                _public_question(question) for question in result.questions
            ]
    status = (
        HTTPStatus.UNPROCESSABLE_CONTENT
        if result.status == Status.INVALID_REQUEST
        else HTTPStatus.OK
    )
    return _response(status, content, correlation_id)


@router.post(
    "/evaluate",
    dependencies=[Depends(require_adviser), Depends(require_same_origin)],
    openapi_extra=WIRE_REQUEST,
    response_model=EvaluationView,
    responses={
        400: {"model": EvaluationView},
        401: {"description": "Authentication required"},
        403: {"description": "Request origin denied"},
        413: {"model": EvaluationView},
        422: {"model": EvaluationView},
        500: {"model": EvaluationView},
        503: {"model": EvaluationView},
    },
)
async def evaluate(request: Request) -> JSONResponse:
    correlation_id = uuid4().hex
    media_type = (
        request.headers.get("content-type", "").partition(";")[0].strip().lower()
    )
    if media_type != "application/json":
        return _error(
            HTTPStatus.BAD_REQUEST,
            Status.INVALID_REQUEST,
            "JSON_REQUIRED",
            correlation_id,
        )
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BODY_BYTES:
            return _error(
                HTTPStatus.CONTENT_TOO_LARGE,
                Status.INVALID_REQUEST,
                "REQUEST_TOO_LARGE",
                correlation_id,
            )
        body.extend(chunk)
    try:
        payload = strict_json(bytes(body))
    except (ValueError, RecursionError):
        return _error(
            HTTPStatus.BAD_REQUEST,
            Status.INVALID_REQUEST,
            "INVALID_JSON",
            correlation_id,
        )
    return await evaluate_payload(payload, correlation_id)


async def evaluate_payload(payload: object, correlation_id: str) -> JSONResponse:
    try:
        return await run_in_threadpool(_evaluate, payload, correlation_id)
    except Exception:
        return _error(
            HTTPStatus.INTERNAL_SERVER_ERROR,
            Status.TECHNICAL_ERROR,
            "EVALUATION_FAILED",
            correlation_id,
        )
