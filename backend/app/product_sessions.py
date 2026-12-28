"""Authenticated product dispatch for adviser-owned quote workspaces."""

from http import HTTPStatus
from logging import getLogger
from time import monotonic
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from app import life_api
from app import product_session_repository as sessions
from app import workspace_repository as workspaces
from app.adviser_access import NO_STORE, require_same_origin
from app.life_eligibility import Status
from app.life_release import strict_json
from app.workspaces import CurrentAdviser, _workspace_errors

logger = getLogger(__name__)
router = APIRouter(prefix="/{workspace_id}/product-sessions", tags=["product sessions"])
PRODUCT = "SYN_TERM_LIFE"


class ProductRequest(BaseModel, strict=True, extra="forbid"):
    product_id: Annotated[str, Field(min_length=1, max_length=64)]


class EvaluationRequest(BaseModel, strict=True, extra="forbid"):
    facts: dict[str, object]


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
    if product != PRODUCT:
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


@router.get("/{session_id}")
def get_session(
    workspace_id: UUID, session_id: UUID, adviser: CurrentAdviser, response: Response
) -> sessions.ProductSession:
    with _workspace_errors():
        session = sessions.get_owned(adviser.adviser_id, workspace_id, session_id)
    response.headers.update(NO_STORE)
    return session


@router.post(
    "/{session_id}/evaluate",
    dependencies=[Depends(require_same_origin)],
    response_model=life_api.EvaluationView,
)
async def evaluate_session(
    workspace_id: UUID, session_id: UUID, request: Request, adviser: CurrentAdviser
) -> Response:
    with _workspace_errors():
        await run_in_threadpool(workspaces.get_owned, adviser.adviser_id, workspace_id)
        session = await run_in_threadpool(
            sessions.get_owned, adviser.adviser_id, workspace_id, session_id
        )
    correlation = uuid4().hex
    if session.product_id != PRODUCT:
        return _unsupported(correlation)
    body = await _body(request)
    try:
        evaluation = EvaluationRequest.model_validate(body)
    except ValidationError:
        raise HTTPException(
            422, "Invalid product evaluation request", NO_STORE
        ) from None

    # The snapshot anchors confirmed workspace context. The look-up age is an
    # observation, so the engine still asks for an age at hypothetical inception.
    start = monotonic()
    outcome = await life_api.evaluate_payload(
        {
            "schema_version": "1.0",
            "product_id": session.product_id,
            "facts": evaluation.facts,
        },
        correlation,
    )
    logger.info(
        "Product evaluation correlation=%s elapsed_ms=%.1f status=%s",
        correlation,
        (monotonic() - start) * 1000,
        outcome.status_code,
    )
    return outcome
