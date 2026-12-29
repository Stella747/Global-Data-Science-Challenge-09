"""Chat fixes from the 1 Dec evaluation run (app logs plus the same questions asked live).

Before: sea and region names were read as unknown countries; "need protection most" listed the most
protected countries; fishing questions were answered "fishing data is not available" (stale ontology);
"how many protected areas" gave km2 instead of a count; "show the fishing layer" said GFW had no data.
"""
import json
import re
from pathlib import Path

import pytest

from backend.agents import orchestrator as o
from backend.services import chat
from backend.services.chat import rules
from backend.services.query_engine import call, data_access as da

ROOT = Path(__file__).resolve().parents[2]


def _geo_built():
    try:
        from backend.core import geo_regions
        return bool(geo_regions.catalog())
    except Exception:  # noqa: BLE001
        return False


needs_geo = pytest.mark.skipif(not _geo_built(), reason="geo regions not built")


def _stats_built():
    try:
        return bool(da.load_country_stats().get("countries"))
    except Exception:  # noqa: BLE001
        return False


needs_stats = pytest.mark.skipif(not _stats_built(), reason="country_stats.json not built")


# ------------------------------------------------------------------ seas and regions

@needs_geo
@pytest.mark.parametrize("question,region,intent", [
    ("Where are the protection gaps in the Mediterranean Sea?", "sea-mediterranean-sea", "regional_biodiversity_risk"),
    ("Which important areas in the Mediterranean are not protected?", "sea-mediterranean-sea", "threatened_habitats"),
    ("Which areas in the Mediterranean need protection most?", "sea-mediterranean-sea", "threatened_habitats"),
    ("How protected is the Baltic Sea?", "sea-baltic-sea", "regional_biodiversity_risk"),
    ("Is the Coral Sea protected?", "sea-coral-sea", "regional_biodiversity_risk"),
    ("how protected is Melanesia", "un-melanesia", "regional_biodiversity_risk"),
    ("gaps in the South China Sea", "sea-south-china-sea", "regional_biodiversity_risk"),
])
def test_sea_and_region_questions_go_to_the_regional_analysis(question, region, intent):
    assert o.extract_scope(question)["geo_region"]["id"] == region
    assert o.classify(question, use_llm=False) == (intent, "keywords:geo-region")


@needs_geo
@pytest.mark.parametrize("question,expected", [
    ("How protected is Fiji?", ("map_chat", "chat-rules:country_summary")),
    ("gaps in Fiji", ("map_chat", "chat-rules:gap_summary")),
    ("How protected is New Zealand?", ("map_chat", "chat-rules:country_summary")),
    ("zoom to the Mediterranean", ("map_chat", "chat-rules:zoom_country")),
    ("Show me the Mediterranean Sea", ("map_chat", "chat-rules:zoom_country")),
    ("Compare Fiji and Tonga", ("map_chat", "chat-rules:compare")),
    ("What regions have the highest biodiversity risk?", ("regional_biodiversity_risk", "keywords")),
    # a country whose name also starts a UN region ("Australia and New Zealand") stays a country
    ("Show only IMMA in Australia", ("map_chat", "chat-rules:filter_datasets")),
    ("How protected is Australia?", ("map_chat", "chat-rules:country_summary")),
    # how to use the page stays with the team's how_to intent (6 Dec)
    ("How do I see gaps in the Mediterranean?", ("map_chat", "chat-rules:how_to")),
])
def test_countries_and_map_moves_keep_their_route(question, expected):
    assert o.classify(question, use_llm=False) == expected


@needs_geo
def test_a_name_prefix_is_not_a_different_sea():
    # "Coral Triangle" is not the Coral Sea; it is not a region we have, so the reply says what works.
    assert "geo_region" not in o.extract_scope("What are the biggest protection gaps in the Coral Triangle?")
    reply = chat.answer("What are the biggest protection gaps in the Coral Triangle?")["reply"]
    assert "sea area or UN region" in reply and "Celebes Sea" in reply


def test_status_answer_leads_with_the_asked_region():
    result = {"summary": "Highest-ranked: Solomon Sea - threat score 6.7/10.", "location": "Solomon Sea",
              "threat_score": 6.7, "confidence": 0.9,
              "ranking": [{"id": "sea-solomon-sea", "threat_score": 6.7, "confidence": 0.9, "risk_factors": ["x"]},
                          {"id": "sea-coral-sea", "threat_score": 4.6, "confidence": 0.8,
                           "risk_factors": ["100% of important-area extent is outside MPAs/OECMs",
                                            "2 of 4 important sites entirely unprotected",
                                            "Human activity pressure not assessed (no data yet)"]}],
              "map": {"commands": {"select_geo_region": "sea-solomon-sea"}}}
    region = {"id": "sea-coral-sea", "name": "Coral Sea"}
    out = o.lead_with_asked_region(result, "Is the Coral Sea protected?", region)
    assert out["summary"].startswith("Coral Sea as a whole: threat score 4.6/10; 100% of important-area extent")
    assert "not assessed" not in out["summary"].split("Highest-ranked")[0]
    assert out["summary"].endswith("Highest-ranked: Solomon Sea - threat score 6.7/10.")  # the analysis follows
    assert out["map"]["commands"]["select_geo_region"] == "sea-coral-sea" and out["location"] == "Coral Sea"
    assert (out["threat_score"], out["confidence"]) == (4.6, 0.8)  # the header matches the asked region
    # a gap or ranking question keeps the ranking first; a region missing from the ranking changes nothing
    assert o.lead_with_asked_region(result, "Where are the gaps in the Coral Sea?", region) is result
    assert o.lead_with_asked_region(result, "Is the Coral Sea protected?", {"id": "sea-x", "name": "X"}) is result


# ------------------------------------------------------------------ rankings, counts, fishing

def test_need_protection_most_ranks_the_least_protected_first():
    got = rules.interpret("Which countries need protection most?", {})
    assert got.intent == "rank_countries" and got.params["order"] == "asc"
    assert rules.interpret("Which countries are the most protected?", {}).params["order"] == "desc"


@needs_stats
@pytest.mark.parametrize("message", ["How many marine protected areas are there in total?", "How many protected areas are there?",
                                     "how many KBAs are there", "total number of MPAs"])
def test_how_many_gives_record_counts(message):
    from backend.core.ground_truth import stats_summary
    out = chat.answer(message)
    s = stats_summary()
    assert out["intent"] == "count_records" and f"{s['total_record_count']:,} records" in out["reply"]
    assert f"{s['sources']['kba']:,} KBA" in out["reply"]


@needs_stats
def test_how_many_in_a_country_uses_the_card_counts():
    counts = da.load_country_stats()["countries"]["FJI"]["datasets"]
    reply = chat.answer("how many KBAs in Fiji")["reply"]
    assert f"{counts['KBA']} KBA" in reply and f"{sum(counts.values())} in all" in reply


@needs_stats
def test_fishing_ranking_by_country_matches_the_stats():
    stats = da.load_country_stats()["countries"]
    top = max((c for c in stats.values() if c.get("fishing_hours_per_1000km2") is not None),
              key=lambda c: c["fishing_hours_per_1000km2"])
    out = chat.answer("Which countries have the highest fishing pressure?")
    assert out["intent"] == "fishing_ranking" and out["reply"].index(top["name"]) < 120
    assert "not available" not in out["reply"]


def _fishing_built():
    try:
        from backend.agents import data_collection as dc
        return dc.site_fishing(da.release_weeks()["latest"]) is not None
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _fishing_built(), reason="per-site fishing not built")
def test_fishing_ranking_by_area_is_measured_inside_and_not_tiny():
    from backend.services.query_engine import fishing_tools as ft
    d = call("fishing_pressure_ranking", {"by": "areas", "limit": 10})["data"]
    attrs = da.load_release_attributes(d["week"]).set_index("region_id")
    hours = [r["fishing_hours_per_km2"] for r in d["rows"]]
    assert hours == sorted(hours, reverse=True) and len(d["rows"]) == 10
    assert all(attrs.loc[r["region_id"], "area_km2"] >= ft.MIN_AREA_KM2 for r in d["rows"])
    out = chat.answer("Which areas face the highest fishing pressure?")
    assert out["intent"] == "fishing_ranking" and d["rows"][0]["name"] in out["reply"]
    assert out["offer"]["commands"][0]["action"] == "showLayers" and "GFW" in out["offer"]["commands"][0]["datasets"]
    assert "MPA" in out["offer"]["commands"][0]["datasets"]  # adds the layer, does not hide the others
    idn = call("fishing_pressure_ranking", {"country": "Indonesia"})["data"]
    assert all("IDN" in r["iso3"].split(";") for r in idn["rows"])
    assert call("fishing_pressure_ranking", {"by": "countries", "country": "FJI"})["error"]["code"] == "invalid_input"


def test_pressure_about_a_country_answers_for_that_country():
    assert rules.interpret("Tell me about fishing pressure in Indonesia", {}).intent == "country_summary"
    assert rules.interpret("pressure overview", {}).intent == "category_summary"


def test_isra_fishing_says_no_isra_data():
    assert "ISRA areas have no data yet" in chat.answer("Which ISRAs overlap with intense fishing activity?")["reply"]


def test_fishing_layer_is_not_called_empty():
    from backend.services.fishing_grid import grid_path
    reply = chat.answer("show the fishing layer")["reply"]
    if grid_path():
        assert "no data yet" not in reply


def test_ontology_and_agent_prompt_no_longer_say_fishing_is_missing():
    onto = json.loads((ROOT / "backend" / "config" / "ontology.json").read_text(encoding="utf-8"))
    texts = []
    for group in onto.values():
        if isinstance(group, dict):
            for items in group.values():
                if isinstance(items, list):
                    texts += [json.dumps(i) for i in items if i.get("id") in ("pressure", "GFW")]
    assert texts and not any(re.search(r"not available until|due in week 6", t) for t in texts)
    prompt = (ROOT / "backend" / "config" / "agent_prompt.md").read_text(encoding="utf-8")
    assert "fishing_pressure_ranking" in prompt and "dataset_counts" in prompt
