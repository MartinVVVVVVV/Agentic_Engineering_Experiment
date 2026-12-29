"""Explicit, scoped recovery commands for identifiable synthetic failures."""

import os
from http import HTTPStatus
from json import dumps
from logging import getLogger
from time import monotonic
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import TypeAdapter
from starlette.concurrency import run_in_threadpool

from app import endowment_api, life_api, quote_revisions, recovery_store
from app import workspace_repository as workspaces
from app.adviser_access import NO_STORE, Adviser, require_adviser, require_same_origin
from app.customer_api import CustomerAdapter, CustomerStatus, utc_now
from app.fact_confirmations import Confirmation, Observation
from app.life_release import strict_json
from app.recovery_context import upstream_context
from app.workspaces import _workspace_errors

router = APIRouter(
    prefix="/{workspace_id}/processing-exceptions", tags=["processing recovery"]
)
logger = getLogger(__name__)
operator_list = TypeAdapter(list[str])


def require_recovery_operator(
    adviser: Annotated[Adviser, Depends(require_adviser)],
) -> Adviser:
    try:
        allowed = operator_list.validate_python(
            strict_json(os.getenv("ADVISOR_RECOVERY_OPERATORS", "[]")), strict=True
        )
    except (ValueError, RecursionError):
        allowed = []
    if adviser.adviser_id not in allowed:
        raise HTTPException(HTTPStatus.FORBIDDEN, "Recovery operation denied", NO_STORE)
    return adviser


Operator = Annotated[Adviser, Depends(require_recovery_operator)]


def _conflict() -> HTTPException:
    return HTTPException(
        409, "Recovery context changed or is unavailable. Review the case.", NO_STORE
    )


@router.get("")
def list_exceptions(
    workspace_id: UUID,
    operator: Operator,
    response: Response,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> dict:
    with _workspace_errors():
        rows = recovery_store.list_owned(operator.adviser_id, workspace_id, offset)
    response.headers.update(NO_STORE)
    return {
        "exceptions": rows[:20],
        "next_offset": offset + 20 if len(rows) > 20 else None,
    }


@router.get("/{correlation}")
def get_exception(
    workspace_id: UUID, correlation: UUID, operator: Operator, response: Response
) -> dict:
    with _workspace_errors():
        result = recovery_store.detail(operator.adviser_id, workspace_id, correlation)
    response.headers.update(NO_STORE)
    return result


@router.post("/{correlation}/resolve", dependencies=[Depends(require_same_origin)])
def resolve_exception(
    workspace_id: UUID, correlation: UUID, operator: Operator, response: Response
) -> dict:
    try:
        with _workspace_errors():
            recovery_store.resolve(operator.adviser_id, workspace_id, correlation)
    except recovery_store.RecoveryConflict:
        raise _conflict() from None
    return get_exception(workspace_id, correlation, operator, response)


async def _retry_endowment(owner: str, workspace: UUID, correlation: UUID, case: dict):
    started_at = monotonic()
    replay = case["replay"]
    today = life_api.utc_valuation_date()
    if replay["context"] != upstream_context("ENDOWMENT", today):
        raise recovery_store.RecoveryConflict()
    session = case["session_id"]
    request_id = UUID(replay["request_id"])
    attempt = await run_in_threadpool(
        quote_revisions.prepare_endowment,
        owner,
        workspace,
        session,
        UUID(replay["snapshot_id"]),
        request_id,
        replay["answers"],
    )
    if attempt.replay is None and (
        (str(attempt.last_revision) if attempt.last_revision else None)
        != replay["last_revision"]
    ):
        raise recovery_store.RecoveryConflict()
    if attempt.replay is None:
        result = await endowment_api.evaluate(attempt.facts, correlation.hex)
        if result.status in {"TECHNICAL_ERROR", "INVALID_REQUEST"}:
            return False
        if life_api.utc_valuation_date() != today or (
            result.quote and result.quote.valid_until_exclusive <= today
        ):
            raise recovery_store.RecoveryConflict()
        outcome = result.model_dump(mode="json", exclude_none=True)
    else:
        outcome = attempt.replay
    await run_in_threadpool(
        quote_revisions.save_endowment,
        owner,
        workspace,
        session,
        request_id,
        attempt,
        outcome,
        recovery_case=correlation,
        started_at=started_at,
    )
    return True


async def _retry_customer(owner: str, workspace: UUID, correlation: UUID, case: dict):
    replay = case["replay"]
    if replay["context"] != upstream_context("CUSTOMER", utc_now().date()):
        raise recovery_store.RecoveryConflict()
    adapter = CustomerAdapter.from_environment()
    result = await adapter.lookup(replay["reference"], owner)
    if result.status != CustomerStatus.FOUND:
        return False
    saved = await run_in_threadpool(workspaces.get_owned, owner, workspace)
    if saved.version != replay["workspace_version"]:
        raise recovery_store.RecoveryConflict()
    if case["operation"] == "customer_lookup":
        await run_in_threadpool(
            recovery_store.finish, owner, workspace, correlation, success=True
        )
        return True
    confirmation = Confirmation.model_validate_json(dumps(replay["confirmation"]))
    facts = result.facts
    if facts is None or result.freshness is None:
        return False
    observed = Observation(
        source=facts.source,
        source_version=facts.source_version,
        observed_at=facts.observed_at,
        age=facts.age,
        freshness=result.freshness,
    )
    if confirmation.observation != observed:
        raise recovery_store.RecoveryConflict()
    await run_in_threadpool(
        workspaces.confirm_owned,
        owner,
        workspace,
        saved.version,
        confirmation.mode,
        confirmation.age,
        observed.source,
        observed.source_version,
        observed.observed_at,
        observed.freshness,
        recovery_case=correlation,
    )
    return True


@router.post("/{correlation}/retry", dependencies=[Depends(require_same_origin)])
async def retry_exception(
    workspace_id: UUID, correlation: UUID, operator: Operator, response: Response
) -> dict:
    owner = operator.adviser_id
    try:
        with _workspace_errors():
            case = await run_in_threadpool(
                recovery_store.claim, owner, workspace_id, correlation
            )
            if case is not None:
                await _perform_retry(owner, workspace_id, correlation, case)
    except recovery_store.RecoveryConflict:
        raise _conflict() from None
    return await run_in_threadpool(
        get_exception, workspace_id, correlation, operator, response
    )


async def _perform_retry(owner: str, workspace: UUID, correlation: UUID, case: dict):
    try:
        replay = (
            _retry_endowment if case["operation"] == "endowment" else _retry_customer
        )
        if await replay(owner, workspace, correlation, case):
            return
    except (
        recovery_store.RecoveryConflict,
        quote_revisions.EvaluationStale,
        workspaces.WorkspaceStale,
    ):
        await run_in_threadpool(
            recovery_store.finish, owner, workspace, correlation, success=False
        )
        raise recovery_store.RecoveryConflict() from None
    except Exception:
        logger.warning("Recovery retry failed correlation=%s", correlation)
    await run_in_threadpool(
        recovery_store.finish, owner, workspace, correlation, success=False
    )
