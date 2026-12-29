"""GET /stats/country/{iso3}/releases - what each weekly release added for one country (1 Dec).

NOT part of the official grading. The body is the `country_releases` Tool's data
(backend/services/query_engine/history_tools.py), so the country card and the chat show the
same numbers. 404 for an unknown country, 503 when the data is not built.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from backend.services.query_engine import call

router = APIRouter()

STATUS = {"not_found": 404, "ambiguous": 404, "invalid_input": 422, "not_built": 503}


@router.get("/stats/country/{iso3}/releases")
def get_country_releases(iso3: str) -> dict:
    code = iso3.strip().upper()
    if len(code) != 3 or not code.isalpha():
        raise HTTPException(status_code=422, detail="iso3 must be a 3-letter code.")
    env = call("country_releases", {"country": code})
    if not env["ok"]:
        err = env.get("error") or {}
        raise HTTPException(status_code=STATUS.get(err.get("code"), 500), detail=err.get("message", "Lookup failed."))
    return env["data"]
