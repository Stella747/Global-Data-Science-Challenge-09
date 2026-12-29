# Requirements

## Problem
Conservation analysts at WWF ingest geospatial datasets of protected and important areas from many sources. These datasets often contain duplicates, invalid geometries, wrong or missing country codes, and near-identical records. Analysts have no quick way to see how good an incoming dataset is before it is used. We need a backend that ingests a GeoJSON dataset, measures its quality, and exposes the results through an API for a map frontend.

## Requirements

### REQ-01: Upload GeoJSON dataset
**Need:** The API must accept a GeoJSON FeatureCollection upload and reject malformed input with a clear error.

**Acceptance:** `POST /upload` with `sample_data/toy_protected_areas.geojson` returns the features for map display. An invalid file returns a 4xx response with a readable message. `GET /upload` lists what was uploaded in the session.

### REQ-02: Run a data quality assessment
**Need:** The system must analyze an uploaded dataset for duplicates, similar records, geometry validity, and country coverage.

**Acceptance:** `POST /api/assessment/analyze` with a valid file returns a report. The report includes duplicate, similarity, geo-validity and country-coverage metrics, plus a summary.

### REQ-03: Retrieve assessment metrics
**Need:** Each metric group must be retrievable on its own after an analysis has run.

**Acceptance:** `GET /api/assessment/duplicates`, `/similarity`, `/geo-validity`, `/countries` and `/summary` return the cached results. Before any analysis, they return a clear "no report available" message.

### REQ-04: Quality score
**Need:** The system must compute a single pipeline quality score so datasets can be compared at a glance.

**Acceptance:** The summary includes a numeric score. The same input always gives the same score. A dataset with seeded defects scores lower than a clean one.

### REQ-05: Country and region browsing
**Need:** The API must expose country lists, per-country summaries, regional data, and overall stats.

**Acceptance:** `GET /countries`, `/countries/{iso3}/summary`, `/regions` (with a week parameter from 1 to 5), `/stats/summary` and `/quality/report` return valid JSON. An unknown ISO3 code returns 404.

### REQ-06: Health check
**Need:** The service must report whether it is running and whether its data is loaded.

**Acceptance:** `GET /health` returns a healthy status when ground-truth data is loaded, and an error status when it is not.

### REQ-07: Deployable container
**Need:** The backend and frontend must run as a single container that can be deployed to AWS ECS.

**Acceptance:** `docker build` succeeds. The container serves the API and static UI on one port. The ECS service passes its health check.

## Assumptions
- Input datasets are GeoJSON FeatureCollections of a size that can be processed in a single request.
- Ground-truth data is built ahead of time and available at startup.
- Assessment results are cached in memory and are not shared across users or restarts.
- Open CORS is acceptable for the demo only.

## Open Questions
- What is the maximum upload size we must support?
- Does the quality score need documented weights for each metric?
- Is authentication needed for uploads, or is the demo open?
- Should results persist across restarts?

## Decisions
- Use FastAPI with Python for the backend.
- Serve the static frontend from the same container to avoid CORS and base-URL setup.
- Keep results in an in-memory cache for the first version.
- Use ISO3 country codes as the country identifier.
