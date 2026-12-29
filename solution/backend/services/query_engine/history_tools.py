"""What each weekly release added for one country (1 Dec): Tool `country_releases`.

The weekly releases are cumulative: each adds datasets (week 2 EBSA, week 3 IMMA, week 4 KBA)
on top of the same protected-area records (WDPA). So the honest "change over time" is what
each release brought into a country's waters, plus whether its WDPA records changed.

  added per dataset   the country card's count "in its waters" (country_stats.json `datasets`,
                      EEZ overlay by scripts/build_stats.py), attributed to the first week the
                      dataset appears in (data/processed/manifest.json via release_weeks()).
  WDPA per week       records whose iso3 includes the country or one of its territories, per
                      weekly snapshot (attributes only, no geometry). Equal in every week means
                      the protected share has not changed between releases.

MPAtlas is not a weekly release dataset (it is added to every build) and is left out. Every
number returned is a value read from those files or a count of records.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache

from backend.services.query_engine import data_access as da
from backend.services.query_engine.registry import ToolError, ToolResult, ToolSpec, register
from backend.services.query_engine.resolve import load_stats, resolve_country, stats_source

PROTECTED_DATASET = "WDPA"
NOT_WEEKLY = {"MPATLAS"}


@lru_cache(maxsize=8)
def _wdpa_by_code(week: int) -> Counter:
    """{ISO3 token: WDPA record count} of one weekly snapshot."""
    attrs = da.load_release_attributes(week)
    rows = attrs.loc[attrs["dataset"] == PROTECTED_DATASET, "iso3"].dropna().astype(str)
    counts: Counter = Counter()
    for value in rows:
        for code in {t.strip().upper() for t in value.split(";") if t.strip()}:
            counts[code] += 1
    return counts


def _wdpa_records(week: int, codes: set[str]) -> int:
    """WDPA records of the week whose iso3 includes any of `codes` (a record listing two of them
    counts once per code, so this is an upper bound only for multi-country records, which are rare)."""
    by_code = _wdpa_by_code(week)
    return int(sum(by_code.get(c, 0) for c in codes))


def country_releases(args: dict) -> ToolResult:
    stats = load_stats()
    r = resolve_country(args["country"], stats)
    entry = stats.get("countries", {}).get(r.iso3)
    if entry is None:
        raise ToolError("not_found", f"No statistics for {r.iso3}.")
    weeks = da.release_weeks()
    if not weeks["weeks"]:
        raise ToolError("not_built", "No weekly releases are built yet.")

    first_week: dict[str, int] = {}
    for w in weeks["weeks"]:
        for ds in w.get("datasets") or []:
            first_week.setdefault(ds, w["week"])
    in_waters = {k: int(v) for k, v in (entry.get("datasets") or {}).items() if k not in NOT_WEEKLY}
    codes = {r.iso3} | set(da.territories_by_sovereign().get(r.iso3, ()))

    timeline = []
    for w in weeks["weeks"]:
        new = sorted(ds for ds, fw in first_week.items() if fw == w["week"])
        timeline.append({
            "week": w["week"],
            "new_datasets": new,
            "added_in_waters": {ds: in_waters.get(ds, 0) for ds in new},
            "wdpa_records": _wdpa_records(w["week"], codes),
        })
    wdpa = [t["wdpa_records"] for t in timeline]
    data = {
        "iso3": r.iso3,
        "name": r.name,
        "first_week": timeline[0]["week"],
        "latest_week": weeks["latest"],
        "weeks": timeline,
        "wdpa_changed": len(set(wdpa)) > 1,
        "pct_protected": entry.get("pct_protected"),
        "week": stats.get("week"),
    }
    # IMMA counts come from IMMA geometry (EEZ overlay): flagged like the other IMMA-derived figures.
    return ToolResult(data, stats_source(stats), {"imma_derived": in_waters.get("IMMA", 0) > 0})


register(ToolSpec(
    "country_releases",
    "What each weekly data release added for one country: the datasets each week brought "
    "(with how many of their areas lie in the country's waters) and whether its protected-area "
    "records (WDPA) changed between weeks. Use for 'what changed', 'what is new' or 'since week N' questions.",
    {"type": "object", "properties": {"country": {"type": "string", "minLength": 2, "maxLength": 60,
                                                  "description": "Country name or ISO3 code"}},
     "required": ["country"], "additionalProperties": False},
    country_releases,
))
