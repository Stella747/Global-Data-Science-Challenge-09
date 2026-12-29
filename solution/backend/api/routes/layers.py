"""GET /layers/wdpa - the full WDPA map layer, built ahead of time.

GET /regions returns at most a few hundred regions, so WDPA looks sparse there.
This route serves every WDPA polygon that counts as protected (statuses left out
come from backend/config/metrics.json), already simplified for the browser, as one
GeoJSON FeatureCollection. Map support only; not part of the grading contract.

Data is pre-built by `python scripts/build_wdpa_layer.py`:
  data/processed/layers/wdpa.geojson   the layer (about 16 MB)
  data/processed/layers/manifest.json  input, settings and counts of that build

The file is streamed as it is, with no filters or sampling, and read on every
request, so a rebuild shows without a restart. 503 when it has not been built.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.services.query_engine import data_access as da

router = APIRouter()

LAYERS_DIR = Path("data/processed/layers")
WDPA_PATH = LAYERS_DIR / "wdpa.geojson"
BUILD_HINT = "run `python scripts/build_wdpa_layer.py` (needs data/processed/releases from scripts/build_data.py)"


@router.get("/layers/wdpa")
def get_wdpa_layer() -> FileResponse:
    if not WDPA_PATH.is_file():
        raise HTTPException(status_code=503, detail=f"{WDPA_PATH} not found - {BUILD_HINT}")
    return FileResponse(WDPA_PATH, media_type="application/geo+json")


# --------------------------------------------------------------------------- site types
# The map shows WDPA as two layers, MPA (SITE_TYPE "PA") and OECM (SITE_TYPE "OECM").
# The layer file has no SITE_TYPE, so the browser asks this route which of its
# region_ids are OECMs (a few hundred ids) and splits the layer itself. Read from the
# newest weekly snapshot (data_access.wdpa_site_types: region_id and metadata of the WDPA rows).

SITE_TYPES_HINT = "run `python scripts/build_data.py` first"
NO_SNAPSHOT = f"No weekly snapshot found - {SITE_TYPES_HINT}"


@router.get("/layers/wdpa/site-types")
def get_wdpa_site_types() -> dict:
    """{"week", "oecm_ids", "counts": {"PA", "OECM", "unknown"}} from the newest snapshot. 503 when none is built."""
    week = da.release_weeks()["latest"]
    if week is None:
        raise HTTPException(status_code=503, detail=NO_SNAPSHOT)
    try:
        body = da.wdpa_site_types(week)
    except da.DataNotBuilt:
        raise HTTPException(status_code=503, detail=NO_SNAPSHOT) from None
    return {"week": week, "oecm_ids": list(body["oecm_ids"]), "counts": dict(body["counts"])}


# --------------------------------------------------------------------------- MPAtlas
# GET /layers/mpatlas (26 Nov): every designated or implemented MPAtlas zone with its MPA Guide
# protection level (`level`: full, high, light, minimal, incompatible, unknown) and `stage`,
# built by scripts/build_mpatlas_layer.py. Streamed as it is, like the WDPA layer. Licence
# (docs/contracts.md, MPATLAS): the page shows the MPAtlas citation, release and link whenever
# the layer is on; the user accepted the download risk on 26 Nov, as for WDPA.

MPATLAS_PATH = LAYERS_DIR / "mpatlas.geojson"
MPATLAS_HINT = "run `python scripts/build_mpatlas_layer.py` (needs the MPAtlas geodatabase under data/raw)"


@router.get("/layers/mpatlas")
def get_mpatlas_layer() -> FileResponse:
    if not MPATLAS_PATH.is_file():
        raise HTTPException(status_code=503, detail=f"{MPATLAS_PATH} not found - {MPATLAS_HINT}")
    return FileResponse(MPATLAS_PATH, media_type="application/geo+json")
