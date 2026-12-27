import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from app.life_release_control import ReleaseRejected, approved_release

RELEASE = "synthetic-2026-v1"
AS_OF = date(2026, 12, 24)


@pytest.fixture
def trusted_package(monkeypatch, release_directory: Path) -> dict:
    package = {
        "path": str(release_directory),
        "manifest_sha256": hashlib.sha256(
            (release_directory / "manifest.json").read_bytes()
        ).hexdigest(),
        "approval_ref": "synthetic-human-approval-fixture",
        "regression_ref": "synthetic-regression-evidence-fixture",
    }
    monkeypatch.setenv("ADVISOR_APPROVED_LIFE_RELEASES", json.dumps({RELEASE: package}))
    return package


def test_effective_approved_package_is_pinned(trusted_package) -> None:
    release, approval = approved_release(RELEASE, AS_OF)
    assert release.release_id == RELEASE
    assert release.digest == trusted_package["manifest_sha256"]
    assert approval.approval_ref == trusted_package["approval_ref"]


@pytest.mark.parametrize(
    "identifier,valuation",
    [
        ("synthetic-unapproved", AS_OF),
        (RELEASE, date(2025, 12, 31)),
        (RELEASE, date(2028, 1, 1)),
        ("../unknown", AS_OF),
    ],
)
def test_exclude_unapproved_or_ineffective_release(
    trusted_package, identifier, valuation
) -> None:
    with pytest.raises(ReleaseRejected):
        approved_release(identifier, valuation)


def test_reject_tampered_package(trusted_package, release_directory: Path) -> None:
    (release_directory / "pricing.json").write_text("{}")
    with pytest.raises(ReleaseRejected):
        approved_release(RELEASE, AS_OF)


def test_approval_and_regression_references_are_required(
    trusted_package, monkeypatch
) -> None:
    package = trusted_package | {"approval_ref": "  ", "regression_ref": ""}
    monkeypatch.setenv("ADVISOR_APPROVED_LIFE_RELEASES", json.dumps({RELEASE: package}))
    with pytest.raises(ReleaseRejected):
        approved_release(RELEASE, AS_OF)
