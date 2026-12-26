from pathlib import Path
from zipfile import ZipFile

import pytest

from app.life_release import Release, load_release

MANIFEST_DIGEST = "0858721b4082633bc885de0399fc5542d91a122e5e3ab943bdd272e2646ab874"


@pytest.fixture
def release_directory(tmp_path: Path) -> Path:
    archive = (
        Path(__file__).resolve().parents[2]
        / "docs/product/life-quote-engine/AdvisorOne-Life-Quote-Engine-v0.1.zip"
    )
    directory = tmp_path / "synthetic-2026-v1"
    directory.mkdir()
    with ZipFile(archive) as package:
        for name in (
            "manifest.json",
            "product.json",
            "pricing.json",
            "questions.json",
            "mortality.csv",
            "rules.json",
        ):
            content = package.read(
                f"advisorone-life-quote-v0.1/data/life_quote/{directory.name}/{name}"
            )
            (directory / name).write_bytes(content)
    return directory


@pytest.fixture
def release(release_directory: Path) -> Release:
    return load_release(release_directory, expected_manifest_sha256=MANIFEST_DIGEST)
