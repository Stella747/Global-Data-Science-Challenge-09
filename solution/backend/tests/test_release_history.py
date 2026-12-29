"""What each weekly release added (1 Dec): Tool country_releases, its route, the chat intent and
the country card section. Data tests use the built files (skipped when they are missing)."""
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.services import query_engine as qe
from backend.services.chat import rules
from backend.services.query_engine import data_access as da
from backend.services.query_engine import history_tools

ROOT = Path(__file__).resolve().parents[2]


def _built():
    try:
        return bool(da.release_weeks()["weeks"]) and bool(da.load_country_stats().get("countries"))
    except Exception:  # noqa: BLE001
        return False


needs_data = pytest.mark.skipif(not _built(), reason="weekly releases or country_stats.json not built")


@needs_data
def test_tool_matches_the_country_card_and_the_manifest():
    env = qe.call("country_releases", {"country": "Fiji"})
    assert env["ok"], env
    d = env["data"]
    stats = da.load_country_stats()["countries"]["FJI"]
    weeks = da.release_weeks()["weeks"]
    assert [w["week"] for w in d["weeks"]] == [w["week"] for w in weeks]
    added = {ds: n for w in d["weeks"] for ds, n in w["added_in_waters"].items()}
    assert added == {k: v for k, v in stats["datasets"].items() if k != "MPATLAS"}  # same numbers as the card
    first = {}
    for w in weeks:
        for ds in w["datasets"]:
            first.setdefault(ds, w["week"])
    for w in d["weeks"]:
        assert w["new_datasets"] == sorted(ds for ds, fw in first.items() if fw == w["week"])
    assert d["pct_protected"] == stats["pct_protected"] and d["iso3"] == "FJI"
    assert env["flags"]["imma_derived"] == (stats["datasets"].get("IMMA", 0) > 0)


@needs_data
def test_wdpa_change_is_measured_not_assumed(monkeypatch):
    d = qe.call("country_releases", {"country": "FJI"})["data"]
    counts = {w["wdpa_records"] for w in d["weeks"]}
    assert d["wdpa_changed"] is (len(counts) > 1)
    # A release with different WDPA records is reported as a change.
    real = history_tools._wdpa_records
    monkeypatch.setattr(history_tools, "_wdpa_records", lambda week, codes: real(week, codes) + (5 if week == 2 else 0))
    assert qe.call("country_releases", {"country": "FJI"})["data"]["wdpa_changed"] is True


@needs_data
def test_territories_and_errors():
    assert qe.call("country_releases", {"country": "New Caledonia"})["data"]["iso3"] == "FRA"
    assert qe.call("country_releases", {"country": "Zzzzland"})["error"]["code"] == "not_found"
    assert qe.call("country_releases", {})["error"]["code"] == "invalid_input"


@needs_data
def test_route_returns_the_tool_data():
    from backend.api.main import app
    c = TestClient(app)
    r = c.get("/stats/country/fji/releases")
    assert r.status_code == 200 and r.json() == qe.call("country_releases", {"country": "FJI"})["data"]
    assert c.get("/stats/country/ZZZ/releases").status_code == 404
    assert c.get("/stats/country/1x/releases").status_code == 422
    assert c.get("/stats/country/FJI").status_code == 200  # the card route is unchanged


@pytest.mark.parametrize("message,filters", [
    ("What changed in Fiji?", None), ("what's new for Tonga", None), ("Fiji since week 1", None),
    ("What is new in New Zealand?", None), ("what changed here", {"country": "FJI"}),
    ("Show the release history of France", None),
])
def test_rules_route_change_questions(message, filters):
    got = rules.interpret(message, filters or {})
    assert got.intent == "country_releases", (message, got)


@pytest.mark.parametrize("message,intent", [
    ("How protected is Fiji this week?", "country_summary"), ("How protected is New Zealand?", "country_summary"),
    ("compare Fiji and Tonga", "compare"), ("Show gaps for KBA in Fiji", "show_gaps"),
    ("Which countries are below 10% protected?", "query_countries"),
])
def test_other_questions_keep_their_intent(message, intent):
    assert rules.interpret(message, {}).intent == intent


@needs_data
def test_reply_uses_only_tool_numbers():
    from backend.services import chat
    d = qe.call("country_releases", {"country": "FJI"})["data"]
    out = chat.answer("What changed in Fiji?")
    assert out["intent"] == "country_releases" and out["tools"] == ["country_releases"]
    for w in d["weeks"]:
        for ds, n in w["added_in_waters"].items():
            assert f"week {w['week']} added {n:,} " in out["reply"]
    assert "Week 4 data, indicative only." in out["reply"] or "data, indicative only." in out["reply"]
    assert out["table"]["rows"][0][0] == str(d["weeks"][0]["week"])
    assert "1 IMMAs" not in chat.answer("what's new for Tonga")["reply"]


def test_country_card_has_the_folded_section():
    js = re.sub(r"//.*", "", (ROOT / "frontend" / "js" / "statsPanel.js").read_text(encoding="utf-8"))
    assert 'el("summary", "", "What each release added")' in js
    assert "/releases`" in js and 'addEventListener("toggle"' in js  # fetched on first open only
    assert "innerHTML" not in js
