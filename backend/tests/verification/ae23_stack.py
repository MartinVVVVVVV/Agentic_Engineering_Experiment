"""Prepare and instrument the isolated AE-23 fixture stack."""

import json
import os
import secrets
import sys
from pathlib import Path
from time import gmtime, monotonic, strftime
from zipfile import ZipFile

PUBLIC_ORIGIN = "https://127.0.0.1:18443"
ISSUER = "http://127.0.0.1:18080/realms/advisorone"
CUSTOMER = "4a82b4d2-6d9c-45f0-9958-b89a42a82923"
MOUNT = Path("/runtime")


def prepare(root: Path, runtime: Path, revision: str) -> None:
    release_fixture = root / "backend/tests/fixtures/synthetic_life_pricing.json"
    fixture = json.loads(release_fixture.read_text())
    archive = (
        root / "docs/product/life-quote-engine/AdvisorOne-Life-Quote-Engine-v0.1.zip"
    )
    release = runtime / fixture["release_id"]
    release.mkdir(exist_ok=True)
    with ZipFile(archive) as package:
        for member in package.namelist():
            if Path(member).parent.name == fixture[
                "release_id"
            ] and not member.endswith("/"):
                (release / Path(member).name).write_bytes(package.read(member))

    password, secret, postgres, customer_token, endowment_token = (
        secrets.token_urlsafe(32) for _ in range(5)
    )
    advisers = {
        f"00000000-0000-4000-8000-00000000000{index}": {
            "adviser_id": name,
            "active": True,
        }
        for index, name in enumerate(("first", "second"), 1)
    }
    realm = {
        "realm": "advisorone",
        "enabled": True,
        "sslRequired": "none",
        "clients": [
            {
                "clientId": "advisorone",
                "enabled": True,
                "secret": secret,
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": False,
                "redirectUris": [f"{PUBLIC_ORIGIN}/api/v1/auth/callback"],
                "attributes": {"pkce.code.challenge.method": "S256"},
            }
        ],
        "users": [
            {
                "id": subject,
                "username": f"adviser-{details['adviser_id']}",
                "firstName": "Synthetic",
                "lastName": details["adviser_id"],
                "email": f"{details['adviser_id']}@advisorone.test",
                "enabled": True,
                "credentials": [{"type": "password", "value": password}],
            }
            for subject, details in advisers.items()
        ],
    }
    (runtime / "realm.json").write_text(json.dumps(realm))
    (runtime / "password").write_text(password)
    (runtime / "db.env").write_text(f"POSTGRES_PASSWORD={postgres}\n")
    config = {
        "DATABASE_URL": f"postgresql://postgres:{postgres}@db/postgres",
        "ADVISOR_PUBLIC_ORIGIN": PUBLIC_ORIGIN,
        "ADVISOR_OIDC_ISSUER": ISSUER,
        "ADVISOR_OIDC_CLIENT_ID": "advisorone",
        "ADVISOR_OIDC_CLIENT_SECRET": secret,
        "ADVISOR_OIDC_ADVISERS": json.dumps(advisers),
        "ADVISOR_LIFE_RELEASE_DIR": str(MOUNT / fixture["release_id"]),
        "ADVISOR_LIFE_RELEASE_MANIFEST_SHA256": fixture["manifest_sha256"],
        "ADVISOR_LIFE_ENGINE_BUILD": revision,
        "ADVISOR_CUSTOMER_API_ORIGIN": "http://127.0.0.1:8010",
        "ADVISOR_CUSTOMER_SERVICE_TOKEN": customer_token,
        "ADVISOR_CUSTOMER_GRANTS": json.dumps({"first": [CUSTOMER]}),
        "ADVISOR_CUSTOMER_FIXTURES": json.dumps(
            {
                CUSTOMER: {
                    "age": 35,
                    "source": "mock",
                    "source_version": "1",
                    "observed_at": strftime("%Y-%m-%dT%H:%M:%SZ", gmtime()),
                }
            }
        ),
        "ADVISOR_ENDOWMENT_API_ORIGIN": "http://127.0.0.1:8011",
        "ADVISOR_ENDOWMENT_SERVICE_TOKEN": endowment_token,
        "ADVISOR_RECOVERY_OPERATORS": '["first", "second"]',
        "ADVISOR_EXPERIMENT_REVIEWERS": '["first", "second"]',
    }
    (runtime / "app.env").write_text(
        "".join(f"{key}={value}\n" for key, value in config.items())
    )


def serve(service: str) -> None:
    import httpx
    import uvicorn

    if service == "customer":
        from app.customer_mock import create_mock_from_environment

        uvicorn.run(create_mock_from_environment(), host="127.0.0.1", port=8010)
        return

    if service == "endowment":
        from app.endowment_mock import create_mock

        token = os.environ["ADVISOR_ENDOWMENT_SERVICE_TOKEN"]
        normal, unavailable = (
            create_mock(token, mode) for mode in ("normal", "unavailable")
        )

        async def controlled(scope, receive, send):
            app = unavailable if (MOUNT / "endowment-unavailable").exists() else normal
            await app(scope, receive, send)

        uvicorn.run(controlled, host="127.0.0.1", port=8011)
        return

    from app.main import app

    send = httpx.AsyncClient.send

    async def track(client, request, **kwargs):
        dependencies = {8010: "customer", 8011: "endowment"}
        dependency = dependencies.get(request.url.port)
        if request.url.host != "127.0.0.1" or dependency is None:
            return await send(client, request, **kwargs)
        start = monotonic()
        try:
            return await send(client, request, **kwargs)
        finally:
            phase = (MOUNT / "phase").read_text().strip()
            elapsed_ms = (monotonic() - start) * 1000
            print(
                f"AE23_UPSTREAM {phase} {dependency} {elapsed_ms:.3f}",
                flush=True,
            )

    httpx.AsyncClient.send = track
    uvicorn.run(app, host="0.0.0.0", port=8000, access_log=False)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4])
    else:
        serve(sys.argv[1])
