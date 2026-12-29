"""Fishing pressure rankings and record counts (1 Dec, evaluation run).

`fishing_pressure_ranking`  where AIS fishing is highest: important areas (per-site table
                            agents/fishing_week{N}.parquet, Global Fishing Watch 2024, hours per km2)
                            or countries (country_stats.json fishing_hours_per_1000km2, pressure_level).
`dataset_counts`            how many records each dataset has: worldwide from the graded ground
                            truth (/stats/summary), or in one country's waters (the country card's
                            `datasets`, EEZ overlay).

Every number returned is a value read from those files or a count of their rows.
"""
from __future__ import annotations

from backend.services.query_engine import data_access as da
from backend.services.query_engine.registry import ToolError, ToolResult, ToolSpec, register
from backend.services.query_engine.resolve import load_stats, resolve_country, stats_source

IMPORTANT = ("EBSA", "IMMA", "KBA", "ISRA")
GFW_NOTE = ("Global Fishing Watch AIS apparent fishing effort, 2024. Indicative: AIS under-represents "
            "small-scale fishing.")
MAX_LIMIT = 20
MIN_AREA_KM2 = 100  # about one 0.1-degree cell; see fishing_pressure_ranking


def _site_fishing(week: int):
    from backend.agents import data_collection as dc  # lazy: the agents package is heavy

    return dc.site_fishing(week)


def _codes(iso3: str) -> set[str]:
    return {iso3} | set(da.territories_by_sovereign().get(iso3, ()))


def fishing_pressure_ranking(args: dict) -> ToolResult:
    by = args.get("by", "areas")
    limit = int(args.get("limit", 5))
    stats = load_stats()
    country = resolve_country(args["country"], stats) if args.get("country") else None

    if by == "countries":
        if country:
            raise ToolError("invalid_input", "A country ranking cannot be limited to one country.")
        rated = [(iso, c) for iso, c in stats.get("countries", {}).items()
                 if c.get("fishing_hours_per_1000km2") is not None]
        if not rated:
            raise ToolError("not_built", "Fishing pressure is not built yet (scripts/build_pressure.py).")
        rated.sort(key=lambda x: -x[1]["fishing_hours_per_1000km2"])
        rows = [{"rank": i + 1, "iso3": iso, "name": c.get("name"),
                 "fishing_hours_per_1000km2": c["fishing_hours_per_1000km2"], "pressure_level": c.get("pressure_level")}
                for i, (iso, c) in enumerate(rated[:limit])]
        year = next((c.get("pressure_year") for _, c in rated if c.get("pressure_year")), None)
        data = {"by": "countries", "rows": rows, "countries_rated": len(rated), "year": year,
                "note": GFW_NOTE, "week": stats.get("week")}
        return ToolResult(data, stats_source(stats), {"imma_derived": False})

    week = da.release_weeks()["latest"]
    fishing = _site_fishing(week) if week else None
    if fishing is None:
        raise ToolError("not_built", "Per-site fishing pressure is not built yet (scripts/build_agent_data.py).")
    attrs = da.load_release_attributes(week)
    sites = attrs[attrs["dataset"].isin(IMPORTANT)][["region_id", "name", "dataset", "iso3", "area_km2"]]
    if args.get("dataset"):
        sites = sites[sites["dataset"] == args["dataset"]]
    if country:
        codes = _codes(country.iso3)
        sites = sites[sites["iso3"].fillna("").map(
            lambda s: not codes.isdisjoint(t.strip().upper() for t in str(s).split(";"))).astype(bool)]
    j = sites.merge(fishing[["region_id", "fishing_hours_per_km2", "main_gear", "fishing_scope"]], on="region_id")
    j = j[j["fishing_scope"] == "site"]  # measured inside the area, not borrowed from next to it
    # Hours per km2 of a tiny area is dominated by one or two 0.1-degree cells (a port next to a
    # small coastal KBA gave 4,092 hours per km2), so only areas of at least MIN_AREA_KM2 are ranked.
    j = j[j["area_km2"] >= MIN_AREA_KM2]
    j = j.sort_values(["fishing_hours_per_km2", "area_km2"], ascending=[False, False], kind="mergesort")
    rows = []
    for i, r in enumerate(j.head(limit).itertuples(index=False)):
        rows.append({"rank": i + 1, "region_id": r.region_id, "name": r.name, "dataset": r.dataset, "iso3": r.iso3,
                     "fishing_hours_per_km2": round(float(r.fishing_hours_per_km2), 2),
                     "main_gear": r.main_gear if isinstance(r.main_gear, str) else None})
    data = {"by": "areas", "rows": rows, "areas_measured": int(len(j)), "year": 2024,
            "note": f"{GFW_NOTE} Areas of at least {MIN_AREA_KM2} km2 only.",
            "country": {"iso3": country.iso3, "name": country.name} if country else None, "week": week}
    return ToolResult(data, {"file": f"data/processed/agents/fishing_week{week}.parquet", "week": week},
                      {"imma_derived": any(r["dataset"] == "IMMA" for r in rows)})


register(ToolSpec(
    "fishing_pressure_ranking",
    "Where fishing pressure (Global Fishing Watch AIS fishing effort, 2024) is highest: important areas "
    "(EBSA, IMMA, KBA) by fishing hours per km2 measured inside the area, worldwide or in one country, or "
    "countries by fishing hours per 1,000 km2 of EEZ. Use for 'where is fishing highest' questions.",
    {"type": "object", "properties": {
        "by": {"type": "string", "enum": ["areas", "countries"]},
        "country": {"type": "string", "minLength": 2, "maxLength": 60},
        "dataset": {"type": "string", "enum": list(IMPORTANT)},
        "limit": {"type": "integer", "minimum": 1, "maximum": MAX_LIMIT}},
     "additionalProperties": False},
    fishing_pressure_ranking,
))


# ---------------------------------------------------------------- dataset_counts

GRADED_KEYS = {"wdpa_polygons": "WDPA", "wdpa_points": "WDPA", "ebsa": "EBSA", "imma": "IMMA", "kba": "KBA", "isra": "ISRA"}


def dataset_counts(args: dict) -> ToolResult:
    if args.get("country"):
        stats = load_stats()
        r = resolve_country(args["country"], stats)
        entry = stats.get("countries", {}).get(r.iso3)
        if entry is None:
            raise ToolError("not_found", f"No statistics for {r.iso3}.")
        counts = {k: int(v) for k, v in (entry.get("datasets") or {}).items()}
        data = {"scope": "country", "iso3": r.iso3, "name": r.name, "counts": counts,
                "total": sum(counts.values()), "note": "Areas in the country's waters (EEZ overlay).",
                "week": stats.get("week")}
        return ToolResult(data, stats_source(stats), {"imma_derived": counts.get("IMMA", 0) > 0})
    from backend.core.ground_truth import stats_summary

    s = stats_summary()
    counts: dict[str, int] = {}
    for key, n in s["sources"].items():
        ds = GRADED_KEYS.get(key, key.upper())
        counts[ds] = counts.get(ds, 0) + int(n)
    data = {"scope": "world", "counts": counts, "total": int(s["total_record_count"]),
            "wdpa_polygons": s["sources"].get("wdpa_polygons"), "wdpa_points": s["sources"].get("wdpa_points"),
            "note": "Records in the newest weekly release (WDPA = protected areas and OECMs, polygons plus points).",
            "week": da.release_weeks()["latest"]}
    return ToolResult(data, {"file": "data/processed/ground_truth.json", "generated_at": s["generated_at"]},
                      {"imma_derived": False})


register(ToolSpec(
    "dataset_counts",
    "How many records (areas) each dataset has: worldwide (protected areas WDPA, EBSA, IMMA, KBA and the total) "
    "or in one country's waters. Use for 'how many protected areas / KBAs are there' questions.",
    {"type": "object", "properties": {"country": {"type": "string", "minLength": 2, "maxLength": 60}},
     "additionalProperties": False},
    dataset_counts,
))
