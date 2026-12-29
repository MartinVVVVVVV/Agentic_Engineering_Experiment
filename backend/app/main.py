"""AdvisorOne API composition root."""

import os
from http import HTTPStatus
from logging import getLogger

import psycopg
from fastapi import FastAPI, Response

from app.adviser_access import AdviserSessions, HideSensitiveQuery
from app.adviser_access import router as adviser_access_router
from app.experiment_evidence import router as experiment_evidence_router
from app.fact_confirmations import router as fact_confirmation_router
from app.life_api import router as life_router
from app.processing_recovery import router as processing_recovery_router
from app.product_sessions import router as product_session_router
from app.workspaces import router as workspace_router

app = FastAPI(title="AdvisorOne")
app.state.adviser_sessions = AdviserSessions()
app.include_router(adviser_access_router)
app.include_router(life_router)
app.include_router(experiment_evidence_router)
workspace_router.include_router(fact_confirmation_router)
workspace_router.include_router(product_session_router)
workspace_router.include_router(processing_recovery_router)
app.include_router(workspace_router)
getLogger("uvicorn.access").addFilter(HideSensitiveQuery())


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
