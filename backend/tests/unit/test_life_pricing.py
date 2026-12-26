import json
from datetime import date
from decimal import ROUND_DOWN, Decimal, localcontext
from pathlib import Path

import pytest
from pytest_bdd import scenarios, then, when

from app.life_eligibility import Evaluation, Status
from app.life_pricing import PricedEvaluation, evaluate_life, round_monthly_premium
from app.life_release import Release

scenarios("../features/life_pricing.feature")

FIXTURES = json.loads(
    (
        Path(__file__).resolve().parents[1] / "fixtures/synthetic_life_pricing.json"
    ).read_text()
)
AS_OF = date.fromisoformat(FIXTURES["valuation_date"])
BUILD = "synthetic-test-build"


def request(facts: dict) -> dict:
    return {"schema_version": "1.0", "product_id": "SYN_TERM_LIFE", "facts": facts}


@when(
    "the life engine evaluates the approved premium fixtures", target_fixture="prices"
)
def prices(release: Release) -> list[PricedEvaluation | Evaluation]:
    return [
        evaluate_life(
            request(FIXTURES["defaults"] | case["overrides"]), release, AS_OF, BUILD
        )
        for case in FIXTURES["cases"]
    ]


@then("all seven premiums match the expected exact ZAR cents")
def exact_prices(prices: list[PricedEvaluation | Evaluation]) -> None:
    assert len(prices) == len(FIXTURES["cases"]) == 7
    for price, case in zip(prices, FIXTURES["cases"], strict=True):
        assert isinstance(price, PricedEvaluation), case["id"]
        assert price.status == Status.QUOTED
        assert price.monthly_premium == Decimal(case["expected_cents"]).scaleb(-2)
        assert price.monthly_premium.as_tuple().exponent == -2
        assert price.currency == "ZAR"
        assert "INDICATIVE_NON_BINDING" in price.conditions
        assert (
            price.valid_until_exclusive.isoformat() == FIXTURES["valid_until_exclusive"]
        )


@when(
    "the same life case is evaluated under different ambient decimal contexts",
    target_fixture="replays",
)
def replays(
    release: Release,
) -> tuple[PricedEvaluation | Evaluation, PricedEvaluation | Evaluation]:
    payload = request(FIXTURES["defaults"])
    normal = evaluate_life(payload, release, AS_OF, BUILD)
    with localcontext() as context:
        context.prec = 8
        context.rounding = ROUND_DOWN
        replayed = evaluate_life(payload, release, AS_OF, BUILD)
    return normal, replayed


@then("the price and protected replay provenance are identical")
def same_provenance(replays: tuple[PricedEvaluation | Evaluation, ...]) -> None:
    original, replayed = replays
    assert original == replayed
    assert isinstance(original, PricedEvaluation)
    assert original.provenance.engine_build == BUILD
    assert original.provenance.valuation_date == AS_OF
    assert original.provenance.release_id == FIXTURES["release_id"]
    assert original.provenance.release_manifest_sha256 == FIXTURES["manifest_sha256"]
    assert original.provenance.precision == 40
    assert original.provenance.rounding_policy == "ROUND_HALF_UP_2DP_AT_OUTPUT"
    assert (
        original.provenance.inputs.cover_amount == FIXTURES["defaults"]["cover_amount"]
    )


@when("the life engine evaluates non-priced cases", target_fixture="non_priced")
def non_priced(release: Release) -> tuple:
    return (
        evaluate_life(request({}), release, AS_OF, BUILD),
        evaluate_life(
            request(FIXTURES["defaults"] | {"tobacco": "not_sure"}),
            release,
            AS_OF,
            BUILD,
        ),
        evaluate_life(request({"term_years": 7}), release, AS_OF, BUILD),
        evaluate_life(request({"age": True}), release, AS_OF, BUILD),
        evaluate_life(request(FIXTURES["defaults"]), None, AS_OF, BUILD),
        evaluate_life(request(FIXTURES["defaults"]), release, AS_OF, ""),
    )


@then("it returns the respective outcome without a premium")
def no_premium(non_priced: tuple) -> None:
    assert [result.status for result in non_priced] == [
        Status.INFORMATION_REQUIRED,
        Status.REFERRAL_REQUIRED,
        Status.UNAVAILABLE,
        Status.INVALID_REQUEST,
        Status.TECHNICAL_ERROR,
        Status.TECHNICAL_ERROR,
    ]
    assert all(isinstance(result, Evaluation) for result in non_priced)


@when(
    "the life engine evaluates the minimum premium case at the release boundary",
    target_fixture="boundary",
)
def boundary(release: Release) -> tuple:
    case = next(case for case in FIXTURES["cases"] if case["id"] == "GF-06")
    payload = request(FIXTURES["defaults"] | case["overrides"])
    return (
        evaluate_life(payload, release, date(2027, 12, 31), BUILD),
        evaluate_life(payload, release, date(2028, 1, 1), BUILD),
    )


@then("the premium uses the floor and expires at the exclusive release end")
def floor_and_expiry(boundary: tuple) -> None:
    priced, expired = boundary
    assert isinstance(priced, PricedEvaluation)
    assert priced.monthly_premium == Decimal("90.00")
    assert priced.valid_until_exclusive == date(2028, 1, 1)
    assert expired == Evaluation(Status.TECHNICAL_ERROR, ("NO_EFFECTIVE_RELEASE",))


@pytest.mark.parametrize(
    ("raw", "expected"), [("89.999", "90.00"), ("90.004", "90.00"), ("90.005", "90.01")]
)
def test_floor_and_final_half_up_rounding(raw: str, expected: str) -> None:
    assert round_monthly_premium(Decimal(raw), Decimal("90.00")) == Decimal(expected)
