"""AdvisorOne API composition root."""

import os
from http import HTTPStatus

import psycopg
from fastapi import FastAPI, Response

app = FastAPI(title="AdvisorOne")


@app.get("/health/live")
def liveness() -> dict[str, str]:
    """Report that the application can serve requests."""
    return {"status": "ok"}


@app.get("/health/ready", responses={503: {"description": "Database unavailable"}})
def readiness(response: Response) -> dict[str, str]:
    """Probe the configured database without returning connection details."""
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        try:
            with psycopg.connect(
                database_url, connect_timeout=2, options="-c statement_timeout=2000"
            ) as connection:
                connection.execute("SELECT 1")
        except psycopg.Error:
            pass
        else:
            return {"status": "ok"}

    response.status_code = HTTPStatus.SERVICE_UNAVAILABLE
    return {"status": "unavailable"}
