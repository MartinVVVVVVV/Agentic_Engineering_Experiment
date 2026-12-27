"""PostgreSQL persistence for adviser-owned synthetic workspace drafts."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import class_row


@dataclass(frozen=True)
class Workspace:
    id: UUID
    status: str
    draft_age: int | None
    version: int


class WorkspaceUnavailable(Exception):
    """The workspace store cannot complete the operation."""


class WorkspaceNotFound(Exception):
    """No workspace matches the authorised owner's scope."""


class WorkspaceStale(Exception):
    """The workspace changed after this draft was opened."""


@contextmanager
def _connect() -> Iterator[psycopg.Connection[Workspace]]:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise WorkspaceUnavailable()
    try:
        with psycopg.connect(
            url, connect_timeout=2, row_factory=class_row(Workspace)
        ) as conn:
            yield conn
    except psycopg.Error:
        raise WorkspaceUnavailable() from None


def create(owner: str) -> Workspace:
    with _connect() as conn:
        workspace = conn.execute(
            """INSERT INTO quote_workspace (id, owner_adviser_id) VALUES (%s, %s)
               RETURNING id, status, draft_age, version""",
            (uuid4(), owner),
        ).fetchone()
        if workspace is None:
            raise WorkspaceUnavailable()
        return workspace


def list_owned(owner: str, offset: int, limit: int) -> list[Workspace]:
    with _connect() as conn:
        return conn.execute(
            """SELECT id, status, draft_age, version FROM quote_workspace
               WHERE owner_adviser_id = %s ORDER BY created_at DESC, id DESC
               LIMIT %s OFFSET %s""",
            (owner, limit, offset),
        ).fetchall()


def get_owned(owner: str, workspace_id: UUID) -> Workspace:
    with _connect() as conn:
        workspace = conn.execute(
            """SELECT id, status, draft_age, version FROM quote_workspace
               WHERE id = %s AND owner_adviser_id = %s""",
            (workspace_id, owner),
        ).fetchone()
        if workspace is None:
            raise WorkspaceNotFound()
        return workspace


def save_owned(
    owner: str, workspace_id: UUID, version: int, age: int | None
) -> Workspace:
    with _connect() as conn:
        workspace = conn.execute(
            """UPDATE quote_workspace SET draft_age = %s, version = version + 1
               WHERE id = %s AND owner_adviser_id = %s AND version = %s
               RETURNING id, status, draft_age, version""",
            (age, workspace_id, owner, version),
        ).fetchone()
        if workspace is not None:
            return workspace
        owned = conn.execute(
            """SELECT id, status, draft_age, version FROM quote_workspace
               WHERE id = %s AND owner_adviser_id = %s""",
            (workspace_id, owner),
        ).fetchone()
        if owned is None:
            raise WorkspaceNotFound()
        raise WorkspaceStale()
