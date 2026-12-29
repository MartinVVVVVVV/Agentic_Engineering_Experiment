import asyncio
from types import SimpleNamespace

import httpx
import pytest

from app.adviser_access import require_adviser
from app.main import app


@pytest.mark.parametrize(
    ("grant", "expected"),
    [("[]", 403), ('["somebody-else"]', 403), ('["reviewer",42]', 403)],
)
def test_experiment_audit_and_measures_require_explicit_grant(
    monkeypatch, grant, expected
):
    monkeypatch.setenv("ADVISOR_EXPERIMENT_REVIEWERS", grant)
    monkeypatch.setitem(
        app.dependency_overrides,
        require_adviser,
        lambda: SimpleNamespace(adviser_id="reviewer"),
    )

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://advisorone.test"
        ) as client:
            for path in ("audit", "measures"):
                response = await client.get(f"/api/v1/experiment/{path}")
                assert response.status_code == expected
                assert response.headers["cache-control"] == "no-store"

    asyncio.run(exercise())


def test_reviewer_only_gets_safe_measure_and_audit_fields(monkeypatch):
    from unittest.mock import MagicMock

    from app import experiment_evidence

    monkeypatch.setenv("ADVISOR_EXPERIMENT_REVIEWERS", '["reviewer"]')
    conn = MagicMock()
    cursor = conn.__enter__.return_value.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(experiment_evidence, "_connect", lambda: conn)
    evidence = {
        "actor": "reviewer",
        "action": "quote_revision",
        "scope": "owned",
        "reference": "revision",
        "occurred_at": "2026-12-29T00:00:00Z",
    }
    cursor.execute.return_value.fetchall.side_effect = [
        [evidence] * 21,
        [{"outcome": "QUOTED", "total": 2, "samples": 1, "mean": 12.0}],
    ]
    cursor.execute.return_value.fetchone.return_value = {
        "touches": 1,
        "elapsed_minutes": 8,
    }
    monkeypatch.setitem(
        app.dependency_overrides,
        require_adviser,
        lambda: SimpleNamespace(adviser_id="reviewer"),
    )

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://advisorone.test"
        ) as client:
            audit = await client.get("/api/v1/experiment/audit")
            measures = await client.get("/api/v1/experiment/measures")
            for response in (audit, measures):
                assert response.status_code == 200
                assert response.headers["cache-control"] == "no-store"
            assert audit.json() == {"events": [evidence] * 20, "next_offset": 20}
            assert measures.json()["outcomes"]["quoted"] == 2
            assert measures.json()["evaluation_latency_ms"]["quoted"] == {
                "samples": 1,
                "mean": 12,
            }
            assert measures.json()["support"] == {"touches": 1, "elapsed_minutes": 8}
            assert "reference" not in measures.json()

    asyncio.run(exercise())
    assert cursor.execute.call_args_list[0].args[1] == ("reviewer", "reviewer", 0)
    assert cursor.execute.call_args_list[1].args[1] == ("reviewer",)
    assert cursor.execute.call_args_list[2].args[1] == ("reviewer",)
