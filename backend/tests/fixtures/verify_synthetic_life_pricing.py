"""Recalculate the AE-11 synthetic review fixtures from the approved release."""

import csv
import hashlib
import io
import json
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ARCHIVE = (
    HERE.parents[2]
    / "docs/product/life-quote-engine/AdvisorOne-Life-Quote-Engine-v0.1.zip"
)


def verified_payloads(fixtures: dict) -> tuple[dict, dict[str, bytes]]:
    root = f"advisorone-life-quote-v0.1/data/life_quote/{fixtures['release_id']}/"
    with ZipFile(ARCHIVE) as bundle:
        manifest_bytes = bundle.read(root + "manifest.json")
        if hashlib.sha256(manifest_bytes).hexdigest() != fixtures["manifest_sha256"]:
            raise SystemExit("Unexpected release manifest digest")
        manifest = json.loads(manifest_bytes)
        payloads = {}
        for name, digest in manifest["files_sha256"].items():
            payloads[name] = bundle.read(root + name)
            if hashlib.sha256(payloads[name]).hexdigest() != digest:
                raise SystemExit(f"Release digest mismatch for {name}")
    return manifest, payloads


def price_cents(facts: dict, pricing: dict, mortality: dict[int, Fraction]) -> int:
    discount = 1 / (1 + Fraction(pricing["monthly_discount_rate"]))
    lapse = Fraction(pricing["monthly_lapse_probability"])
    risk_factor = Fraction(pricing["tobacco_factors"][facts["tobacco"]]) * Fraction(
        pricing["occupation_factors"][facts["occupation"]]
    )
    survival = discount_factor = Fraction(1)
    annuity = claims = Fraction(0)
    for month in range(facts["term_years"] * 12):
        death = mortality[facts["age"] + month // 12] * risk_factor
        exposure = survival * discount_factor
        annuity += exposure
        claims += facts["cover_amount"] * death * exposure * discount
        survival *= (1 - death) * (1 - lapse)
        discount_factor *= discount
    costs = (
        claims
        + Fraction(pricing["initial_acquisition_expense"])
        + annuity * Fraction(pricing["monthly_admin_expense"])
    )
    net_fraction = (
        1
        - Fraction(pricing["premium_expense_fraction"])
        - Fraction(pricing["margin_fraction"])
    )
    premium = max(
        Fraction(pricing["minimum_monthly_premium"]), costs / (annuity * net_fraction)
    )
    return int(premium * 100 + Fraction(1, 2))


def main() -> None:
    fixtures = json.loads((HERE / "synthetic_life_pricing.json").read_text())
    manifest, payloads = verified_payloads(fixtures)
    pricing = json.loads(payloads["pricing.json"])
    mortality = {
        int(row["attained_age"]): Fraction(
            int(row["monthly_deaths_per_million"]), 1_000_000
        )
        for row in csv.DictReader(io.StringIO(payloads["mortality.csv"].decode()))
    }
    valuation_date = date.fromisoformat(fixtures["valuation_date"])
    release_start = date.fromisoformat(manifest["effective_from"])
    release_end = date.fromisoformat(manifest["effective_until_exclusive"])
    validity = timedelta(days=json.loads(payloads["product.json"])["valid_days"])
    if not release_start <= valuation_date < release_end:
        raise SystemExit("Fixture valuation date is outside the release window")
    if (
        min(valuation_date + validity, release_end).isoformat()
        != fixtures["valid_until_exclusive"]
    ):
        raise SystemExit("Fixture validity mismatch")
    for case in fixtures["cases"]:
        result = price_cents(
            fixtures["defaults"] | case["overrides"], pricing, mortality
        )
        if result != case["expected_cents"]:
            raise SystemExit(
                f"{case['id']}: expected {case['expected_cents']}, got {result}"
            )
        print(f"{case['id']}: {result} ZAR cents")
    print(f"Verified {len(payloads)} release files and {len(fixtures['cases'])} prices")


if __name__ == "__main__":
    main()
