"""Exact synthetic term-life pricing after eligibility evaluation."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Context, Decimal, localcontext
from typing import ClassVar, cast

from app.life_eligibility import Evaluation, Status, evaluate_eligibility
from app.life_release import Release

PRECISION = 40
ROUNDING_POLICY = "ROUND_HALF_UP_2DP_AT_OUTPUT"
CENT = Decimal("0.01")
ONE = Decimal(1)


@dataclass(frozen=True)
class PricingFacts:
    age: int
    cover_amount: int
    term_years: int
    tobacco: str
    occupation: str
    health_disclosure: str
    hazardous_activity: str


@dataclass(frozen=True)
class PricingProvenance:
    inputs: PricingFacts
    valuation_date: date
    engine_build: str
    release_id: str
    release_manifest_sha256: str
    precision: int = PRECISION
    rounding_policy: str = ROUNDING_POLICY


@dataclass(frozen=True)
class PricingBreakdown:
    expected_claims_pv: Decimal
    administration_pv: Decimal
    acquisition_expense: Decimal
    premium_annuity: Decimal


@dataclass(frozen=True)
class PricedEvaluation:
    status: ClassVar[Status] = Status.QUOTED
    product_id: str
    currency: str
    cover_amount: Decimal
    term_years: int
    monthly_premium: Decimal
    valid_until_exclusive: date
    provenance: PricingProvenance
    breakdown: PricingBreakdown
    conditions: tuple[str, ...] = (
        "SYNTHETIC_DEMONSTRATION_ONLY",
        "INDICATIVE_NON_BINDING",
        "SUBJECT_TO_FULL_UNDERWRITING_AND_PRODUCT_TERMS",
        "FIXED_DEATH_BENEFIT_NO_INDEXATION_OR_RIDERS",
    )


def round_monthly_premium(raw: Decimal, minimum: Decimal) -> Decimal:
    return max(raw, minimum).quantize(
        CENT, context=Context(prec=PRECISION, rounding=ROUND_HALF_UP)
    )


def _calculate(
    release: Release, facts: PricingFacts
) -> tuple[Decimal, PricingBreakdown]:
    """Apply the approved monthly cash-flow model to eligible synthetic facts."""
    pricing = release.pricing
    with localcontext(Context(prec=PRECISION, rounding=ROUND_HALF_UP)):
        in_force = discount_factor = ONE
        annuity = claims = administration = Decimal(0)
        discount = ONE / (ONE + pricing.monthly_discount_rate)
        factor = (
            pricing.tobacco_factors[facts.tobacco]
            * pricing.occupation_factors[facts.occupation]
        )
        cover = Decimal(facts.cover_amount)
        for month in range(facts.term_years * 12):
            attained_age = facts.age + month // 12
            death = (
                Decimal(release.monthly_deaths_per_million[attained_age])
                / Decimal(1_000_000)
                * factor
            )
            exposure = in_force * discount_factor
            annuity += exposure
            administration += exposure * pricing.monthly_admin_expense
            claims += exposure * death * cover * discount
            in_force *= (ONE - death) * (ONE - pricing.monthly_lapse_probability)
            discount_factor *= discount

        costs = claims + administration + pricing.initial_acquisition_expense
        net_fraction = ONE - pricing.premium_expense_fraction - pricing.margin_fraction
        premium = round_monthly_premium(
            costs / (annuity * net_fraction), pricing.minimum_monthly_premium
        )
        return premium, PricingBreakdown(
            claims, administration, pricing.initial_acquisition_expense, annuity
        )


def evaluate_life(
    request: object, release: Release | None, valuation_date: date, engine_build: str
) -> PricedEvaluation | Evaluation:
    eligibility = evaluate_eligibility(request, release, valuation_date)
    if eligibility.status != Status.ELIGIBLE:
        return eligibility
    if release is None or not engine_build.strip():
        return Evaluation(Status.TECHNICAL_ERROR, ("PRICING_CONTEXT_UNAVAILABLE",))

    facts = PricingFacts(**cast(dict, request)["facts"])
    monthly_premium, breakdown = _calculate(release, facts)
    validity_days = min(release.product.valid_days, (release.end - valuation_date).days)
    return PricedEvaluation(
        product_id=release.product.product_id,
        currency=release.product.currency,
        cover_amount=Decimal(facts.cover_amount),
        term_years=facts.term_years,
        monthly_premium=monthly_premium,
        valid_until_exclusive=valuation_date + timedelta(days=validity_days),
        provenance=PricingProvenance(
            facts, valuation_date, engine_build, release.release_id, release.digest
        ),
        breakdown=breakdown,
    )
