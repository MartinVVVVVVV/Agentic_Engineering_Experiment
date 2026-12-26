from datetime import date
from pathlib import Path
from zipfile import ZipFile

import pytest
from pytest_bdd import scenarios, then, when

from app.life_eligibility import Evaluation, Status, evaluate_eligibility
from app.life_release import Release, ReleaseError, load_release

scenarios("../features/life_eligibility.feature")

AS_OF = date(2026, 12, 24)
MANIFEST_DIGEST = "0858721b4082633bc885de0399fc5542d91a122e5e3ab943bdd272e2646ab874"
CORE = {"age": 35, "cover_amount": 1_000_000, "term_years": 20}
COMPLETE = {
    **CORE,
    "tobacco": "no",
    "occupation": "office",
    "health_disclosure": "no",
    "hazardous_activity": "no",
}


@pytest.fixture
def release_directory(tmp_path: Path) -> Path:
    archive = (
        Path(__file__).resolve().parents[3]
        / "docs/product/life-quote-engine/AdvisorOne-Life-Quote-Engine-v0.1.zip"
    )
    directory = tmp_path / "synthetic-2026-v1"
    directory.mkdir()
    with ZipFile(archive) as package:
        for name in (
            "manifest.json",
            "product.json",
            "pricing.json",
            "questions.json",
            "mortality.csv",
            "rules.json",
        ):
            content = package.read(
                f"advisorone-life-quote-v0.1/data/life_quote/{directory.name}/{name}"
            )
            (directory / name).write_bytes(content)
    return directory


@pytest.fixture
def release(release_directory: Path) -> Release:
    return load_release(release_directory, expected_manifest_sha256=MANIFEST_DIGEST)


def request(facts: dict) -> dict:
    return {"schema_version": "1.0", "product_id": "SYN_TERM_LIFE", "facts": facts}


@when(
    "the engine evaluates life facts before and after a valid tobacco answer",
    target_fixture="question_rounds",
)
def question_rounds(release: Release) -> tuple[Evaluation, Evaluation]:
    facts = {**CORE, "occupation": "office"}
    return (
        evaluate_eligibility(request(facts), release, AS_OF),
        evaluate_eligibility(request({**facts, "tobacco": "no"}), release, AS_OF),
    )


@then("it advances from the risk question to the disclosure questions")
def check_questions(question_rounds: tuple[Evaluation, Evaluation]) -> None:
    first, second = question_rounds
    assert first.status == second.status == Status.INFORMATION_REQUIRED
    (question,) = first.questions
    assert question.id == "tobacco"
    assert question.required and question.label
    assert question.validation.enum == ("no", "yes", "not_sure")
    assert [item.id for item in second.questions] == [
        "health_disclosure",
        "hazardous_activity",
    ]


@when(
    "the engine evaluates complete core facts with a known referral",
    target_fixture="referral",
)
def referral(release: Release) -> Evaluation:
    return evaluate_eligibility(
        request({**CORE, "occupation": "hazardous"}), release, AS_OF
    )


@then("it returns the referral reason without asking for remaining disclosures")
def check_referral(referral: Evaluation) -> None:
    assert referral.status == Status.REFERRAL_REQUIRED
    assert referral.reason_codes == ("OCCUPATION_REVIEW",)
    assert referral.questions == ()


@when(
    "the engine checks invalid input, an unsupported term and an expired release",
    target_fixture="failures",
)
def failures(release: Release) -> tuple[Evaluation, Evaluation, Evaluation]:
    return (
        evaluate_eligibility(request({"age": True}), release, AS_OF),
        evaluate_eligibility(request({"term_years": 7}), release, AS_OF),
        evaluate_eligibility(request(COMPLETE), release, date(2028, 1, 1)),
    )


@then("it returns distinct invalid, unavailable and technical outcomes")
def check_failures(failures: tuple[Evaluation, Evaluation, Evaluation]) -> None:
    assert [(item.status, item.reason_codes) for item in failures] == [
        (Status.INVALID_REQUEST, ("INVALID_AGE",)),
        (Status.UNAVAILABLE, ("TERM_NOT_SUPPORTED",)),
        (Status.TECHNICAL_ERROR, ("NO_EFFECTIVE_RELEASE",)),
    ]


@pytest.mark.parametrize(
    ("facts", "status", "reasons"),
    [
        ({"age": 17}, Status.UNAVAILABLE, ("ENTRY_AGE_OUTSIDE_PRODUCT",)),
        ({"age": 66}, Status.UNAVAILABLE, ("ENTRY_AGE_OUTSIDE_PRODUCT",)),
        ({"age": 65, "term_years": 15}, Status.UNAVAILABLE, ("MATURITY_AGE_EXCEEDED",)),
        ({"cover_amount": 99_999}, Status.UNAVAILABLE, ("COVER_OUTSIDE_PRODUCT",)),
        (
            {"cover_amount": 100_001},
            Status.UNAVAILABLE,
            ("COVER_INCREMENT_NOT_SUPPORTED",),
        ),
        ({"cover_amount": 10_050_000}, Status.UNAVAILABLE, ("COVER_OUTSIDE_PRODUCT",)),
        (
            {**COMPLETE, "age": 18, "cover_amount": 100_000, "term_years": 5},
            Status.ELIGIBLE,
            (),
        ),
        (
            {**COMPLETE, "age": 65, "cover_amount": 5_000_000, "term_years": 10},
            Status.ELIGIBLE,
            (),
        ),
        (
            {**CORE, "cover_amount": 5_050_000},
            Status.REFERRAL_REQUIRED,
            ("COVER_MANUAL_REVIEW",),
        ),
        (
            {"health_disclosure": "yes"},
            Status.INFORMATION_REQUIRED,
            ("PRODUCT_FACTS_REQUIRED",),
        ),
        (
            {**CORE, "tobacco": "not_sure", "health_disclosure": None},
            Status.INVALID_REQUEST,
            ("INVALID_HEALTH_DISCLOSURE",),
        ),
    ],
)
def test_decision_boundaries(
    release: Release, facts: dict, status: Status, reasons: tuple
) -> None:
    result = evaluate_eligibility(request(facts), release, AS_OF)
    assert (result.status, result.reason_codes) == (status, reasons)


def test_release_is_pinned_and_checks_all_payloads(release_directory: Path) -> None:
    with pytest.raises(ReleaseError):
        load_release(release_directory, expected_manifest_sha256="0" * 64)
    (release_directory / "pricing.json").write_bytes(b"{}")
    with pytest.raises(ReleaseError):
        load_release(release_directory, expected_manifest_sha256=MANIFEST_DIGEST)


def test_release_window_is_inclusive_then_exclusive(release: Release) -> None:
    for valuation_date in (date(2026, 1, 1), date(2027, 12, 31)):
        result = evaluate_eligibility(request(COMPLETE), release, valuation_date)
        assert result.status == Status.ELIGIBLE
    for valuation_date in (date(2025, 12, 31), date(2028, 1, 1)):
        result = evaluate_eligibility(request(COMPLETE), release, valuation_date)
        assert result.status == Status.TECHNICAL_ERROR
    assert (
        evaluate_eligibility(request(COMPLETE), None, AS_OF).status
        == Status.TECHNICAL_ERROR
    )
