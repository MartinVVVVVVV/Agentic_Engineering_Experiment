"""Authenticated operator commands for the local life release registry."""

import os
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import TypeAdapter

from app.adviser_access import NO_STORE, Adviser, require_adviser, require_same_origin
from app.life_release import strict_json
from app.life_release_control import (
    Operation,
    RegistryUnavailable,
    ReleaseRejected,
    Selection,
    select,
)

router = APIRouter(prefix="/releases")
operator_list = TypeAdapter(list[str])


def require_release_operator(
    adviser: Annotated[Adviser, Depends(require_adviser)],
) -> Adviser:
    try:
        operators = operator_list.validate_python(
            strict_json(os.getenv("ADVISOR_LIFE_RELEASE_OPERATORS", "[]")), strict=True
        )
    except (ValueError, RecursionError):
        operators = []
    if adviser.adviser_id not in operators:
        raise HTTPException(HTTPStatus.FORBIDDEN, "Release operation denied", NO_STORE)
    return adviser


@router.post("/{release_id}/{operation}", dependencies=[Depends(require_same_origin)])
def change_active_release(
    release_id: str,
    operation: Operation,
    response: Response,
    operator: Annotated[Adviser, Depends(require_release_operator)],
) -> Selection:
    try:
        result = select(
            operator.adviser_id, release_id, operation, datetime.now(UTC).date()
        )
    except ReleaseRejected:
        raise HTTPException(
            HTTPStatus.CONFLICT, "Release is not eligible", NO_STORE
        ) from None
    except RegistryUnavailable:
        raise HTTPException(
            HTTPStatus.SERVICE_UNAVAILABLE, "Release registry unavailable", NO_STORE
        ) from None
    response.headers.update(NO_STORE)
    return result
