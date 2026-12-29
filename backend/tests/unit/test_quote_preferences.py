from datetime import UTC, date, datetime, timedelta
from unittest.mock import MagicMock
from uuid import UUID

import pytest

from app import life_api, quote_preferences

SESSION = UUID("7e357d75-870b-4acc-95e5-f364da947c56")
REVISION = UUID("4a82b4d2-6d9c-45f0-9958-b89a42a82923")
PREVIOUS = UUID("2eabbe4b-95c7-451f-88cd-6adf32470ae9")
REQUEST = UUID("c87f9019-d45b-4713-b82a-fc335d46c04c")
WORKSPACE = UUID("1fc799ee-840f-4ffe-9e01-b4f0805b36f6")
TODAY = date(2026, 12, 29)
VALID = {
    "snapshot_version": 3,
    "status": "QUOTED",
    "expiry": (TODAY + timedelta(days=1)).isoformat(),
    "inputs_current": True,
}


@pytest.fixture
def query(monkeypatch):
    cursor = MagicMock()
    connection = MagicMock()
    connection.__enter__.return_value.cursor.return_value.__enter__.return_value = (
        cursor
    )
    monkeypatch.setattr(quote_preferences, "_connect", lambda: connection)
    monkeypatch.setattr(
        quote_preferences,
        "_scope",
        lambda *_args, **_kwargs: (None, {"workspace_version": 3}),
    )
    monkeypatch.setattr(life_api, "utc_valuation_date", lambda: TODAY)
    return cursor


def event(*, request=REQUEST, revision=REVISION, expected=None):
    return {
        "reference": WORKSPACE,
        "revision_id": revision,
        "actor_adviser_id": "owner",
        "selected_at": datetime(2026, 12, 29, tzinfo=UTC),
        "request_id": request,
        "expected_preference": expected,
    }


def inserted(cursor):
    return sum(
        "INSERT INTO quote_preference" in call.args[0]
        for call in cursor.execute.call_args_list
    )


@pytest.mark.parametrize(
    "changed",
    [
        {"expiry": TODAY.isoformat()},
        {"expiry": None},
        {"status": "INFORMATION_REQUIRED"},
        {"snapshot_version": 2},
        {"inputs_current": False},
    ],
)
def test_read_withholds_ineligible_preference(query, changed):
    query.execute.return_value.fetchone.side_effect = [event(), {**VALID, **changed}]
    assert quote_preferences.read("owner", WORKSPACE, SESSION) == {
        "version": REQUEST,
        "current": None,
        "valuation_date": TODAY,
    }
    assert inserted(query) == 0


def test_reads_empty_preference(query):
    query.execute.return_value.fetchone.return_value = None
    assert quote_preferences.read("owner", WORKSPACE, SESSION)["version"] is None


def test_select_records_one_event_and_returns_reference(query):
    query.execute.return_value.fetchone.side_effect = [VALID, None, None, event()]
    result = quote_preferences.select(
        "owner", WORKSPACE, SESSION, REVISION, REQUEST, None
    )
    assert result["current"]["reference"] == WORKSPACE
    assert result["current"]["actor_adviser_id"] == "owner"
    assert result["version"] == REQUEST
    assert inserted(query) == 1


def test_matching_replay_and_already_selected_revision_do_not_insert(query):
    latest = event()
    query.execute.return_value.fetchone.side_effect = [VALID, latest, latest]
    replay = quote_preferences.select(
        "owner", WORKSPACE, SESSION, REVISION, REQUEST, None
    )
    query.execute.return_value.fetchone.side_effect = [VALID, latest, None]
    unchanged = quote_preferences.select(
        "owner", WORKSPACE, SESSION, REVISION, PREVIOUS, REQUEST
    )
    assert replay == unchanged
    assert inserted(query) == 0


@pytest.mark.parametrize(
    "latest,replay",
    [
        (event(request=PREVIOUS), event()),
        (event(), event(revision=WORKSPACE)),
        (event(), event(expected=PREVIOUS)),
        (event(request=PREVIOUS), None),
    ],
)
def test_stale_selection_does_not_insert(query, latest, replay):
    query.execute.return_value.fetchone.side_effect = [VALID, latest, replay]
    with pytest.raises(quote_preferences.PreferenceConflict):
        quote_preferences.select("owner", WORKSPACE, SESSION, REVISION, REQUEST, None)
    assert inserted(query) == 0


def test_unknown_candidate_is_hidden(query):
    query.execute.return_value.fetchone.return_value = None
    with pytest.raises(quote_preferences.WorkspaceNotFound):
        quote_preferences.select("owner", WORKSPACE, SESSION, REVISION, REQUEST, None)
