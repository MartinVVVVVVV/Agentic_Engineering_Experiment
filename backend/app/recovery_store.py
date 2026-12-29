"""Scope and persist protected synthetic processing recovery evidence."""

from logging import getLogger
from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.workspace_repository import WorkspaceNotFound, WorkspaceUnavailable, _connect

logger = getLogger(__name__)
PUBLIC_FIELDS = (
    "correlation_id",
    "workspace_id",
    "session_id",
    "operation",
    "safe_code",
    "created_at",
    "state",
    "attempts",
)


class RecoveryConflict(Exception):
    """The case cannot transition from its current state."""


def record(
    owner: str,
    workspace: UUID,
    correlation: UUID,
    operation: str,
    code: str,
    *,
    session: UUID | None = None,
    replay: dict | None = None,
    evaluation_ms: int | None = None,
) -> None:
    try:
        with _connect() as conn:
            written = conn.execute(
                """INSERT INTO processing_exception
                       (correlation_id, workspace_id, session_id, operation,
                        safe_code, state, replay, evaluation_ms)
                   SELECT %s, id, %s, %s, %s, %s, %s, %s FROM quote_workspace
                   WHERE id = %s AND owner_adviser_id = %s
                   ON CONFLICT (correlation_id) DO NOTHING""",
                (
                    correlation,
                    session,
                    operation,
                    code,
                    "OPEN" if replay is not None else "MANUAL_REQUIRED",
                    Jsonb(replay) if replay is not None else None,
                    evaluation_ms,
                    workspace,
                    owner,
                ),
            )
            if written.rowcount != 1:
                raise WorkspaceNotFound()
    except (WorkspaceUnavailable, WorkspaceNotFound):
        logger.warning(
            "Recovery evidence unavailable correlation=%s operation=%s",
            correlation,
            operation,
        )


def list_owned(owner: str, workspace: UUID, offset: int) -> list[dict]:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _workspace(cursor, owner, workspace)
        rows = cursor.execute(
            """SELECT correlation_id, workspace_id, session_id, operation, safe_code,
                      created_at, state, attempts
               FROM processing_exception WHERE workspace_id = %s
               ORDER BY created_at DESC, correlation_id DESC LIMIT 21 OFFSET %s""",
            (workspace, offset),
        ).fetchall()
        return rows


def _workspace(cursor, owner: str, workspace: UUID, *, lock: bool = False) -> int:
    row = cursor.execute(
        """SELECT version FROM quote_workspace
           WHERE id = %s AND owner_adviser_id = %s"""
        + (" FOR UPDATE" if lock else ""),
        (workspace, owner),
    ).fetchone()
    if row is None:
        raise WorkspaceNotFound()
    return row["version"]


def _case(cursor, workspace: UUID, correlation: UUID, *, lock: bool = False) -> dict:
    saved = cursor.execute(
        """SELECT *, retry_started_at >
               clock_timestamp() - interval '30 seconds' AS active_retry
           FROM processing_exception WHERE workspace_id = %s AND correlation_id = %s"""
        + (" FOR UPDATE" if lock else ""),
        (workspace, correlation),
    ).fetchone()
    if saved is None:
        raise WorkspaceNotFound()
    return saved


def _event(
    cursor,
    case: UUID,
    owner: str,
    action: str,
    result: UUID | None = None,
    snapshot: UUID | None = None,
):
    cursor.execute(
        """INSERT INTO processing_exception_event
               (correlation_id, actor_adviser_id, action,
                result_revision_id, result_snapshot_id)
           VALUES (%s, %s, %s, %s, %s)""",
        (case, owner, action, result, snapshot),
    )


def _history(cursor, correlation: UUID) -> list[dict]:
    return cursor.execute(
        """SELECT actor_adviser_id, action, happened_at,
                  result_revision_id, result_snapshot_id
           FROM processing_exception_event WHERE correlation_id = %s ORDER BY id""",
        (correlation,),
    ).fetchall()


def detail(owner: str, workspace: UUID, correlation: UUID) -> dict:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _workspace(cursor, owner, workspace)
        saved = _case(cursor, workspace, correlation)
        return {key: saved[key] for key in PUBLIC_FIELDS} | {
            "events": _history(cursor, correlation),
        }


def claim(owner: str, workspace: UUID, correlation: UUID) -> dict | None:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        version = _workspace(cursor, owner, workspace, lock=True)
        saved = _case(cursor, workspace, correlation, lock=True)
        if saved["attempts"]:
            return None
        if saved["state"] != "OPEN" or saved["replay"]["workspace_version"] != version:
            raise RecoveryConflict()
        cursor.execute(
            """UPDATE processing_exception
               SET state = 'RETRYING', attempts = 1,
                   retry_started_at = clock_timestamp()
               WHERE correlation_id = %s""",
            (correlation,),
        )
        _event(cursor, correlation, owner, "RETRY_CLAIMED")
        return saved


def finish(
    owner: str,
    workspace: UUID,
    correlation: UUID,
    *,
    success: bool,
    result: UUID | None = None,
) -> None:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _workspace(cursor, owner, workspace, lock=True)
        saved = _case(cursor, workspace, correlation, lock=True)
        if saved["state"] != "RETRYING":
            raise RecoveryConflict()
        cursor.execute(
            """UPDATE processing_exception SET state = %s, replay = NULL
               WHERE correlation_id = %s""",
            ("RESOLVED" if success else "MANUAL_REQUIRED", correlation),
        )
        _event(
            cursor,
            correlation,
            owner,
            "RETRY_SUCCEEDED" if success else "RETRY_FAILED",
            result,
        )


def resolve(owner: str, workspace: UUID, correlation: UUID) -> None:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _workspace(cursor, owner, workspace, lock=True)
        saved = _case(cursor, workspace, correlation, lock=True)
        if saved["state"] == "RESOLVED":
            return
        if saved["state"] == "RETRYING" and saved["active_retry"]:
            raise RecoveryConflict()
        cursor.execute(
            """UPDATE processing_exception SET state = 'RESOLVED', replay = NULL
               WHERE correlation_id = %s""",
            (correlation,),
        )
        _event(cursor, correlation, owner, "MANUALLY_RESOLVED")


def require_claimed(cursor, workspace: UUID, correlation: UUID) -> None:
    if _case(cursor, workspace, correlation, lock=True)["state"] != "RETRYING":
        raise RecoveryConflict()


def finish_linked(
    cursor,
    correlation: UUID,
    owner: str,
    result: UUID | None = None,
    *,
    snapshot: UUID | None = None,
) -> None:
    cursor.execute(
        """UPDATE processing_exception SET state = 'RESOLVED', replay = NULL
           WHERE correlation_id = %s""",
        (correlation,),
    )
    _event(cursor, correlation, owner, "RETRY_SUCCEEDED", result, snapshot)
