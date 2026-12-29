"""Authenticated product dispatch for adviser-owned quote workspaces."""

from datetime import date, datetime
from http import HTTPStatus
from json import loads
from logging import getLogger
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, ValidationError, model_validator
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from app import (
    endowment_api,
    life_api,
    quote_preferences,
    quote_revisions,
    recovery_store,
)
from app import product_session_repository as sessions
from app import workspace_repository as workspaces
from app.adviser_access import NO_STORE, require_same_origin
from app.endowment_contract import PRODUCT as ENDOWMENT_PRODUCT
from app.endowment_contract import AdviserInputs
from app.endowment_contract import Outcome as EndowmentOutcome
from app.life_eligibility import Status, revision_questions
from app.life_release import strict_json
from app.recovery_context import upstream_context
from app.workspaces import CurrentAdviser, _workspace_errors

logger = getLogger(__name__)
router = APIRouter(prefix="/{workspace_id}/product-sessions", tags=["product sessions"])
LIFE_PRODUCT = "SYN_TERM_LIFE"
SUPPORTED_PRODUCTS = {LIFE_PRODUCT, ENDOWMENT_PRODUCT}


class ProductRequest(BaseModel, strict=True, extra="forbid"):
    product_id: Annotated[str, Field(min_length=1, max_length=64)]


class EvaluationRequest(BaseModel, strict=True, extra="forbid"):
    facts: dict[str, object]
    snapshot_id: Annotated[UUID, Field(strict=False)] | None = None
    request_id: Annotated[UUID, Field(strict=False)] | None = None

    @model_validator(mode="after")
    def paired_context(self):
        if (self.snapshot_id is None) != (self.request_id is None):
            raise ValueError(
                "Snapshot and request identifiers must be supplied together"
            )
        return self


class PreferenceRequest(BaseModel, extra="forbid"):
    revision_id: UUID
    request_id: UUID
    expected_preference: UUID | None


class HandoffView(BaseModel):
    reference: UUID
    revision_id: UUID
    actor_adviser_id: str
    selected_at: datetime


class PreferenceView(BaseModel):
    version: UUID | None
    current: HandoffView | None
    valuation_date: date


async def _body(request: Request) -> object:
    media_type = (
        request.headers.get("content-type", "").partition(";")[0].lower().strip()
    )
    if media_type != "application/json":
        raise HTTPException(415, "JSON request required", NO_STORE)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > life_api.MAX_BODY_BYTES:
            raise HTTPException(413, "Product request is too large", NO_STORE)
        body.extend(chunk)
    try:
        return strict_json(bytes(body))
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid product request", NO_STORE) from None


def _unsupported(correlation: str) -> Response:
    return life_api._error(
        HTTPStatus.UNPROCESSABLE_CONTENT,
        Status.INVALID_REQUEST,
        "UNSUPPORTED_PRODUCT",
        correlation,
    )


@router.post(
    "",
    dependencies=[Depends(require_same_origin)],
    response_model=sessions.ProductSession,
)
async def start_session(
    workspace_id: UUID, request: Request, adviser: CurrentAdviser, response: Response
) -> sessions.ProductSession | Response:
    with _workspace_errors():
        await run_in_threadpool(workspaces.get_owned, adviser.adviser_id, workspace_id)
    body = await _body(request)
    try:
        product = ProductRequest.model_validate(body).product_id
    except ValidationError:
        raise HTTPException(422, "Invalid product request", NO_STORE) from None
    if product not in SUPPORTED_PRODUCTS:
        return _unsupported(uuid4().hex)
    with _workspace_errors():
        try:
            session = await run_in_threadpool(
                sessions.start_owned, adviser.adviser_id, workspace_id, product
            )
        except sessions.ConfirmationRequired:
            raise HTTPException(
                409, "Confirm workspace facts to start a product session", NO_STORE
            ) from None
    response.headers.update(NO_STORE)
    return session


@router.get("")
def list_sessions(
    workspace_id: UUID,
    adviser: CurrentAdviser,
    response: Response,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
    product_id: Literal["SYN_TERM_LIFE", "SYN_ENDOWMENT"] | None = None,
) -> dict:
    with _workspace_errors():
        workspaces.get_owned(adviser.adviser_id, workspace_id)
        items = sessions.list_owned(
            adviser.adviser_id, workspace_id, offset, product_id
        )
    response.headers.update(NO_STORE)
    return {
        "sessions": items[:20],
        "next_offset": offset + 20 if len(items) > 20 else None,
    }


@router.get("/{session_id}")
def get_session(
    workspace_id: UUID, session_id: UUID, adviser: CurrentAdviser, response: Response
) -> sessions.ProductSession:
    with _workspace_errors():
        session = sessions.get_owned(adviser.adviser_id, workspace_id, session_id)
    response.headers.update(NO_STORE)
    return session


@router.get("/{session_id}/revisions")
def get_history(
    workspace_id: UUID,
    session_id: UUID,
    adviser: CurrentAdviser,
    response: Response,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> dict:
    with _workspace_errors():
        result = quote_revisions.history(
            adviser.adviser_id, workspace_id, session_id, offset
        )
    context = (
        life_api.evaluation_context() if result["product_id"] == LIFE_PRODUCT else None
    )
    result["edit_questions"] = (
        [
            life_api._public_question(question)
            for question in revision_questions(context.release)
        ]
        if context and context.release is not None and context.provenance() is not None
        else []
    )
    response.headers.update(NO_STORE)
    return result


async def _evaluate_endowment(
    adviser_id: str,
    workspace: UUID,
    session_id: UUID,
    evaluation: EvaluationRequest,
    correlation: str,
    workspace_version: int,
) -> Response:
    if evaluation.snapshot_id is None or evaluation.request_id is None:
        raise HTTPException(
            422, "Endowment requires a snapshot and request ID", NO_STORE
        )
    try:
        answers = AdviserInputs.model_validate(evaluation.facts).model_dump(
            exclude_none=True
        )
    except ValidationError:
        return life_api._error(
            HTTPStatus.UNPROCESSABLE_CONTENT,
            Status.INVALID_REQUEST,
            "INVALID_ENDOWMENT_INPUT",
            correlation,
        )

    started_at = monotonic()
    attempt = await run_in_threadpool(
        quote_revisions.prepare_endowment,
        adviser_id,
        workspace,
        session_id,
        evaluation.snapshot_id,
        evaluation.request_id,
        answers,
    )
    outcome = attempt.replay
    status = HTTPStatus.OK
    if outcome is None:
        context = upstream_context("ENDOWMENT", life_api.utc_valuation_date())
        try:
            result = await endowment_api.evaluate(attempt.facts, correlation)
        except Exception:
            result = EndowmentOutcome(status="TECHNICAL_ERROR")
        outcome = result.model_dump(mode="json", exclude_none=True)
        if result.status == "TECHNICAL_ERROR":
            status = HTTPStatus.SERVICE_UNAVAILABLE
            code = result._failure_code or "ENDOWMENT_UNEXPECTED"
            replay = None
            if code in {"ENDOWMENT_TIMEOUT", "ENDOWMENT_TEMPORARY_OUTAGE"}:
                replay = {
                    "workspace_version": workspace_version,
                    "snapshot_id": str(evaluation.snapshot_id),
                    "request_id": str(evaluation.request_id),
                    "answers": answers,
                    "last_revision": str(attempt.last_revision)
                    if attempt.last_revision
                    else None,
                    "context": context,
                }
            await run_in_threadpool(
                recovery_store.record,
                adviser_id,
                workspace,
                UUID(correlation),
                "endowment",
                code,
                session=session_id,
                replay=replay,
                evaluation_ms=round((monotonic() - started_at) * 1000),
            )
        elif result.status == "INVALID_REQUEST":
            status = HTTPStatus.UNPROCESSABLE_CONTENT
        else:
            outcome = await run_in_threadpool(
                quote_revisions.save_endowment,
                adviser_id,
                workspace,
                session_id,
                evaluation.request_id,
                attempt,
                outcome,
                started_at=started_at,
            )
    return JSONResponse(
        outcome,
        status_code=status,
        headers={**NO_STORE, "X-Correlation-ID": correlation},
    )


@router.post(
    "/{session_id}/evaluate",
    dependencies=[Depends(require_same_origin)],
    response_model=life_api.EvaluationView | EndowmentOutcome,
)
async def evaluate_session(
    workspace_id: UUID, session_id: UUID, request: Request, adviser: CurrentAdviser
) -> Response:
    with _workspace_errors():
        workspace = await run_in_threadpool(
            workspaces.get_owned, adviser.adviser_id, workspace_id
        )
        session = await run_in_threadpool(
            sessions.get_owned, adviser.adviser_id, workspace_id, session_id
        )
    correlation = uuid4().hex
    if session.product_id not in SUPPORTED_PRODUCTS:
        return _unsupported(correlation)
    body = await _body(request)
    try:
        evaluation = EvaluationRequest.model_validate(body)
    except ValidationError:
        raise HTTPException(
            422, "Invalid product evaluation request", NO_STORE
        ) from None

    start = monotonic()
    with _workspace_errors():
        try:
            if session.product_id == ENDOWMENT_PRODUCT:
                outcome = await _evaluate_endowment(
                    adviser.adviser_id,
                    workspace_id,
                    session_id,
                    evaluation,
                    correlation,
                    workspace.version,
                )
            else:
                outcome = await run_in_threadpool(
                    quote_revisions.evaluate,
                    adviser.adviser_id,
                    workspace_id,
                    session_id,
                    evaluation.facts,
                    evaluation.snapshot_id,
                    evaluation.request_id,
                    correlation,
                )
                if outcome.status_code >= 500:
                    await run_in_threadpool(
                        recovery_store.record,
                        adviser.adviser_id,
                        workspace_id,
                        UUID(correlation),
                        "life",
                        loads(outcome.body)["reason_codes"][0],
                        session=session_id,
                        evaluation_ms=round((monotonic() - start) * 1000),
                    )
        except quote_revisions.EvaluationStale:
            raise HTTPException(
                409, "Quote context changed. Review before evaluating again.", NO_STORE
            ) from None
    logger.info(
        "Product evaluation correlation=%s elapsed_ms=%.1f status=%s",
        correlation,
        (monotonic() - start) * 1000,
        outcome.status_code,
    )
    return outcome


@router.get("/{session_id}/preference", response_model=PreferenceView)
def read_preference(
    workspace_id: UUID, session_id: UUID, adviser: CurrentAdviser, response: Response
) -> dict:
    with _workspace_errors():
        preference = quote_preferences.read(
            adviser.adviser_id, workspace_id, session_id
        )
    response.headers.update(NO_STORE)
    return preference


@router.post(
    "/{session_id}/preference",
    dependencies=[Depends(require_same_origin)],
    response_model=PreferenceView,
)
async def select_preference(
    workspace_id: UUID,
    session_id: UUID,
    request: Request,
    adviser: CurrentAdviser,
    response: Response,
) -> dict:
    with _workspace_errors():
        await run_in_threadpool(
            sessions.get_owned, adviser.adviser_id, workspace_id, session_id
        )
        body = await _body(request)
        try:
            attempt = PreferenceRequest.model_validate(body)
        except ValidationError:
            raise HTTPException(422, "Invalid preference request", NO_STORE) from None
        try:
            preference = await run_in_threadpool(
                quote_preferences.select,
                adviser.adviser_id,
                workspace_id,
                session_id,
                attempt.revision_id,
                attempt.request_id,
                attempt.expected_preference,
            )
        except quote_preferences.PreferenceConflict:
            raise HTTPException(
                409,
                "Quote or preference changed. Review the history and try again.",
                NO_STORE,
            ) from None
    response.headers.update(NO_STORE)
    return preference
