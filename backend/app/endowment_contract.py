"""Wire models shared by the synthetic Endowment service and consumer."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, PrivateAttr, model_validator

PRODUCT = "SYN_ENDOWMENT"
Money = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]{0,8})\.[0-9]{2}$")]


class AdviserInputs(BaseModel, extra="forbid", strict=True):
    monthly_contribution: Money | None = None
    term_years: Annotated[int, Field(ge=1, le=60)] | None = None


class Facts(AdviserInputs):
    confirmed_age: Annotated[int, Field(ge=0, le=120)] | None = None


class EvaluationRequest(BaseModel, extra="forbid", strict=True):
    schema_version: Literal["1.0"]
    product_id: Literal["SYN_ENDOWMENT"]
    facts: Facts


REQUEST_SCHEMA = EvaluationRequest.model_json_schema()
REQUEST_SCHEMA["properties"]["facts"] = REQUEST_SCHEMA.pop("$defs")["Facts"]


class Quote(BaseModel, frozen=True, extra="forbid", strict=True):
    source_quote_id: Annotated[str, Field(min_length=1, max_length=128)]
    currency: Literal["ZAR"]
    monthly_contribution: Money
    term_years: Annotated[int, Field(ge=1, le=60)]
    illustration: Money
    valid_until_exclusive: date
    conditions: tuple[str, ...]


class Question(BaseModel, frozen=True, extra="forbid", strict=True):
    id: Literal["confirmed_age", "monthly_contribution", "term_years"]
    label: Annotated[str, Field(min_length=1, max_length=128)]
    type: Literal["integer", "decimal"]


class Outcome(BaseModel, extra="forbid", strict=True):
    _failure_code: str | None = PrivateAttr(default=None)
    schema_version: Literal["1.0"] = "1.0"
    synthetic_only: Literal[True] = True
    status: Literal[
        "QUOTED",
        "INFORMATION_REQUIRED",
        "INVALID_REQUEST",
        "UNAVAILABLE",
        "DENIED",
        "TECHNICAL_ERROR",
    ]
    quote: Quote | None = None
    questions: tuple[Question, ...] | None = None

    @model_validator(mode="after")
    def validate_envelope(self):
        if (self.status == "QUOTED") != (self.quote is not None):
            raise ValueError("Expected a quote only for a priced outcome")
        if (self.status == "INFORMATION_REQUIRED" and not self.questions) or (
            self.status != "INFORMATION_REQUIRED" and self.questions is not None
        ):
            raise ValueError("Expected questions only for an information request")
        if self.questions is not None:
            ids = {question.id for question in self.questions}
            if len(ids) != len(self.questions) or any(
                question.type
                != ("decimal" if question.id == "monthly_contribution" else "integer")
                for question in self.questions
            ):
                raise ValueError("Invalid Endowment question descriptors")
        return self
