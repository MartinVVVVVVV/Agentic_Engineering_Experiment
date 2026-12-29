"""Owned, append-only quote evaluation and replay in PostgreSQL."""

from dataclasses import dataclass
from hashlib import sha256
from http import HTTPStatus
from json import dumps, loads
from time import monotonic
from uuid import UUID, uuid4

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from starlette.responses import JSONResponse

from app import life_api, recovery_store
from app.endowment_contract import PRODUCT as ENDOWMENT_PRODUCT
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
        """SELECT id, workspace_version, confirmed_age FROM confirmed_fact_snapshot
           WHERE workspace_id = %s ORDER BY workspace_version DESC LIMIT 1""",
        (workspace,),
    ).fetchone()
    return owned, snapshot


def history(owner: str, workspace: UUID, session: UUID, offset: int) -> dict:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        owned, snapshot = _scope(cursor, owner, workspace, session)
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
            "product_id": owned["product_id"],
            "current_snapshot_id": snapshot["id"],
            "revisions": revisions[:20],
            "next_offset": offset + 20 if len(revisions) > 20 else None,
        }


def _facts_text(facts: dict) -> str:
    return dumps(facts, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _saved_attempt(cursor, session: UUID, request_key: str) -> dict | None:
    return cursor.execute(
        """SELECT facts, outcome, snapshot_version FROM quote_revision
           WHERE session_id = %s AND request_key = %s""",
        (session, request_key),
    ).fetchone()


def _insert_revision(
    cursor,
    session: UUID,
    workspace: UUID,
    version: int,
    request_key: str,
    facts: dict,
    outcome: dict,
    evaluation_ms: int | None,
) -> None:
    cursor.execute(
        """INSERT INTO quote_revision
               (id, session_id, workspace_id, snapshot_version,
                request_key, facts, outcome, evaluation_ms)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            uuid4(),
            session,
            workspace,
            version,
            request_key,
            Jsonb(facts),
            Jsonb(outcome),
            evaluation_ms,
        ),
    )


ENDOWMENT_PROVENANCE = {"source": ENDOWMENT_PRODUCT, "schema_version": "1.0"}


@dataclass(frozen=True)
class EndowmentAttempt:
    facts: dict
    snapshot_version: int
    last_revision: UUID | None
    replay: dict | None


def _last_revision(cursor, session: UUID) -> UUID | None:
    row = cursor.execute(
        """SELECT id FROM quote_revision WHERE session_id = %s
           ORDER BY created_at DESC, id DESC LIMIT 1""",
        (session,),
    ).fetchone()
    return row["id"] if row else None


def _endowment_replay(
    cursor, session: UUID, request_key: str, facts: dict, version: int
):
    previous = _saved_attempt(cursor, session, request_key)
    if previous is None:
        return None
    outcome = previous["outcome"]
    quote = outcome.get("quote")
    if (
        _facts_text(previous["facts"]) != _facts_text(facts)
        or previous["snapshot_version"] != version
        or outcome.get("provenance") != ENDOWMENT_PROVENANCE
        or (
            quote
            and quote["valid_until_exclusive"]
            <= life_api.utc_valuation_date().isoformat()
        )
    ):
        raise EvaluationStale()
    return {key: value for key, value in outcome.items() if key != "provenance"}


def prepare_endowment(
    owner: str,
    workspace: UUID,
    session: UUID,
    snapshot_id: UUID,
    request_id: UUID,
    answers: dict,
) -> EndowmentAttempt:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _, snapshot = _scope(cursor, owner, workspace, session, lock=True)
        if snapshot["id"] != snapshot_id:
            raise EvaluationStale()
        facts = dict(answers)
        if snapshot["confirmed_age"] is not None:
            facts["confirmed_age"] = snapshot["confirmed_age"]
        version = snapshot["workspace_version"]
        return EndowmentAttempt(
            facts,
            version,
            _last_revision(cursor, session),
            _endowment_replay(cursor, session, str(request_id), facts, version),
        )


def save_endowment(
    owner: str,
    workspace: UUID,
    session: UUID,
    request_id: UUID,
    attempt: EndowmentAttempt,
    outcome: dict,
    *,
    recovery_case: UUID | None = None,
    started_at: float | None = None,
) -> dict:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _, snapshot = _scope(cursor, owner, workspace, session, lock=True)
        if snapshot["workspace_version"] != attempt.snapshot_version:
            raise EvaluationStale()
        key = str(request_id)
        previous = _endowment_replay(
            cursor, session, key, attempt.facts, attempt.snapshot_version
        )
        if recovery_case is not None:
            recovery_store.require_claimed(cursor, workspace, recovery_case)
        if previous is not None:
            if recovery_case is not None:
                recovery_store.finish_linked(
                    cursor, recovery_case, owner, _revision_id(cursor, session, key)
                )
            return previous
        if _last_revision(cursor, session) != attempt.last_revision:
            raise EvaluationStale()
        _insert_revision(
            cursor,
            session,
            workspace,
            attempt.snapshot_version,
            key,
            attempt.facts,
            {**outcome, "provenance": ENDOWMENT_PROVENANCE},
            round((monotonic() - started_at) * 1000)
            if started_at is not None
            else None,
        )
        if recovery_case is not None:
            recovery_store.finish_linked(
                cursor, recovery_case, owner, _revision_id(cursor, session, key)
            )
        return outcome


def _revision_id(cursor, session: UUID, key: str) -> UUID:
    return cursor.execute(
        "SELECT id FROM quote_revision WHERE session_id = %s AND request_key = %s",
        (session, key),
    ).fetchone()["id"]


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
    started_at = monotonic()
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
        previous = _saved_attempt(cursor, session, request_key)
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
            _insert_revision(
                cursor,
                session,
                workspace,
                snapshot["workspace_version"],
                request_key,
                facts,
                loads(response.body),
                round((monotonic() - started_at) * 1000),
            )
        return response
