from datetime import date
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from app import life_api, quote_revisions

WORKSPACE = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
SESSION = UUID("7e357d75-870b-4acc-95e5-f364da947c56")
SNAPSHOT = UUID("4a82b4d2-6d9c-45f0-9958-b89a42a82923")
REQUEST = UUID("c87f9019-d45b-4713-b82a-fc335d46c04c")
POINT = UUID("2eabbe4b-95c7-451f-88cd-6adf32470ae9")
ANSWERS = {"term_years": 5, "monthly_contribution": "1000.00"}
FACTS = {**ANSWERS, "confirmed_age": 35}
OUTCOME = {"status": "QUOTED", "quote": {"valid_until_exclusive": "2028-01-01"}}


@pytest.fixture
def cursor(monkeypatch):
    cursor = MagicMock()
    connection = MagicMock()
    connection.__enter__.return_value.cursor.return_value.__enter__.return_value = (
        cursor
    )
    monkeypatch.setattr(quote_revisions, "_connect", lambda: connection)
    monkeypatch.setattr(
        quote_revisions,
        "_scope",
        lambda *args, **kwargs: (
            {"product_id": "SYN_ENDOWMENT"},
            {"id": SNAPSHOT, "workspace_version": 3, "confirmed_age": 35},
        ),
    )
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: date(2027, 12, 31))
    return cursor


def test_replay_preserves_exact_source_and_does_not_write(cursor):
    saved = {
        "snapshot_version": 3,
        "facts": FACTS,
        "outcome": {**OUTCOME, "provenance": quote_revisions.ENDOWMENT_PROVENANCE},
    }
    cursor.execute.return_value.fetchone.side_effect = [{"id": POINT}, saved]
    attempt = quote_revisions.prepare_endowment(
        "owner", WORKSPACE, SESSION, SNAPSHOT, REQUEST, ANSWERS
    )
    assert attempt == quote_revisions.EndowmentAttempt(FACTS, 3, POINT, OUTCOME)
    cursor.execute.return_value.fetchone.side_effect = [saved]
    assert (
        quote_revisions.save_endowment(
            "owner", WORKSPACE, SESSION, REQUEST, attempt, OUTCOME
        )
        == OUTCOME
    )
    assert not any("INSERT" in call.args[0] for call in cursor.execute.call_args_list)


@pytest.mark.parametrize(
    "update",
    [
        {"snapshot_version": 2},
        {"facts": {}},
        {"outcome": {**OUTCOME, "provenance": {}}},
        {
            "outcome": {
                "status": "QUOTED",
                "quote": {"valid_until_exclusive": "2027-12-31"},
                "provenance": quote_revisions.ENDOWMENT_PROVENANCE,
            }
        },
    ],
)
def test_rejects_replay_when_trusted_context_no_longer_matches(cursor, update):
    saved = {
        "snapshot_version": 3,
        "facts": FACTS,
        "outcome": {**OUTCOME, "provenance": quote_revisions.ENDOWMENT_PROVENANCE},
    }
    cursor.execute.return_value.fetchone.side_effect = [
        {"id": POINT},
        {**saved, **update},
    ]
    with pytest.raises(quote_revisions.EvaluationStale):
        quote_revisions.prepare_endowment(
            "owner", WORKSPACE, SESSION, SNAPSHOT, REQUEST, ANSWERS
        )


def test_drops_response_after_a_concurrent_revision_or_snapshot_change(cursor):
    cursor.execute.return_value.fetchone.side_effect = [None, {"id": POINT}]
    with pytest.raises(quote_revisions.EvaluationStale):
        quote_revisions.save_endowment(
            "owner",
            WORKSPACE,
            SESSION,
            REQUEST,
            quote_revisions.EndowmentAttempt(FACTS, 3, None, None),
            OUTCOME,
        )
    with pytest.raises(quote_revisions.EvaluationStale):
        quote_revisions.save_endowment(
            "owner",
            WORKSPACE,
            SESSION,
            REQUEST,
            quote_revisions.EndowmentAttempt(FACTS, 2, POINT, None),
            OUTCOME,
        )
    with pytest.raises(quote_revisions.EvaluationStale):
        quote_revisions.prepare_endowment(
            "owner", WORKSPACE, SESSION, POINT, REQUEST, ANSWERS
        )
    assert not any("INSERT" in call.args[0] for call in cursor.execute.call_args_list)


def test_new_revision_keeps_external_provenance(cursor):
    cursor.execute.return_value.fetchone.side_effect = [None, None, None, None]
    attempt = quote_revisions.prepare_endowment(
        "owner", WORKSPACE, SESSION, SNAPSHOT, REQUEST, ANSWERS
    )
    assert (
        quote_revisions.save_endowment(
            "owner", WORKSPACE, SESSION, REQUEST, attempt, OUTCOME
        )
        == OUTCOME
    )
    query, params = cursor.execute.call_args.args
    assert "INSERT INTO quote_revision" in query
    assert params[-3].obj == FACTS
    assert params[-2].obj == {
        **OUTCOME,
        "provenance": quote_revisions.ENDOWMENT_PROVENANCE,
    }
