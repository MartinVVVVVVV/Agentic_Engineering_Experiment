"""Controlled selection of human-approved local synthetic life releases."""

import os
import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

import psycopg
from psycopg.rows import class_row, tuple_row
from pydantic import BaseModel, Field, TypeAdapter

from app.life_release import Release, load_release, strict_json

APPROVALS_ENV = "ADVISOR_APPROVED_LIFE_RELEASES"
Operation = Literal["activate", "rollback"]


class ReleaseApproval(
    BaseModel, extra="forbid", strict=True, str_strip_whitespace=True
):
    path: str
    manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    approval_ref: str = Field(min_length=1, max_length=256)
    regression_ref: str = Field(min_length=1, max_length=256)


approvals_schema = TypeAdapter(dict[str, ReleaseApproval])


@dataclass(frozen=True)
class Selection:
    event_id: int
    release_id: str
    manifest_sha256: str


class ReleaseRejected(Exception):
    """The requested package is not usable for activation."""


class RegistryUnavailable(Exception):
    """The release registry could not complete a database operation."""


def approved_release(
    release_id: str, valuation_date: date
) -> tuple[Release, ReleaseApproval]:
    if not re.fullmatch(r"synthetic-[a-z0-9-]{1,64}", release_id):
        raise ReleaseRejected()
    try:
        approvals = approvals_schema.validate_python(
            strict_json(os.getenv(APPROVALS_ENV, ""))
        )
        approval = approvals[release_id]
        path = Path(approval.path)
        if not path.is_absolute():
            raise ReleaseRejected()
        release = load_release(path, expected_manifest_sha256=approval.manifest_sha256)
    except (KeyError, ValueError, RecursionError):
        raise ReleaseRejected() from None
    if (
        release.release_id != release_id
        or not release.start <= valuation_date < release.end
    ):
        raise ReleaseRejected()
    return release, approval


@contextmanager
def _connection() -> Iterator[psycopg.Connection[Selection]]:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RegistryUnavailable()
    try:
        with psycopg.connect(
            url, connect_timeout=2, row_factory=class_row(Selection)
        ) as conn:
            yield conn
    except psycopg.Error:
        raise RegistryUnavailable() from None


def selected_release(valuation_date: date) -> Release | None:
    try:
        with _connection() as conn:
            selection = conn.execute(
                """SELECT event.id AS event_id, event.release_id, event.manifest_sha256
                   FROM life_release_selection AS slot
                   JOIN life_release_event AS event ON event.id = slot.active_event_id
                   WHERE slot.id = 1"""
            ).fetchone()
        if selection is None:
            return None
        release, _ = approved_release(selection.release_id, valuation_date)
        return release if release.digest == selection.manifest_sha256 else None
    except (RegistryUnavailable, ReleaseRejected):
        return None


def select(
    actor: str, release_id: str, operation: Operation, valuation_date: date
) -> Selection:
    release, approval = approved_release(release_id, valuation_date)
    with _connection() as conn:
        with conn.cursor(row_factory=tuple_row) as cursor:
            slot = cursor.execute(
                "SELECT active_event_id FROM life_release_selection "
                "WHERE id = 1 FOR UPDATE"
            ).fetchone()
        if slot is None:
            raise RegistryUnavailable()
        previous_event_id = slot[0]
        previous = conn.execute(
            "SELECT id AS event_id, release_id, manifest_sha256 "
            "FROM life_release_event WHERE id = %s",
            (previous_event_id,),
        ).fetchone()
        if (
            previous
            and previous.release_id == release_id
            and previous.manifest_sha256 == release.digest
        ):
            return previous
        if operation == "rollback":
            with conn.cursor(row_factory=tuple_row) as cursor:
                prior = cursor.execute(
                    """SELECT 1 FROM life_release_event
                       WHERE release_id = %s AND manifest_sha256 = %s LIMIT 1""",
                    (release_id, release.digest),
                ).fetchone()
            if prior is None:
                raise ReleaseRejected()
        selected = conn.execute(
            """INSERT INTO life_release_event (
                   release_id, manifest_sha256, operation, actor_id,
                   approval_ref, regression_ref, previous_event_id
               ) VALUES (%s, %s, %s, %s, %s, %s, %s)
               RETURNING id AS event_id, release_id, manifest_sha256""",
            (
                release_id,
                release.digest,
                operation,
                actor,
                approval.approval_ref,
                approval.regression_ref,
                previous_event_id,
            ),
        ).fetchone()
        if selected is None:
            raise RegistryUnavailable()
        conn.execute(
            "UPDATE life_release_selection SET active_event_id = %s WHERE id = 1",
            (selected.event_id,),
        )
        return selected
