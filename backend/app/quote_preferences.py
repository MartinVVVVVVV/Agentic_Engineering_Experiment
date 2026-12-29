"""Atomic quote preference recording and authorised handoff reads."""

from datetime import date
from uuid import UUID, uuid4

from psycopg.rows import dict_row

from app import life_api
from app.life_eligibility import Status
from app.quote_revisions import _scope
from app.workspace_repository import WorkspaceNotFound, _connect


class PreferenceConflict(Exception):
    """The candidate or the request is no longer current and valid."""


_EVENT_FIELDS = (
    "reference, revision_id, actor_adviser_id, selected_at, request_id, "
    "expected_preference"
)


def _latest(cursor, session: UUID) -> dict | None:
    return cursor.execute(
        f"""SELECT {_EVENT_FIELDS} FROM quote_preference
            WHERE session_id = %s ORDER BY event_order DESC LIMIT 1""",
        (session,),
    ).fetchone()


def _eligible(
    cursor, session: UUID, revision: UUID, snapshot_version: int, today: date
) -> bool:
    # A later partial evaluation changes the context only when it supplied a
    # different answer. An empty question request has no confirmed product facts.
    candidate = cursor.execute(
        """SELECT candidate.snapshot_version,
                  candidate.outcome ->> 'status' AS status,
                  candidate.outcome -> 'quote' ->> 'valid_until_exclusive' AS expiry,
                  NOT EXISTS (
                      SELECT 1 FROM quote_revision AS later
                      WHERE later.session_id = candidate.session_id
                        AND (later.created_at, later.id)
                          > (candidate.created_at, candidate.id)
                        AND NOT (candidate.facts @> later.facts)
                  ) AS inputs_current
           FROM quote_revision AS candidate
           WHERE candidate.session_id = %s AND candidate.id = %s""",
        (session, revision),
    ).fetchone()
    if candidate is None:
        raise WorkspaceNotFound()
    return (
        candidate["status"] == Status.QUOTED
        and candidate["snapshot_version"] == snapshot_version
        and candidate["inputs_current"]
        and candidate["expiry"] is not None
        and today.isoformat() < candidate["expiry"]
    )


def _view(event: dict | None, valid: bool, today: date) -> dict:
    current = None
    if event and valid:
        current = {
            key: event[key]
            for key in ("reference", "revision_id", "actor_adviser_id", "selected_at")
        }
    return {
        "version": event["request_id"] if event else None,
        "current": current,
        "valuation_date": today,
    }


def read(owner: str, workspace: UUID, session: UUID) -> dict:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _, snapshot = _scope(cursor, owner, workspace, session, lock=True)
        today = life_api.utc_valuation_date()
        event = _latest(cursor, session)
        valid = event is not None and _eligible(
            cursor, session, event["revision_id"], snapshot["workspace_version"], today
        )
        return _view(event, valid, today)


def select(
    owner: str,
    workspace: UUID,
    session: UUID,
    revision: UUID,
    request_id: UUID,
    expected_preference: UUID | None,
) -> dict:
    with _connect() as conn, conn.cursor(row_factory=dict_row) as cursor:
        _, snapshot = _scope(cursor, owner, workspace, session, lock=True)
        today = life_api.utc_valuation_date()
        if not _eligible(
            cursor, session, revision, snapshot["workspace_version"], today
        ):
            raise PreferenceConflict()
        latest = _latest(cursor, session)
        replay = cursor.execute(
            f"""SELECT {_EVENT_FIELDS} FROM quote_preference
                WHERE session_id = %s AND request_id = %s""",
            (session, request_id),
        ).fetchone()
        if replay:
            if (
                replay != latest
                or replay["revision_id"] != revision
                or replay["expected_preference"] != expected_preference
            ):
                raise PreferenceConflict()
            return _view(replay, True, today)
        if expected_preference != (latest["request_id"] if latest else None):
            raise PreferenceConflict()
        if latest and latest["revision_id"] == revision:
            return _view(latest, True, today)

        recorded = cursor.execute(
            f"""INSERT INTO quote_preference
                   (reference, session_id, revision_id, actor_adviser_id,
                    request_id, expected_preference)
               VALUES (%s, %s, %s, %s, %s, %s)
               RETURNING {_EVENT_FIELDS}""",
            (uuid4(), session, revision, owner, request_id, expected_preference),
        ).fetchone()
        return _view(recorded, True, today)
