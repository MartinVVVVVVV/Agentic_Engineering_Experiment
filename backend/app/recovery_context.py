"""The trusted evaluation inputs that must still match for dependency retry."""

import os
from datetime import date
from hashlib import sha256


def upstream_context(dependency: str, valuation: date) -> dict:
    origin = os.getenv(f"ADVISOR_{dependency}_API_ORIGIN", "")
    return {
        "origin_fingerprint": sha256(origin.encode()).hexdigest(),
        "valuation_date": valuation.isoformat(),
        "schema_version": "1.0",
    }
