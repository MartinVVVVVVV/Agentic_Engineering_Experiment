"""Evaluate approved synthetic life facts before pricing."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Literal

from app.life_release import ENUMS, FIELDS, Product, Release

CORE = ("age", "cover_amount", "term_years")
QUESTION_STAGES = (
    (("tobacco", "occupation"), "RISK_FACTS_REQUIRED"),
    (("health_disclosure", "hazardous_activity"), "DISCLOSURES_REQUIRED"),
)
INTEGER_BOUNDS = {
    "age": (0, 120),
    "cover_amount": (1, 100_000_000),
    "term_years": (1, 60),
}
REFERRAL_CODES = {
    "tobacco": "TOBACCO_REVIEW",
    "occupation": "OCCUPATION_REVIEW",
    "health_disclosure": "HEALTH_REVIEW",
    "hazardous_activity": "ACTIVITY_REVIEW",
}


class Status(StrEnum):
    QUOTED = "QUOTED"
    INVALID_REQUEST = "INVALID_REQUEST"
    UNAVAILABLE = "UNAVAILABLE"
    TECHNICAL_ERROR = "TECHNICAL_ERROR"
    INFORMATION_REQUIRED = "INFORMATION_REQUIRED"
    REFERRAL_REQUIRED = "REFERRAL_REQUIRED"
    ELIGIBLE = "ELIGIBLE"


@dataclass(frozen=True)
class Validation:
    type: Literal["integer", "string"]
    minimum: int | None = None
    maximum: int | None = None
    multiple_of: int | None = None
    currency: str | None = None
    enum: tuple[str, ...] | tuple[int, ...] = ()


@dataclass(frozen=True)
class Question:
    id: str
    label: str
    validation: Validation
    required: bool = True


@dataclass(frozen=True)
class Evaluation:
    status: Status
    reason_codes: tuple[str, ...] = ()
    questions: tuple[Question, ...] = ()


def _invalid_facts(facts: dict) -> tuple[str, ...]:
    errors = ["UNKNOWN_FACT"] if set(facts).difference(FIELDS) else []
    for field in FIELDS:
        if field not in facts:
            continue
        value = facts[field]
        if field in INTEGER_BOUNDS:
            minimum, maximum = INTEGER_BOUNDS[field]
            valid = type(value) is int and minimum <= value <= maximum
        else:
            valid = isinstance(value, str) and value in ENUMS[field]
        if not valid:
            errors.append(f"INVALID_{field.upper()}")
    return tuple(errors)


def _unsupported_facts(facts: dict, product: Product) -> str | None:
    age = facts.get("age")
    if age is not None and not product.entry_age_min <= age <= product.entry_age_max:
        return "ENTRY_AGE_OUTSIDE_PRODUCT"
    cover = facts.get("cover_amount")
    if cover is not None:
        if not product.cover_min <= cover <= product.cover_max:
            return "COVER_OUTSIDE_PRODUCT"
        if cover % product.cover_increment:
            return "COVER_INCREMENT_NOT_SUPPORTED"
    term = facts.get("term_years")
    if term is not None and term not in product.term_years:
        return "TERM_NOT_SUPPORTED"
    if age is not None and term is not None and age + term > product.maturity_age_max:
        return "MATURITY_AGE_EXCEEDED"
    return None


def _question(field: str, release: Release) -> Question:
    product = release.product
    if field == "age":
        validation = Validation("integer", product.entry_age_min, product.entry_age_max)
    elif field == "cover_amount":
        validation = Validation(
            "integer",
            product.cover_min,
            product.cover_max,
            multiple_of=product.cover_increment,
            currency=product.currency,
        )
    elif field == "term_years":
        validation = Validation("integer", enum=product.term_years)
    else:
        validation = Validation("string", enum=ENUMS[field])
    return Question(field, release.questions[field], validation)


def revision_questions(release: Release) -> tuple[Question, ...]:
    """Return the effective product's existing question labels and constraints."""
    return tuple(_question(field, release) for field in FIELDS)


def _referrals(facts: dict, release: Release) -> tuple[str, ...]:
    reasons = []
    if facts["cover_amount"] > release.product.auto_cover_max:
        reasons.append("COVER_MANUAL_REVIEW")
    for field, code in REFERRAL_CODES.items():
        answer = facts.get(field)
        if answer in release.referral_answers[field]:
            reasons.append(
                "TOBACCO_UNCERTAIN"
                if field == "tobacco" and answer == "not_sure"
                else code
            )
    return tuple(reasons)


def evaluate_eligibility(
    request: object, release: Release | None, as_of: date
) -> Evaluation:
    """Use one server-selected release and valuation date.

    ELIGIBLE is an internal input to pricing.
    """
    if not isinstance(request, dict) or set(request) != {
        "schema_version",
        "product_id",
        "facts",
    }:
        return Evaluation(Status.INVALID_REQUEST, ("INVALID_REQUEST_SHAPE",))
    if request["schema_version"] != "1.0":
        return Evaluation(Status.INVALID_REQUEST, ("UNSUPPORTED_SCHEMA_VERSION",))
    if not isinstance(request["product_id"], str) or len(request["product_id"]) > 64:
        return Evaluation(Status.INVALID_REQUEST, ("INVALID_PRODUCT_ID",))
    facts = request["facts"]
    if not isinstance(facts, dict):
        return Evaluation(Status.INVALID_REQUEST, ("INVALID_FACTS_SHAPE",))
    errors = _invalid_facts(facts)
    if errors:
        return Evaluation(Status.INVALID_REQUEST, errors)
    if request["product_id"] != "SYN_TERM_LIFE":
        return Evaluation(Status.UNAVAILABLE, ("PRODUCT_NOT_SUPPORTED",))
    if release is None or not release.start <= as_of < release.end:
        return Evaluation(Status.TECHNICAL_ERROR, ("NO_EFFECTIVE_RELEASE",))
    unsupported = _unsupported_facts(facts, release.product)
    if unsupported:
        return Evaluation(Status.UNAVAILABLE, (unsupported,))

    missing = tuple(_question(field, release) for field in CORE if field not in facts)
    if missing:
        return Evaluation(
            Status.INFORMATION_REQUIRED, ("PRODUCT_FACTS_REQUIRED",), missing
        )
    referrals = _referrals(facts, release)
    if referrals:
        return Evaluation(Status.REFERRAL_REQUIRED, referrals)
    for fields, reason in QUESTION_STAGES:
        missing = tuple(
            _question(field, release) for field in fields if field not in facts
        )
        if missing:
            return Evaluation(Status.INFORMATION_REQUIRED, (reason,), missing)
    return Evaluation(Status.ELIGIBLE)
