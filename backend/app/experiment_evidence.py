"""Protected audit projections and scoped synthetic experiment measurements."""

import os
from decimal import Decimal
from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from psycopg.rows import dict_row
from pydantic import BaseModel, Field, TypeAdapter

from app.adviser_access import NO_STORE, Adviser, require_same_origin
from app.life_release import strict_json
from app.workspace_repository import WorkspaceNotFound, _connect
from app.workspaces import CurrentAdviser, _workspace_errors

router = APIRouter(prefix="/api/v1/experiment", tags=["experiment evidence"])
_grants = TypeAdapter(list[str])


def require_reviewer(adviser: CurrentAdviser) -> Adviser:
    try:
        grants = _grants.validate_python(
            strict_json(os.getenv("ADVISOR_EXPERIMENT_REVIEWERS", "[]")), strict=True
        )
    except (ValueError, RecursionError):
        grants = []
    if adviser.adviser_id not in grants:
        raise HTTPException(
            HTTPStatus.FORBIDDEN, "Experiment evidence denied", NO_STORE
        )
    return adviser


Reviewer = Annotated[Adviser, Depends(require_reviewer)]


class SupportTouch(BaseModel, extra="forbid"):
    request_id: UUID
    elapsed_minutes: Decimal = Field(
        ge=0, allow_inf_nan=False, max_digits=12, decimal_places=6
    )


def record_customer_lookup(owner: str, workspace: UUID, correlation: UUID) -> None:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cur:
        result = cur.execute(
            """INSERT INTO customer_lookup_audit
                   (workspace_id, actor_adviser_id, correlation_id)
               SELECT id, owner_adviser_id, %s FROM quote_workspace
               WHERE id = %s AND owner_adviser_id = %s
               ON CONFLICT (correlation_id) DO NOTHING""",
            (correlation, workspace, owner),
        )
        if result.rowcount == 0:
            existing = cur.execute(
                """SELECT 1 FROM customer_lookup_audit
                   WHERE correlation_id = %s AND workspace_id = %s
                     AND actor_adviser_id = %s""",
                (correlation, workspace, owner),
            ).fetchone()
            if existing is None:
                raise WorkspaceNotFound()


@router.get("/audit")
def audit(
    reviewer: Reviewer,
    response: Response,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> dict:
    owner = reviewer.adviser_id
    with (
        _workspace_errors(),
        _connect() as conn,
        conn.cursor(row_factory=dict_row) as cur,
    ):
        events = cur.execute(
            """WITH owned AS (
                   SELECT id, owner_adviser_id AS actor FROM quote_workspace
                   WHERE owner_adviser_id = %s
               ), events AS (
                   SELECT lookup.actor_adviser_id AS actor, 'customer_lookup' AS action,
                          owned.id::text AS scope, lookup.occurred_at,
                          lookup.correlation_id::text AS reference
                   FROM customer_lookup_audit AS lookup
                   JOIN owned ON owned.id = lookup.workspace_id
                   UNION ALL
                   SELECT owned.actor, 'customer_lookup_failure', owned.id::text,
                          failure.created_at, failure.correlation_id::text
                   FROM processing_exception AS failure
                   JOIN owned ON owned.id = failure.workspace_id
                   WHERE failure.operation IN (
                       'customer_lookup', 'customer_confirmation'
                   )
                   UNION ALL
                   SELECT owned.actor, 'quote_revision', owned.id::text,
                          revision.created_at, revision.id::text
                   FROM quote_revision AS revision
                   JOIN owned ON owned.id = revision.workspace_id
                   UNION ALL
                   SELECT preference.actor_adviser_id, 'quote_preference',
                          owned.id::text, preference.selected_at,
                          preference.reference::text
                   FROM quote_preference AS preference
                   JOIN quote_product_session AS session
                     ON session.id = preference.session_id
                   JOIN owned ON owned.id = session.workspace_id
                   UNION ALL
                   SELECT replay.actor_adviser_id, lower(replay.action), owned.id::text,
                          replay.happened_at, replay.correlation_id::text
                   FROM processing_exception_event AS replay
                   JOIN processing_exception AS failure USING (correlation_id)
                   JOIN owned ON owned.id = failure.workspace_id
                   UNION ALL
                   SELECT actor_id, 'pricing_' || operation, 'life_pricing',
                          occurred_at, id::text
                   FROM life_release_event WHERE actor_id = %s
               )
               SELECT actor, action, scope, occurred_at, reference FROM events
               ORDER BY occurred_at DESC, action, scope, reference
               LIMIT 21 OFFSET %s""",
            (owner, owner, offset),
        ).fetchall()
    response.headers.update(NO_STORE)
    return {
        "events": events[:20],
        "next_offset": offset + 20 if len(events) > 20 else None,
    }


@router.get("/measures")
def measures(reviewer: Reviewer, response: Response) -> dict:
    owner = reviewer.adviser_id
    with (
        _workspace_errors(),
        _connect() as conn,
        conn.cursor(row_factory=dict_row) as cur,
    ):
        rows = cur.execute(
            """WITH sessions AS (
                   SELECT session.id, session.last_activity_at
                   FROM quote_product_session AS session
                   JOIN quote_workspace AS workspace
                     ON workspace.id = session.workspace_id
                   WHERE workspace.owner_adviser_id = %s
               ), results AS (
                   SELECT session_id, outcome ->> 'status' AS outcome,
                          created_at, evaluation_ms
                   FROM quote_revision JOIN sessions ON sessions.id = session_id
                   UNION ALL
                   SELECT session_id, 'TECHNICAL_ERROR', created_at, evaluation_ms
                   FROM processing_exception JOIN sessions ON sessions.id = session_id
               ), activity AS (
                   SELECT session_id, max(created_at) AS latest,
                          bool_or(outcome <> 'INFORMATION_REQUIRED') AS complete
                   FROM results GROUP BY session_id
               ), summary AS (
                   SELECT outcome, count(*) AS total, count(evaluation_ms) AS samples,
                          avg(evaluation_ms)::float8 AS mean
                   FROM results GROUP BY outcome
                   UNION ALL
                   SELECT 'ABANDONED', count(*), 0, NULL FROM sessions
                   LEFT JOIN activity ON sessions.id = activity.session_id
                   WHERE NOT coalesce(activity.complete, false)
                     AND greatest(last_activity_at, activity.latest)
                         <= statement_timestamp() - INTERVAL '30 minutes'
               )
               SELECT outcome, total, samples, mean FROM summary""",
            (owner,),
        ).fetchall()
        support = cur.execute(
            """SELECT count(*) AS touches,
                      coalesce(sum(elapsed_minutes), 0)::float8 AS elapsed_minutes
               FROM experiment_support_touch WHERE adviser_id = %s""",
            (owner,),
        ).fetchone()
    stats = {row["outcome"]: row for row in rows}
    outcomes = {
        "quoted": "QUOTED",
        "referred": "REFERRAL_REQUIRED",
        "technical_failure": "TECHNICAL_ERROR",
        "abandoned": "ABANDONED",
    }
    response.headers.update(NO_STORE)
    return {
        "outcomes": {
            label: stats.get(code, {}).get("total", 0)
            for label, code in outcomes.items()
        },
        "evaluation_latency_ms": {
            label: {
                "samples": stats.get(code, {}).get("samples", 0),
                "mean": stats.get(code, {}).get("mean"),
            }
            for label, code in outcomes.items()
            if code != "ABANDONED"
        },
        "support": support,
    }


async def _support_input(request: Request) -> SupportTouch:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 1024:
            raise HTTPException(413, "Support request too large", NO_STORE)
        body.extend(chunk)
    try:
        return SupportTouch.model_validate(strict_json(bytes(body)))
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid support request", NO_STORE) from None


@router.post(
    "/support",
    status_code=HTTPStatus.NO_CONTENT,
    dependencies=[Depends(require_same_origin)],
)
def record_support(
    reviewer: Reviewer, touch: Annotated[SupportTouch, Depends(_support_input)]
) -> Response:
    with (
        _workspace_errors(),
        _connect() as conn,
        conn.cursor(row_factory=dict_row) as cur,
    ):
        saved = cur.execute(
            """INSERT INTO experiment_support_touch
                   (adviser_id, request_id, elapsed_minutes)
               VALUES (%s, %s, %s) ON CONFLICT (adviser_id, request_id) DO NOTHING""",
            (reviewer.adviser_id, touch.request_id, touch.elapsed_minutes),
        )
        if saved.rowcount == 0:
            previous = cur.execute(
                """SELECT elapsed_minutes FROM experiment_support_touch
                   WHERE adviser_id = %s AND request_id = %s""",
                (reviewer.adviser_id, touch.request_id),
            ).fetchone()
            if previous is None or previous["elapsed_minutes"] != touch.elapsed_minutes:
                raise HTTPException(
                    HTTPStatus.CONFLICT, "Support request changed", NO_STORE
                )
    return Response(status_code=HTTPStatus.NO_CONTENT, headers=NO_STORE)
