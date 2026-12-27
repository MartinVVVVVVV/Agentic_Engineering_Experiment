"""Separate read-only synthetic Customer HTTP service."""

import asyncio
import os
from hmac import compare_digest
from http import HTTPStatus
from json import dumps
from logging import getLogger
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, TypeAdapter

from app.customer_api import (
    PATH_PREFIX,
    CustomerFacts,
    RedactCustomerReference,
    normalized_reference,
    valid_service_token,
)
from app.life_release import strict_json

NO_STORE = {"Cache-Control": "no-store"}
getLogger("uvicorn.access").addFilter(RedactCustomerReference())


class FixtureFault(BaseModel, strict=True, extra="forbid"):
    fault: Literal["delay", "malformed", "unavailable"]


grants_schema = TypeAdapter(dict[str, list[str]])


def create_mock(service_token: str, grants: dict, fixtures: dict) -> FastAPI:
    if not valid_service_token(service_token):
        raise ValueError("Customer mock service credential is missing or invalid")
    allowed = {
        scope: frozenset(normalized_reference(value) for value in ids)
        for scope, ids in grants_schema.validate_python(grants, strict=True).items()
    }
    results = {
        normalized_reference(reference): (
            FixtureFault.model_validate(value)
            if "fault" in value
            else CustomerFacts.model_validate_json(
                dumps({"synthetic_only": True, **value}, allow_nan=False)
            )
        )
        for reference, value in fixtures.items()
    }
    authorised_token = f"Bearer {service_token}".encode()
    app = FastAPI(title="AdvisorOne synthetic Customer mock")

    @app.get(f"{PATH_PREFIX}{{reference}}", response_model=CustomerFacts)
    async def customer(reference: str, request: Request, response: Response):
        credentials = request.headers.getlist("authorization")
        scopes = request.headers.getlist("x-adviser-scope")
        denied = HTTPException(HTTPStatus.FORBIDDEN, "Customer lookup denied", NO_STORE)
        if (
            len(credentials) != 1
            or not compare_digest(credentials[0].encode(), authorised_token)
            or len(scopes) != 1
        ):
            raise denied
        try:
            reference = normalized_reference(reference)
        except ValueError:
            raise HTTPException(
                HTTPStatus.BAD_REQUEST, "Invalid customer reference", NO_STORE
            ) from None
        if reference not in allowed.get(scopes[0], ()):
            raise denied
        result = results.get(reference)
        if result is None:
            raise HTTPException(HTTPStatus.NOT_FOUND, "Customer not found", NO_STORE)
        if isinstance(result, FixtureFault):
            if result.fault == "delay":
                await asyncio.sleep(1.5)
            if result.fault == "malformed":
                return Response(b"{", media_type="application/json", headers=NO_STORE)
            raise HTTPException(
                HTTPStatus.SERVICE_UNAVAILABLE, "Mock Customer unavailable", NO_STORE
            )
        response.headers.update(NO_STORE)
        return result

    return app


def create_mock_from_environment() -> FastAPI:
    """Uvicorn factory for the isolated synthetic fixture service."""
    return create_mock(
        os.getenv("ADVISOR_CUSTOMER_SERVICE_TOKEN", ""),
        strict_json(os.getenv("ADVISOR_CUSTOMER_GRANTS", "{}")),
        strict_json(os.getenv("ADVISOR_CUSTOMER_FIXTURES", "{}")),
    )
