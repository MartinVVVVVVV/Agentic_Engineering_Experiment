import hashlib
import json
import shutil
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import psycopg
import pytest
from pytest_bdd import given, scenarios, then, when
from test_foundation import POSTGRES_IMAGE, pin_cleanup_image  # noqa: F401
from testcontainers.community.postgres import PostgresContainer

from app.life_release_control import ReleaseRejected, select, selected_release

scenarios("../features/life_release_control.feature")

AS_OF = date(2026, 12, 24)
FIRST = "synthetic-2026-v1"
SECOND = "synthetic-2026-v2"
OPERATOR = "fixture-release-operator"


@pytest.fixture
def registry_database(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    migration = (
        Path(__file__).resolve().parents[2]
        / "migrations/002_create_life_release_registry.sql"
    )
    with PostgresContainer(POSTGRES_IMAGE, driver=None) as postgres:
        url = postgres.get_connection_url()
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(migration.read_text())
        monkeypatch.setenv("DATABASE_URL", url)
        yield url


@given("an authorised operator has two reviewed effective releases")
def approved_packages(registry_database, release_directory: Path, monkeypatch) -> None:
    second = release_directory.with_name(SECOND)
    shutil.copytree(release_directory, second)
    second_manifest = second / "manifest.json"
    manifest = json.loads(second_manifest.read_text())
    manifest["release_id"] = SECOND
    second_manifest.write_text(json.dumps(manifest))
    entries = {
        path.name: {
            "path": str(path),
            "manifest_sha256": hashlib.sha256(
                (path / "manifest.json").read_bytes()
            ).hexdigest(),
            "approval_ref": f"synthetic-approval/{path.name}",
            "regression_ref": f"synthetic-regression/{path.name}",
        }
        for path in (release_directory, second)
    }
    monkeypatch.setenv("ADVISOR_APPROVED_LIFE_RELEASES", json.dumps(entries))


def events(url: str) -> list[tuple]:
    with psycopg.connect(url) as conn:
        return conn.execute(
            "SELECT release_id, operation, actor_id, approval_ref, regression_ref, "
            "previous_event_id FROM life_release_event ORDER BY id"
        ).fetchall()


@when("the operator activates an approved release")
def activate() -> None:
    assert selected_release(AS_OF) is None
    first = select(OPERATOR, FIRST, "activate", AS_OF)
    assert select(OPERATOR, FIRST, "activate", AS_OF) == first


@then("it becomes the single active release and the operation is audited")
def check_initial_selection(registry_database: str) -> None:
    assert selected_release(AS_OF).release_id == FIRST
    assert events(registry_database) == [
        (
            FIRST,
            "activate",
            OPERATOR,
            f"synthetic-approval/{FIRST}",
            f"synthetic-regression/{FIRST}",
            None,
        )
    ]


@when("the operator requests an unapproved release after activating a valid one")
def attempt_invalid_activation() -> None:
    select(OPERATOR, FIRST, "activate", AS_OF)
    with pytest.raises(ReleaseRejected):
        select(OPERATOR, "synthetic-unapproved", "activate", AS_OF)
    with pytest.raises(ReleaseRejected):
        select(OPERATOR, SECOND, "rollback", AS_OF)


@then("the previous active release remains selected")
def check_unchanged(registry_database: str) -> None:
    assert selected_release(AS_OF).release_id == FIRST
    assert len(events(registry_database)) == 1


@when("the operator activates both releases in turn and rolls back")
def activate_and_rollback() -> None:
    select(OPERATOR, FIRST, "activate", AS_OF)
    select(OPERATOR, SECOND, "activate", AS_OF)
    assert selected_release(AS_OF).release_id == SECOND
    select(OPERATOR, FIRST, "rollback", AS_OF)


@then("the previous release becomes active and all three audit records are retained")
def check_rollback(registry_database: str) -> None:
    assert selected_release(AS_OF).release_id == FIRST
    history = events(registry_database)
    assert [(row[0], row[1], row[-1]) for row in history] == [
        (FIRST, "activate", None),
        (SECOND, "activate", 1),
        (FIRST, "rollback", 2),
    ]
