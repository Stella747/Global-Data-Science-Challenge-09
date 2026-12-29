"""Where to act next: important areas with little protection and high fishing pressure.

One row per important-area gap (scripts/build_gaps.py, gaps/week{N}.parquet) joined on
region_id with the per-site fishing table (scripts/build_agent_data.py,
agents/fishing_week{N}.parquet, Global Fishing Watch AIS 2024). Scored with the agents'
threat formula (backend/agents/risk_assessment.score) on two factors with equal weight:

    protection_gap   = pct_unprotected / 100
    fishing_pressure = f_fishing_pressure (log-scaled hours per km2, 0..1, see data_collection)
    priority         = 1 + 9 * (0.5 * protection_gap + 0.5 * fishing_pressure)     (1..10)

Sites without a fishing value (high seas, no AIS cells) are left out of the ranking and
counted, so a missing value can never push a site up. Gaps smaller than `min_gap_km2` are
left out too, so slivers do not crowd the list. Indicative only: AIS under-represents
small-scale fishing, and the gap is measured against WDPA protected areas (week N data).
"""
from __future__ import annotations

import math

import pandas as pd
from shapely.geometry import mapping as shapely_mapping

from backend.agents.risk_assessment import score
from backend.services.query_engine.data_access import geometry_bounds

WEIGHTS = {"protection_gap": 0.5, "fishing_pressure": 0.5}
FISHING_LEVELS = ((0.6, "high"), (0.3, "medium"), (0.0, "low"))  # f > threshold, first match
SCOPE_TEXT = {"site": "inside the area", "adjacent": "next to the area (no AIS cells inside)"}


def fishing_level(f: float | None) -> str | None:
    if f is None or (isinstance(f, float) and math.isnan(f)):
        return None
    if f <= 0:
        return "none recorded"
    for threshold, label in FISHING_LEVELS:
        if f > threshold:
            return label
    return "low"


def _fmt_km2(v: float) -> str:
    return f"{v:,.0f} km2" if v >= 10 else f"{v:,.1f} km2"


def reason(row: dict) -> str:
    """One plain sentence built only from the row's own values."""
    parts = [f"{row['pct_unprotected']:.0f}% unprotected ({_fmt_km2(row['gap_km2'])} gap)"]
    level = row["fishing_level"]
    if level == "none recorded":
        parts.append("no AIS fishing recorded")
    else:
        gear = row.get("main_gear")
        gear_text = f", mostly {str(gear).replace('_', ' ')}" if gear and gear != "fishing" else ""
        where = SCOPE_TEXT.get(row.get("fishing_scope") or "", "")
        parts.append(
            f"{level} fishing pressure ({row['fishing_hours_per_km2']:.2f} AIS hours per km2 in 2024"
            f"{gear_text}{', ' + where if where else ''})"
        )
    return "; ".join(parts) + "."


def rank(gaps: pd.DataFrame, fishing: pd.DataFrame, *, types: set[str] | None = None,
         iso3_codes: set[str] | None = None, min_gap_km2: float = 1.0, limit: int = 10,
         with_geometry: bool = False) -> dict:
    """Rank gap rows by priority. `gaps` needs region_id, dataset, name, iso3, area_km2, gap_km2,
    pct_unprotected (geometry optional); `fishing` needs region_id, fishing_hours_per_km2,
    main_gear, fishing_scope, f_fishing_pressure. Returns {"items", "matched", "ranked", "left_out"}."""
    g = gaps
    if types:
        g = g[g["dataset"].str.upper().isin({t.upper() for t in types})]
    if iso3_codes:
        g = g[g["iso3"].fillna("").map(
            lambda s: not iso3_codes.isdisjoint(t.strip().upper() for t in str(s).split(";"))).astype(bool)]
    matched = len(g)
    small = g["gap_km2"] < min_gap_km2
    g = g[~small]
    cols = ["region_id", "fishing_hours_per_km2", "main_gear", "fishing_scope", "f_fishing_pressure"]
    j = g.merge(fishing[cols].drop_duplicates("region_id"), on="region_id", how="left")
    no_fishing = j["f_fishing_pressure"].isna()
    j = j[~no_fishing].copy()

    scores = [score({"protection_gap": p / 100.0, "fishing_pressure": f}, WEIGHTS)[0]
              for p, f in zip(j["pct_unprotected"], j["f_fishing_pressure"])]
    j["priority"] = scores
    j = j.sort_values(["priority", "gap_km2"], ascending=[False, False], kind="mergesort")
    top = j.head(limit)

    items = []
    for rank_no, (_, r) in enumerate(top.iterrows(), start=1):
        row = {
            "rank": rank_no,
            "region_id": r["region_id"],
            "dataset": r["dataset"],
            "name": r["name"],
            "iso3": r["iso3"],
            "area_km2": round(float(r["area_km2"]), 1),
            "gap_km2": round(float(r["gap_km2"]), 1),
            "pct_unprotected": round(float(r["pct_unprotected"]), 2),
            "fishing_hours_per_km2": round(float(r["fishing_hours_per_km2"]), 3),
            "fishing_factor": round(float(r["f_fishing_pressure"]), 3),
            "fishing_level": fishing_level(float(r["f_fishing_pressure"])),
            "fishing_scope": r["fishing_scope"],
            "main_gear": r["main_gear"] if isinstance(r["main_gear"], str) else None,
            "priority": r["priority"],
        }
        # Hugs areas across the 180th meridian (east may be above 180; the map accepts it).
        bbox = geometry_bounds(r["geometry"]) if "geometry" in top.columns else None
        if bbox:
            row["bbox"] = bbox
        row["reason"] = reason(row)
        items.append(row)
    out = {}
    if with_geometry and "geometry" in top.columns:
        # The gap shapes (already simplified by build_gaps.py), for highlighting on the map.
        out["geojson"] = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"rank": i["rank"], "name": i["name"], "region_id": i["region_id"]},
             "geometry": shapely_mapping(geom)}
            for i, geom in zip(items, top["geometry"]) if geom is not None and not geom.is_empty]}
    return {
        **out,
        "items": items,
        "matched": int(matched),
        "ranked": int(len(j)),
        "left_out": {"small_gap": int(small.sum()), "no_fishing_data": int(no_fishing.sum())},
    }
