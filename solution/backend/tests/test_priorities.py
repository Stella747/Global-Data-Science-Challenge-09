"""Where to act next (1 Dec): GET /priorities and the Explore card.

Service tests use small synthetic frames; the route test uses the built week files when
present (skipped otherwise), like the other data-route tests.
"""
import re
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st
from shapely.geometry import box

from backend.agents.risk_assessment import score
from backend.services import priorities as svc

ROOT = Path(__file__).resolve().parents[2]


def frames():
    gaps = gpd.GeoDataFrame({
        "region_id": ["KBA:1", "KBA:2", "EBSA:3", "IMMA:4", "KBA:5", "KBA:6"],
        "dataset": ["KBA", "KBA", "EBSA", "IMMA", "KBA", "KBA"],
        "name": ["High both", "Gap only", "Fishing only", "No fishing data", "Sliver", "Across 180"],
        "iso3": ["FJI", "FJI;TON", "NCL", "FJI", "FJI", "FJI"],
        "area_km2": [100.0, 200.0, 300.0, 400.0, 0.5, 50.0],
        "gap_km2": [100.0, 200.0, 30.0, 400.0, 0.5, 50.0],
        "pct_unprotected": [100.0, 100.0, 10.0, 100.0, 100.0, 100.0],
    }, geometry=[box(178, -18, 179, -17), box(170, -20, 171, -19), box(165, -22, 166, -21),
                 box(1, 1, 2, 2), box(3, 3, 3.01, 3.01),
                 box(179.5, -16, 180, -15).union(box(-180, -16, -179.5, -15))], crs="EPSG:4326")
    fishing = pd.DataFrame({
        "region_id": ["KBA:1", "KBA:2", "EBSA:3", "KBA:5", "KBA:6"],
        "fishing_hours_per_km2": [40.0, 0.0, 30.0, 5.0, 1.0],
        "main_gear": ["trawlers", None, "drifting_longlines", "fishing", "fishing"],
        "fishing_scope": ["site", "site", "adjacent", "site", "site"],
        "f_fishing_pressure": [0.9, 0.0, 0.8, 0.5, 0.2],
    })
    return gaps, fishing


def test_ranks_by_the_agents_formula_and_leaves_out_unknowns():
    gaps, fishing = frames()
    out = svc.rank(gaps, fishing)
    names = [i["name"] for i in out["items"]]
    assert names == ["High both", "Across 180", "Gap only", "Fishing only"]
    assert out["left_out"] == {"small_gap": 1, "no_fishing_data": 1} and out["matched"] == 6 and out["ranked"] == 4
    top = out["items"][0]
    assert top["priority"] == score({"protection_gap": 1.0, "fishing_pressure": 0.9}, svc.WEIGHTS)[0] == 9.5  # 1 + 9 x 0.95
    assert top["fishing_level"] == "high" and top["rank"] == 1
    assert top["reason"] == ("100% unprotected (100 km2 gap); high fishing pressure (40.00 AIS hours per km2 in 2024, "
                             "mostly trawlers, inside the area).")
    gap_only = next(i for i in out["items"] if i["name"] == "Gap only")
    assert gap_only["reason"] == "100% unprotected (200 km2 gap); no AIS fishing recorded."
    fish_only = next(i for i in out["items"] if i["name"] == "Fishing only")
    assert "drifting longlines" in fish_only["reason"] and "next to the area" in fish_only["reason"]


def test_bbox_hugs_areas_across_the_180th_meridian():
    gaps, fishing = frames()
    item = next(i for i in svc.rank(gaps, fishing)["items"] if i["name"] == "Across 180")
    w, s, e, n = item["bbox"]
    assert (w, e) == (179.5, 180.5) and e - w < 180


def test_filters_and_geometry():
    gaps, fishing = frames()
    assert [i["name"] for i in svc.rank(gaps, fishing, types={"ebsa"})["items"]] == ["Fishing only"]
    assert {i["name"] for i in svc.rank(gaps, fishing, iso3_codes={"TON"})["items"]} == {"Gap only"}
    assert svc.rank(gaps, fishing, iso3_codes={"ZZZ"})["items"] == []
    out = svc.rank(gaps, fishing, limit=2, with_geometry=True)
    assert len(out["items"]) == 2 and [f["properties"]["rank"] for f in out["geojson"]["features"]] == [1, 2]
    assert "geojson" not in svc.rank(gaps, fishing)
    assert len(svc.rank(gaps, fishing, min_gap_km2=0)["items"]) == 5


@settings(max_examples=150, deadline=None)
@given(st.lists(st.tuples(st.floats(0, 100), st.floats(0, 1), st.floats(1, 1e5)), min_size=1, max_size=30))
def test_priority_is_1_to_10_and_sorted(rows):
    n = len(rows)
    gaps = pd.DataFrame({"region_id": [f"KBA:{i}" for i in range(n)], "dataset": "KBA", "name": [f"S{i}" for i in range(n)],
                         "iso3": "FJI", "area_km2": [r[2] for r in rows], "gap_km2": [r[2] for r in rows],
                         "pct_unprotected": [r[0] for r in rows]})
    fishing = pd.DataFrame({"region_id": gaps["region_id"], "fishing_hours_per_km2": 1.0, "main_gear": None,
                            "fishing_scope": "site", "f_fishing_pressure": [r[1] for r in rows]})
    items = svc.rank(gaps, fishing, limit=50)["items"]
    assert len(items) == n
    pr = [i["priority"] for i in items]
    assert all(1 <= p <= 10 for p in pr) and pr == sorted(pr, reverse=True)
    assert [i["rank"] for i in items] == list(range(1, n + 1))


@pytest.mark.parametrize("f,label", [(None, None), (float("nan"), None), (0.0, "none recorded"), (0.1, "low"),
                                     (0.31, "medium"), (0.61, "high"), (1.0, "high")])
def test_fishing_levels(f, label):
    assert svc.fishing_level(f) == label


def _built():
    try:
        from backend.agents import data_collection as dc
        from backend.services.query_engine import data_access as da
        return dc.site_fishing(da.newest_gap_week()) is not None
    except Exception:  # noqa: BLE001
        return False


@pytest.mark.skipif(not _built(), reason="gap and per-site fishing files not built")
def test_route_on_the_built_data():
    from backend.api.main import app
    c = TestClient(app)
    d = c.get("/priorities?iso3=FJI&geometry=true").json()
    assert d["items"] and len(d["items"]) <= 10 and d["iso3"] == "FJI" and "Indicative" in d["method"]
    assert all("FJI" in i["iso3"].split(";") or i["iso3"] for i in d["items"])
    assert len(d["geojson"]["features"]) == len(d["items"])
    assert all(i["bbox"][2] - i["bbox"][0] <= 180 for i in d["items"])
    assert c.get("/priorities?iso3=1x").status_code == 422
    assert c.get("/priorities?limit=51").status_code == 422
    assert c.get("/priorities?iso3=ZZZ").json()["items"] == []


def test_route_is_registered_once_as_get():
    from backend.api.main import app
    found = [(r.path, tuple(sorted(r.methods))) for r in app.routes if getattr(r, "path", "") == "/priorities"]
    assert found == [("/priorities", ("GET",))]


def test_card_is_mounted_in_explore_and_wired():
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert html.count('id="priorities-panel"') == 1
    explore = html[html.index('id="tabpanel-explore"'):html.index('id="tabpanel-data"')]
    assert 'id="priorities-panel"' in explore
    app_js = (ROOT / "frontend" / "app.js").read_text(encoding="utf-8")
    assert app_js.count('import { initPrioritiesPanel } from "./js/prioritiesPanel.js";') == 1
    assert len(re.findall(r"^initPrioritiesPanel\(\);", app_js, re.M)) == 1
    assert app_js.index("initPrioritiesPanel();") < app_js.index("initTabsAndStart();")
    js = re.sub(r"//.*", "", (ROOT / "frontend" / "js" / "prioritiesPanel.js").read_text(encoding="utf-8"))
    assert "innerHTML" not in js and "root: scroller" in js  # loads when the card nears the sidebar's view
    assert 'executeCommand({ action: "zoomTo", bounds: item.bbox })' in js
    assert "IMMA_CITATION" in js and "not a recommendation" in js
