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
