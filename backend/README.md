# Backend

Use Python 3.13.18 and uv 0.14.0. From this directory:

```sh
uv sync --locked --no-build
uv run --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

`GET /health/live` checks that FastAPI is running. `GET /health/ready` checks PostgreSQL using the runtime `DATABASE_URL` and returns HTTP 503 when the database is unconfigured or unavailable. Inject the URL through your local runtime environment. The probe creates no tables.

Run the unit, coverage and source checks:

```sh
uv run --no-sync pytest tests/unit --cov=app --cov-branch --cov-fail-under=80
uv run --no-sync ruff check app tests
uv run --no-sync ruff format --check app tests
```

For the AE-6 acceptance scenarios, run Docker and start the built frontend on loopback port 3100 as described in the [frontend README](../frontend/README.md). Then run `uv run --no-sync pytest tests/acceptance -q`. The suite starts and disposes its own PostgreSQL containers.

## Local synthetic adviser access

Use `bash tests/integration/run_adviser_oidc.sh` to verify the login, session and logout routes against disposable Keycloak. The two containers share a network namespace with no published provider port. The runner generates its own synthetic accounts and disposes of their credentials on exit. It also runs the backend checks on Linux, which supports the locked binary dependencies on Intel hosts.

For a manually configured synthetic environment, supply the exact OIDC discovery issuer in `ADVISOR_OIDC_ISSUER`, a same-origin HTTPS application URL in `ADVISOR_PUBLIC_ORIGIN`, and the confidential client's ID and secret in `ADVISOR_OIDC_CLIENT_ID` and `ADVISOR_OIDC_CLIENT_SECRET`. Register the exact `${ADVISOR_PUBLIC_ORIGIN}/api/v1/auth/callback` redirect and enable authorization code and PKCE S256. Supply `ADVISOR_OIDC_ADVISERS` as a JSON object mapping provider subject IDs to objects with `adviser_id` and `active` fields. Use synthetic mappings and inject the client secret at runtime. Use one API process for this local boundary. Its opaque sessions and sign-in state expire and are discarded on process restart.

Start sign-in at `GET /api/v1/auth/login`. `GET /api/v1/auth/session` returns the active adviser's ID. `POST /api/v1/auth/logout` requires the same application origin. Future protected routes use `require_adviser` and apply owner scope in the resource query before reading or writing any workspace or quote data.
