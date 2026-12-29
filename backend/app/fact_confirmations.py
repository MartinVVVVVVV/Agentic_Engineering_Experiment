"""Owner-scoped synthetic facts lookup and explicit confirmation."""

from datetime import timedelta
from http import HTTPStatus
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import AwareDatetime, BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from app import experiment_evidence, recovery_store
from app import workspace_repository as repo
from app.adviser_access import NO_STORE, require_same_origin
from app.customer_api import (
    CustomerAdapter,
    CustomerResult,
    CustomerStatus,
    SourceCode,
    normalized_reference,
    utc_now,
)
from app.life_release import strict_json
from app.recovery_context import upstream_context
from app.workspaces import CurrentAdviser, _workspace_errors

router = APIRouter()
Age = Annotated[int, Field(ge=0, le=120)]


class Lookup(BaseModel, strict=True, extra="forbid"):
    reference: str


class Observation(BaseModel, strict=True, extra="forbid"):
    source: SourceCode
    source_version: SourceCode
    observed_at: AwareDatetime
    age: Age | None
    freshness: Literal["MISSING", "FRESH", "STALE"]


class Confirmation(BaseModel, strict=True, extra="forbid"):
    mode: Literal["customer", "prospect"]
    version: int = Field(ge=1, le=2**63 - 1)
    age: Age | None
    reference: str | None = None
    observation: Observation | None = None


async def _read_json(request: Request) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 2048:
            raise HTTPException(413, "Fact request is too large", NO_STORE)
        body.extend(chunk)
    try:
        strict_json(bytes(body))
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid fact request", NO_STORE) from None
    return bytes(body)


async def _lookup(
    reference: str,
    owner: str,
    workspace_id: UUID,
    operation: str,
    version: int,
    confirmation: Confirmation | None = None,
) -> Observation:
    try:
        reference = normalized_reference(reference)
    except ValueError:
        raise HTTPException(
            422, "Enter a valid synthetic customer reference", NO_STORE
        ) from None
    context = upstream_context("CUSTOMER", utc_now().date())
    try:
        adapter = CustomerAdapter.from_environment()
    except ValueError:
        result = CustomerResult(
            CustomerStatus.TECHNICAL_FAILURE,
            uuid4(),
            failure_code="CUSTOMER_CONFIGURATION",
        )
    else:
        try:
            result = await adapter.lookup(reference, owner)
        except Exception:
            result = CustomerResult(
                CustomerStatus.TECHNICAL_FAILURE,
                uuid4(),
                failure_code="CUSTOMER_UNEXPECTED",
            )

    if result.status is CustomerStatus.TECHNICAL_FAILURE:
        code = result.failure_code or "CUSTOMER_UNEXPECTED"
        replay = None
        if code in {"CUSTOMER_TIMEOUT", "CUSTOMER_TEMPORARY_OUTAGE"}:
            replay = {
                "workspace_version": version,
                "reference": reference,
                "context": context,
                "confirmation": confirmation.model_dump(mode="json")
                if confirmation
                else None,
            }
        await run_in_threadpool(
            recovery_store.record,
            owner,
            workspace_id,
            result.correlation_id,
            operation,
            code,
            replay=replay,
        )
        raise HTTPException(
            503,
            "Customer service unavailable. Retry this lookup.",
            {**NO_STORE, "X-Correlation-ID": str(result.correlation_id)},
        )
    with _workspace_errors():
        await run_in_threadpool(
            experiment_evidence.record_customer_lookup,
            owner,
            workspace_id,
            result.correlation_id,
        )
    if result.facts is None or result.freshness is None:
        raise HTTPException(
            404, "Customer facts are unavailable for this reference", NO_STORE
        )
    facts = result.facts
    return Observation(
        source=facts.source,
        source_version=facts.source_version,
        observed_at=facts.observed_at,
        age=facts.age,
        freshness=result.freshness,
    )


@router.post(
    "/{workspace_id}/customer-lookup", dependencies=[Depends(require_same_origin)]
)
async def lookup_customer(
    workspace_id: UUID, request: Request, adviser: CurrentAdviser, response: Response
) -> Observation:
    body = await _read_json(request)
    try:
        lookup = Lookup.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Invalid fact request", NO_STORE) from None
    with _workspace_errors():
        workspace = await run_in_threadpool(
            repo.get_owned, adviser.adviser_id, workspace_id
        )
    response.headers.update(NO_STORE)
    return await _lookup(
        lookup.reference,
        adviser.adviser_id,
        workspace_id,
        "customer_lookup",
        workspace.version,
    )


@router.post(
    "/{workspace_id}/fact-confirmations",
    status_code=HTTPStatus.CREATED,
    dependencies=[Depends(require_same_origin)],
)
async def confirm_facts(
    workspace_id: UUID, request: Request, adviser: CurrentAdviser, response: Response
) -> dict[str, UUID | int]:
    body = await _read_json(request)
    try:
        confirmation = Confirmation.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Invalid fact request", NO_STORE) from None

    owner = adviser.adviser_id
    with _workspace_errors():
        workspace = await run_in_threadpool(repo.get_owned, owner, workspace_id)
        if workspace.version != confirmation.version:
            raise repo.WorkspaceStale()

    shown = confirmation.observation
    reference = confirmation.reference
    if confirmation.mode == "customer":
        if (
            reference is None
            or shown is None
            or shown.observed_at.utcoffset() != timedelta()
        ):
            raise HTTPException(
                422, "Look up the customer before confirming facts", NO_STORE
            )
        latest = await _lookup(
            reference,
            owner,
            workspace_id,
            "customer_confirmation",
            workspace.version,
            confirmation,
        )
        if shown != latest:
            raise HTTPException(
                409, "Source facts changed. Look up the customer again.", NO_STORE
            )
    elif reference is not None or shown is not None:
        raise HTTPException(
            422, "Prospect confirmation cannot contain Customer source facts", NO_STORE
        )

    with _workspace_errors():
        snapshot = await run_in_threadpool(
            repo.confirm_owned,
            owner,
            workspace_id,
            confirmation.version,
            confirmation.mode,
            confirmation.age,
            shown.source if shown else None,
            shown.source_version if shown else None,
            shown.observed_at if shown else None,
            shown.freshness if shown else None,
        )
    response.headers.update(NO_STORE)
    return {"snapshot_id": snapshot, "version": confirmation.version + 1}
