"""GET /priorities - "Where to act next": important-area gaps ranked by priority.

NOT part of the official grading. Joins the weekly gap file with the per-site fishing
table and ranks with backend/services/priorities.py (method there). Filters follow /gaps:
`types` (dataset ids) and `iso3` (a sovereign code also matches its territories).
503 when either input file is not built. Indicative only.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from backend.agents import data_collection as dc
from backend.services import priorities as svc
from backend.services.query_engine import data_access as da

router = APIRouter()

METHOD = (
    "Priority 1 to 10 = 1 + 9 x (0.5 x share unprotected + 0.5 x fishing factor). The fishing factor "
    "is AIS fishing hours per km2 in 2024 (Global Fishing Watch), log-scaled to 0..1. Indicative "
    "only: AIS under-represents small-scale fishing, and areas without fishing data are left out."
)


@router.get("/priorities")
def get_priorities(
    iso3: str | None = Query(None, description="One sovereign or territory ISO3 code; a sovereign also matches its territories."),
    types: str | None = Query(None, description="Comma-separated dataset ids, e.g. EBSA,KBA. Default: all."),
    min_gap_km2: float = Query(1.0, ge=0, le=1_000_000, description="Leave out gaps smaller than this."),
    limit: int = Query(10, ge=1, le=50),
    week: int | None = Query(None, ge=1, le=6, description="Default: the newest built gap week."),
    geometry: bool = Query(False, description="Also return the gap shapes as `geojson` (for the map)."),
) -> dict:
    try:
        wk = week if week is not None else da.newest_gap_week()
        gaps = da.load_gaps(wk)
    except da.DataNotBuilt as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None
    fishing = dc.site_fishing(wk)
    if fishing is None:
        raise HTTPException(status_code=503, detail=f"Per-site fishing for week {wk} is not built (scripts/build_agent_data.py).")

    codes = None
    if iso3 and iso3.strip():
        code = iso3.strip().upper()
        if len(code) != 3 or not code.isalpha():
            raise HTTPException(status_code=422, detail="iso3 must be a 3-letter code.")
        codes = {code} | set(da.territories_by_sovereign().get(code, ()))
    wanted = {t.strip() for t in types.split(",") if t.strip()} if types else None

    out = svc.rank(gaps, fishing, types=wanted, iso3_codes=codes, min_gap_km2=min_gap_km2, limit=limit,
                   with_geometry=geometry)
    return {"week": wk, "iso3": iso3.strip().upper() if iso3 else None, "method": METHOD,
            "imma_included": any(i["dataset"] == "IMMA" for i in out["items"]), **out}
