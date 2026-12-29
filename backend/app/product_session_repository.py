"""PostgreSQL persistence for workspace-scoped product sessions."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from psycopg.rows import class_row, tuple_row

from app.workspace_repository import WorkspaceNotFound, WorkspaceUnavailable, _connect


class ConfirmationRequired(Exception):
    """The owned workspace has no confirmed fact snapshot."""


@dataclass(frozen=True)
class ProductSession:
    id: UUID
    snapshot_id: UUID
    product_id: str


def start_owned(owner: str, workspace: UUID, product: str) -> ProductSession:
    with _connect() as conn, conn.cursor(row_factory=tuple_row) as cursor:
        current = cursor.execute(
            """SELECT snapshot.id, snapshot.workspace_version
               FROM quote_workspace AS workspace
               LEFT JOIN LATERAL (
                   SELECT id, workspace_version FROM confirmed_fact_snapshot
                   WHERE workspace_id = workspace.id
                   ORDER BY workspace_version DESC LIMIT 1
               ) AS snapshot ON TRUE
               WHERE workspace.id = %s AND workspace.owner_adviser_id = %s""",
            (workspace, owner),
        ).fetchone()
        if current is None:
            raise WorkspaceNotFound()
        snapshot, version = current
        if snapshot is None:
            raise ConfirmationRequired()
        cursor.execute(
            """INSERT INTO quote_product_session
                   (id, workspace_id, snapshot_version, product_id)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (workspace_id, snapshot_version, product_id)
               DO UPDATE SET last_activity_at = clock_timestamp()""",
            (uuid4(), workspace, version, product),
        )
        saved = cursor.execute(
            """SELECT id FROM quote_product_session
               WHERE workspace_id = %s AND snapshot_version = %s AND product_id = %s""",
            (workspace, version, product),
        ).fetchone()
        if saved is None:
            raise WorkspaceUnavailable()
        return ProductSession(saved[0], snapshot, product)


def get_owned(owner: str, workspace: UUID, session_id: UUID) -> ProductSession:
    with (
        _connect() as conn,
        conn.cursor(row_factory=class_row(ProductSession)) as cursor,
    ):
        found = cursor.execute(
            """SELECT session.id, snapshot.id AS snapshot_id, session.product_id
               FROM quote_product_session AS session
               JOIN quote_workspace AS workspace ON workspace.id = session.workspace_id
               JOIN confirmed_fact_snapshot AS snapshot
                 ON snapshot.workspace_id = session.workspace_id
                AND snapshot.workspace_version = session.snapshot_version
               WHERE session.id = %s AND workspace.id = %s
                 AND workspace.owner_adviser_id = %s""",
            (session_id, workspace, owner),
        ).fetchone()
        if found is None:
            raise WorkspaceNotFound()
        return found


def list_owned(
    owner: str, workspace: UUID, offset: int, product: str | None = None
) -> list[ProductSession]:
    with (
        _connect() as conn,
        conn.cursor(row_factory=class_row(ProductSession)) as cursor,
    ):
        return cursor.execute(
            """SELECT session.id, snapshot.id AS snapshot_id, session.product_id
               FROM quote_product_session AS session
               JOIN quote_workspace AS workspace ON workspace.id = session.workspace_id
               JOIN confirmed_fact_snapshot AS snapshot
                 ON snapshot.workspace_id = session.workspace_id
                AND snapshot.workspace_version = session.snapshot_version
               WHERE workspace.id = %s AND workspace.owner_adviser_id = %s
                 AND (%s::text IS NULL OR session.product_id = %s)
               ORDER BY session.snapshot_version DESC, session.id DESC
               LIMIT 21 OFFSET %s""",
            (workspace, owner, product, product, offset),
        ).fetchall()
