import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Thread
from time import monotonic, sleep
from zipfile import ZipFile

import pytest
import uvicorn
from fastapi import Request

from app.endowment_mock import create_mock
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


@pytest.fixture(scope="session")
def endowment_http():
    @contextmanager
    def run_mock(mode: str = "normal", *, observe=None) -> Iterator[str]:
        mock = create_mock("synthetic-endowment-fixture-only", mode)
        if observe is not None:

            @mock.middleware("http")
            async def record(request: Request, call_next):
                observe(await request.json(), request.headers)
                return await call_next(request)

        config = uvicorn.Config(
            mock,
            log_config=None,
            access_log=False,
            timeout_graceful_shutdown=2,
        )
        server = uvicorn.Server(config)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            thread = Thread(
                target=server.run, kwargs={"sockets": [listener]}, daemon=True
            )
            thread.start()
            try:
                start = monotonic()
                while (
                    not server.started and thread.is_alive() and monotonic() - start < 5
                ):
                    sleep(0.01)
                assert server.started
                yield f"http://127.0.0.1:{listener.getsockname()[1]}/v1/endowment/evaluate"
            finally:
                server.should_exit = True
                thread.join(timeout=5)

    return run_mock
