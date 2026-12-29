"""Illustrative mock reference backend for the GDSC onboarding tutorials.

IMPORTANT: every number returned by this module is fabricated for teaching
purposes only, and it does NOT read any competition dataset. There is no
backend score in this challenge (scoring is 100% frontend-based, see
Tutorial 4) - this file is only a shape to copy, not a scored contract. The
real endpoint reference document shared separately is the source of truth
for recommended schemas - if anything here ever looks inconsistent with it,
trust the official doc, not this file.

This exists purely so Tutorials 2 and 4 have something runnable to call
before you've built your own backend, without depending on any real
competition data or internal tooling.
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException

FAKE_COUNTRIES = ["ARG", "AUS", "FRA", "IDN", "MDG", "PHL", "PRT", "USA"]

FAKE_COUNTRY_SUMMARIES = {
    "ARG": {"protected_area_count": 42, "total_area_km2": 15234.5},
    "AUS": {"protected_area_count": 310, "total_area_km2": 412876.2},
    "FRA": {"protected_area_count": 128, "total_area_km2": 88450.1},
    "IDN": {"protected_area_count": 95, "total_area_km2": 61233.7},
    "MDG": {"protected_area_count": 18, "total_area_km2": 9021.4},
    "PHL": {"protected_area_count": 54, "total_area_km2": 22110.9},
    "PRT": {"protected_area_count": 12, "total_area_km2": 5310.0},
    "USA": {"protected_area_count": 260, "total_area_km2": 355901.3},
}

FAKE_STATS_SUMMARY = {
    "generated_at": "2026-01-01T00:00:00Z",
    "total_record_count": 1000,
    "sources": {"wdpa_polygons": 900, "wdpa_points": 50, "ebsa": 30, "imma": 20},
    "country_count": len(FAKE_COUNTRIES),
}

FAKE_QUALITY_REPORT = {
    "duplicate_record_count": 7,
    "invalid_geometry_count": 0,
    "missing_required_field_count": 1,
    "expected_record_count": 1000,
}


def create_app() -> FastAPI:
    """Build a tiny illustrative FastAPI app implementing the 5 required endpoints.

    Every response uses made-up numbers - it exists only so you can see the
    *shape* of a correct response before building your own backend against
    your own team's real ingested data.
    """
    app = FastAPI(title="GDSC onboarding mock backend (illustrative only)")

    @app.get("/health")
    def health():
        return {"status": "ok", "ready": True, "ground_truth_generated_at": "2026-01-01T00:00:00Z"}

    @app.get("/countries")
    def countries():
        return {"countries": FAKE_COUNTRIES}

    @app.get("/countries/{iso3}/summary")
    def country_summary(iso3: str):
        summary = FAKE_COUNTRY_SUMMARIES.get(iso3.upper())
        if summary is None:
            raise HTTPException(status_code=404, detail=f"Unknown ISO3 code: {iso3}")
        return {"iso3": iso3.upper(), **summary}

    @app.get("/stats/summary")
    def stats_summary():
        return FAKE_STATS_SUMMARY

    @app.get("/quality/report")
    def quality_report():
        return FAKE_QUALITY_REPORT

    return app
