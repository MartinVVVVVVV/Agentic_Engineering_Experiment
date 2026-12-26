"""Trusted local release loader. Invalid or incomplete data never activates."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Context, Decimal, InvalidOperation, localcontext
from pathlib import Path
from types import MappingProxyType


class ReleaseError(ValueError):
    """Pricing release is not usable."""


FIELDS = (
    "age",
    "cover_amount",
    "term_years",
    "tobacco",
    "occupation",
    "health_disclosure",
    "hazardous_activity",
)
ENUMS = {
    "tobacco": ("no", "yes", "not_sure"),
    "occupation": ("office", "light_manual", "physical", "hazardous", "not_sure"),
    "health_disclosure": ("no", "yes", "not_sure"),
    "hazardous_activity": ("no", "yes", "not_sure"),
}
FILES = {
    "product.json",
    "pricing.json",
    "questions.json",
    "mortality.csv",
    "rules.json",
}


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = value
    return obj


def _reject_constant(_value):
    raise ValueError("Invalid JSON constant")


def strict_json(data: bytes | str):
    return json.loads(
        data, object_pairs_hook=_unique_object, parse_constant=_reject_constant
    )


@dataclass(frozen=True)
class Product:
    product_id: str
    currency: str
    entry_age_min: int
    entry_age_max: int
    maturity_age_max: int
    cover_min: int
    cover_max: int
    cover_increment: int
    auto_cover_max: int
    term_years: tuple[int, ...]
    valid_days: int


@dataclass(frozen=True)
class Pricing:
    monthly_discount_rate: Decimal
    monthly_lapse_probability: Decimal
    monthly_admin_expense: Decimal
    initial_acquisition_expense: Decimal
    premium_expense_fraction: Decimal
    margin_fraction: Decimal
    minimum_monthly_premium: Decimal
    tobacco_factors: Mapping[str, Decimal]
    occupation_factors: Mapping[str, Decimal]


@dataclass(frozen=True)
class Release:
    release_id: str
    digest: str
    start: date
    end: date
    product: Product
    pricing: Pricing
    questions: Mapping[str, str]
    referral_answers: Mapping[str, tuple[str, ...]]
    monthly_deaths_per_million: Mapping[int, int]


def _keys(value, expected):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise ValueError("Wrong release fields")
    return value


def _integer(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("Invalid release integer")
    return value


def _decimal(value, minimum, maximum):
    if not isinstance(value, str) or not re.fullmatch(r"\d{1,8}(?:\.\d{1,8})?", value):
        raise ValueError("Invalid decimal format")
    result = Decimal(value)
    if not Decimal(minimum) <= result <= Decimal(maximum):
        raise ValueError("Decimal outside allowed bounds")
    return result


def _product(obj):
    fields = set(Product.__dataclass_fields__)
    _keys(obj, fields)
    if obj["product_id"] != "SYN_TERM_LIFE" or obj["currency"] != "ZAR":
        raise ValueError("Unsupported product or currency")
    for name in ("entry_age_min", "entry_age_max", "maturity_age_max"):
        _integer(obj[name], 1, 120)
    for name in ("cover_min", "cover_max", "cover_increment", "auto_cover_max"):
        _integer(obj[name], 1, 100_000_000)
    _integer(obj["valid_days"], 1, 365)
    terms = obj["term_years"]
    if not isinstance(terms, list) or not terms:
        raise ValueError("No terms")
    for term in terms:
        _integer(term, 1, 60)
    if sorted(set(terms)) != terms:
        raise ValueError("Terms must be sorted and unique")
    if not obj["entry_age_min"] <= obj["entry_age_max"] < obj["maturity_age_max"]:
        raise ValueError("Invalid age limits")
    if obj["entry_age_max"] + min(terms) > obj["maturity_age_max"]:
        raise ValueError("No eligible term at maximum entry age")
    if not obj["cover_min"] <= obj["auto_cover_max"] <= obj["cover_max"]:
        raise ValueError("Invalid cover limits")
    if any(
        obj[name] % obj["cover_increment"]
        for name in ("cover_min", "auto_cover_max", "cover_max")
    ):
        raise ValueError("Cover limits must align with increments")
    return Product(**{**obj, "term_years": tuple(terms)})


def _pricing(obj):
    _keys(obj, Pricing.__dataclass_fields__)
    vals = {}
    for name in (
        "monthly_discount_rate",
        "monthly_lapse_probability",
        "premium_expense_fraction",
        "margin_fraction",
    ):
        vals[name] = _decimal(obj[name], "0", "0.5")
    for name in (
        "monthly_admin_expense",
        "initial_acquisition_expense",
        "minimum_monthly_premium",
    ):
        vals[name] = _decimal(obj[name], "0", "100000")
        if vals[name].as_tuple().exponent < -2:
            raise ValueError("Expense must be whole cents")
    if vals["premium_expense_fraction"] + vals["margin_fraction"] >= Decimal("0.95"):
        raise ValueError("Invalid premium loading")
    if vals["minimum_monthly_premium"] <= 0:
        raise ValueError("Invalid minimum premium")
    for field, keys in (
        ("tobacco_factors", {"no", "yes"}),
        ("occupation_factors", {"office", "light_manual", "physical"}),
    ):
        vals[field] = MappingProxyType(
            {k: _decimal(v, "0.1", "10") for k, v in _keys(obj[field], keys).items()}
        )
    return Pricing(**vals)


def _rules(obj):
    answers = _keys(_keys(obj, {"referral_answers"})["referral_answers"], ENUMS)
    mandatory = {
        "tobacco": {"not_sure"},
        "occupation": {"hazardous", "not_sure"},
        "health_disclosure": {"yes", "not_sure"},
        "hazardous_activity": {"yes", "not_sure"},
    }
    result = {}
    for field, values in answers.items():
        if not isinstance(values, list) or any(
            not isinstance(v, str) or v not in ENUMS[field] for v in values
        ):
            raise ValueError("Invalid referral answer")
        if len(values) != len(set(values)) or not mandatory[field].issubset(values):
            raise ValueError("Unsafe referral configuration")
        result[field] = tuple(values)
    return MappingProxyType(result)


def _mortality(raw, product, pricing):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if reader.fieldnames != ["attained_age", "monthly_deaths_per_million"]:
        raise ValueError("Unexpected mortality columns")
    table = {}
    for row in reader:
        if set(row) != set(reader.fieldnames) or any(
            not isinstance(v, str) or not re.fullmatch(r"\d{1,7}", v)
            for v in row.values()
        ):
            raise ValueError("Invalid mortality row")
        age = int(row["attained_age"])
        rate = int(row["monthly_deaths_per_million"])
        if age in table or not 0 < rate < 1_000_000:
            raise ValueError("Invalid mortality rate or duplicate age")
        table[age] = rate
    if set(table) != set(range(product.entry_age_min, product.maturity_age_max)):
        raise ValueError("Mortality table has missing or extra ages")
    for age in range(product.entry_age_min + 1, product.maturity_age_max):
        if table[age] < table[age - 1]:
            raise ValueError("Mortality must not fall with attained age")
    if (
        Decimal(max(table.values()))
        * max(pricing.tobacco_factors.values())
        * max(pricing.occupation_factors.values())
        >= 1_000_000
    ):
        raise ValueError("Adjusted mortality must be less than one")
    return MappingProxyType(table)


def load_release(path: Path, *, expected_manifest_sha256: str) -> Release:
    """Validate a manifest and every referenced file before returning immutable data.

    Distribute the expected manifest digest through trusted server configuration.
    """
    try:
        manifest_bytes = (path / "manifest.json").read_bytes()
        digest = hashlib.sha256(manifest_bytes).hexdigest()
        if digest != expected_manifest_sha256:
            raise ValueError("Untrusted release manifest")
        manifest = _keys(
            strict_json(manifest_bytes),
            {
                "release_id",
                "data_schema_version",
                "synthetic_only",
                "effective_from",
                "effective_until_exclusive",
                "files_sha256",
            },
        )
        release_id = manifest["release_id"]
        if (
            not isinstance(release_id, str)
            or not re.fullmatch(r"synthetic-[a-z0-9-]{1,64}", release_id)
            or release_id != path.name
        ):
            raise ValueError("Wrong release ID")
        if (
            manifest["synthetic_only"] is not True
            or manifest["data_schema_version"] != "1.0"
        ):
            raise ValueError("Unsupported release")
        start = date.fromisoformat(manifest["effective_from"])
        end = date.fromisoformat(manifest["effective_until_exclusive"])
        if start >= end:
            raise ValueError("Invalid release window")
        hashes = _keys(manifest["files_sha256"], FILES)
        raw = {name: (path / name).read_bytes() for name in sorted(FILES)}
        for name, content in raw.items():
            if hashlib.sha256(content).hexdigest() != hashes[name]:
                raise ValueError("Release hash mismatch")
        product = _product(strict_json(raw["product.json"]))
        with localcontext(Context(prec=40)):
            pricing = _pricing(strict_json(raw["pricing.json"]))
        questions = _keys(strict_json(raw["questions.json"]), FIELDS)
        if any(
            not isinstance(v, str) or not 1 <= len(v) <= 250 for v in questions.values()
        ):
            raise ValueError("Invalid question text")
        referrals = _rules(strict_json(raw["rules.json"]))
        with localcontext(Context(prec=40)):
            mortality = _mortality(raw["mortality.csv"], product, pricing)
        return Release(
            release_id,
            digest,
            start,
            end,
            product,
            pricing,
            MappingProxyType(questions),
            referrals,
            mortality,
        )
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        InvalidOperation,
        UnicodeError,
        csv.Error,
        RecursionError,
        OverflowError,
    ) as exc:
        raise ReleaseError("Synthetic pricing release failed validation") from exc
