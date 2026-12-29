"""Owned, append-only quote evaluation and replay in PostgreSQL."""

from hashlib import sha256
from http import HTTPStatus
from json import dumps, loads
from uuid import UUID, uuid4

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from starlette.responses import JSONResponse

from app import life_api
from app.life_eligibility import Status
from app.workspace_repository import WorkspaceNotFound, _connect


class EvaluationStale(Exception):
    """The request no longer matches the trusted evaluation context."""


def _scope(cursor, owner: str, workspace: UUID, session: UUID, *, lock=False):
    sql = """SELECT session.product_id, session.snapshot_version
             FROM quote_product_session AS session
             JOIN quote_workspace AS workspace ON workspace.id = session.workspace_id
             WHERE session.id = %s AND workspace.id = %s
               AND workspace.owner_adviser_id = %s"""
    owned = cursor.execute(
        sql + (" FOR UPDATE OF workspace" if lock else ""), (session, workspace, owner)
    ).fetchone()
    if owned is None:
        raise WorkspaceNotFound()
    snapshot = cursor.execute(
        """SELECT id, workspace_version FROM confirmed_fact_snapshot
           WHERE workspace_id = %s ORDER BY workspace_version DESC LIMIT 1""",
        (workspace,),
    ).fetchone()
    return owned, snapshot


def history(owner: str, workspace: UUID, session: UUID, offset: int) -> dict:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _, snapshot = _scope(cursor, owner, workspace, session)
        revisions = cursor.execute(
            """SELECT revision.id, snapshot.id AS snapshot_id, revision.created_at,
                      revision.facts, revision.outcome
               FROM quote_revision AS revision
               JOIN confirmed_fact_snapshot AS snapshot
                 ON snapshot.workspace_id = revision.workspace_id
                AND snapshot.workspace_version = revision.snapshot_version
               WHERE revision.session_id = %s
               ORDER BY revision.created_at DESC, revision.id DESC
               LIMIT 21 OFFSET %s""",
            (session, offset),
        ).fetchall()
        return {
            "current_snapshot_id": snapshot["id"],
            "revisions": revisions[:20],
            "next_offset": offset + 20 if len(revisions) > 20 else None,
        }


def _facts_text(facts: dict) -> str:
    return dumps(facts, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _evaluation_failed(correlation: str) -> JSONResponse:
    return life_api._error(
        HTTPStatus.INTERNAL_SERVER_ERROR,
        Status.TECHNICAL_ERROR,
        "EVALUATION_FAILED",
        correlation,
    )


def evaluate(
    owner: str,
    workspace: UUID,
    session: UUID,
    facts: dict,
    snapshot_id: UUID | None,
    request_id: UUID | None,
    correlation: str,
) -> JSONResponse:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        owned, snapshot = _scope(cursor, owner, workspace, session, lock=True)
        if snapshot_id is None:
            current = owned["snapshot_version"] == snapshot["workspace_version"]
        else:
            current = snapshot_id == snapshot["id"]
        if not current:
            raise EvaluationStale()

        try:
            incoming = _facts_text(facts)
        except (ValueError, RecursionError):
            return life_api._error(
                HTTPStatus.UNPROCESSABLE_CONTENT,
                Status.INVALID_REQUEST,
                "INVALID_FACTS_SHAPE",
                correlation,
            )
        try:
            context = life_api.evaluation_context()
            provenance = context.provenance()
        except Exception:
            return _evaluation_failed(correlation)

        # AE-15 clients supply no explicit key. Scope their implicit key to
        # the same normalized product inputs and trusted pricing context.
        request_key = (
            str(request_id)
            if request_id is not None
            else sha256(
                dumps([incoming, provenance], sort_keys=True).encode()
            ).hexdigest()
        )
        previous = cursor.execute(
            """SELECT facts, outcome, snapshot_version FROM quote_revision
               WHERE session_id = %s AND request_key = %s""",
            (session, request_key),
        ).fetchone()
        if previous:
            outcome = previous["outcome"]
            quote = outcome.get("quote")
            if (
                _facts_text(previous["facts"]) != incoming
                or previous["snapshot_version"] != snapshot["workspace_version"]
                or outcome["provenance"] != provenance
                or (
                    quote
                    and quote["valid_until_exclusive"]
                    <= context.valuation_date.isoformat()
                )
            ):
                raise EvaluationStale()
            return life_api._response(HTTPStatus.OK, outcome, correlation)
        try:
            response = life_api.evaluate_in_context(
                {
                    "schema_version": "1.0",
                    "product_id": owned["product_id"],
                    "facts": facts,
                },
                correlation,
                context,
            )
        except Exception:
            return _evaluation_failed(correlation)

        if response.status_code == HTTPStatus.OK and provenance:
            cursor.execute(
                """INSERT INTO quote_revision
                   (id, session_id, workspace_id, snapshot_version,
                    request_key, facts, outcome)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    uuid4(),
                    session,
                    workspace,
                    snapshot["workspace_version"],
                    request_key,
                    Jsonb(facts),
                    Jsonb(loads(response.body)),
                ),
            )
        return response
