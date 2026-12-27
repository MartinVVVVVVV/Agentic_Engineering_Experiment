"""Authenticated draft workspace API."""

from collections.abc import Iterator
from contextlib import contextmanager
from http import HTTPStatus
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from app import workspace_repository as repo
from app.adviser_access import NO_STORE, Adviser, require_adviser, require_same_origin
from app.life_release import strict_json
from app.workspace_repository import Workspace

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])
CurrentAdviser = Annotated[Adviser, Depends(require_adviser)]
MAX_DRAFT_BYTES = 1024


class DraftUpdate(BaseModel, strict=True, extra="forbid"):
    version: int = Field(ge=1, le=2**63 - 1)
    draft_age: Annotated[int, Field(ge=0, le=120)] | None


class WorkspacePage(BaseModel):
    workspaces: list[Workspace]
    next_offset: int | None = None


@contextmanager
def _workspace_errors() -> Iterator[None]:
    try:
        yield
    except repo.WorkspaceNotFound:
        raise HTTPException(
            HTTPStatus.NOT_FOUND, "Workspace not found", NO_STORE
        ) from None
    except repo.WorkspaceStale:
        raise HTTPException(
            HTTPStatus.CONFLICT, "Workspace draft is stale", NO_STORE
        ) from None
    except repo.WorkspaceUnavailable:
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE, "Workspace storage unavailable", NO_STORE
        ) from None


@router.post(
    "", status_code=HTTPStatus.CREATED, dependencies=[Depends(require_same_origin)]
)
def create_workspace(adviser: CurrentAdviser, response: Response) -> Workspace:
    with _workspace_errors():
        workspace = repo.create(adviser.adviser_id)
    response.headers.update(NO_STORE)
    response.headers["location"] = f"/api/v1/workspaces/{workspace.id}"
    return workspace


@router.get("")
def list_workspaces(
    adviser: CurrentAdviser,
    response: Response,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> WorkspacePage:
    with _workspace_errors():
        records = repo.list_owned(adviser.adviser_id, offset, limit + 1)
    response.headers.update(NO_STORE)
    return WorkspacePage(
        workspaces=records[:limit],
        next_offset=offset + limit if len(records) > limit else None,
    )


@router.get("/{workspace_id}")
def open_workspace(
    workspace_id: UUID, adviser: CurrentAdviser, response: Response
) -> Workspace:
    with _workspace_errors():
        workspace = repo.get_owned(adviser.adviser_id, workspace_id)
    response.headers.update(NO_STORE)
    return workspace


async def _draft(request: Request) -> DraftUpdate:
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_DRAFT_BYTES:
            raise HTTPException(
                HTTPStatus.CONTENT_TOO_LARGE, "Workspace draft is too large", NO_STORE
            )
        body.extend(chunk)
    try:
        return DraftUpdate.model_validate(strict_json(bytes(body)))
    except (ValueError, RecursionError, ValidationError):
        raise HTTPException(
            HTTPStatus.UNPROCESSABLE_CONTENT, "Invalid workspace draft", NO_STORE
        ) from None


@router.put("/{workspace_id}", dependencies=[Depends(require_same_origin)])
async def save_workspace(
    workspace_id: UUID, request: Request, adviser: CurrentAdviser, response: Response
) -> Workspace:
    draft = await _draft(request)
    with _workspace_errors():
        workspace = await run_in_threadpool(
            repo.save_owned,
            adviser.adviser_id,
            workspace_id,
            draft.version,
            draft.draft_age,
        )
    response.headers.update(NO_STORE)
    return workspace
