# Contracts

The agreed interfaces between the backend, the frontend and chat. Build
against this file, not against someone else's code. Change it only through a
pull request that the other two people see.

Status labels used below:

- **IMPLEMENTED**: read from the current code. Shapes are exact.
- **PROPOSED**: not built. A starting point to agree on, free to change until
  someone builds it. When it is built, change the label and fix the shape.
- **OPEN**: a decision nobody has made. Listed again at the end.

## 1. Conventions

- Same origin: the backend serves the frontend, so the frontend calls
  relative paths such as `/eez` (`frontend/js/config.js` handles the dev case).
- JSON everywhere. Errors use FastAPI's shape: `{"detail": "message"}`.
- Map data is GeoJSON in EPSG:4326, coordinates ordered longitude, latitude.
- **503** from a data endpoint means "the processed data file has not been
  built". The frontend must treat it as "no layer" and keep working
  (`loadBoundaryLayer` in `frontend/js/boundaries.js` does this).
- Data endpoints cache their file on first read. Restart the server after
  rebuilding data.
- **Standing banner (required, spec `insights`).** `header.disclaimer-banner` in
  `frontend/index.html`, static text, `aria-label="About these findings"`, always
  visible: "Indicative findings only. An area with no protection status may still be
  ecologically important, and nothing on this map is a recommendation to protect an
  area." Anything that shows gap or protection findings (panels, chat replies, reports)
  must not contradict it. Do not remove or hide it.

## 2. Shared vocabulary (IMPLEMENTED, from `backend/core/schema.py`)

Use these exact strings everywhere (API, UI state, chat).

**Dataset ids**: `WDPA`, `EBSA`, `IMMA`, `KBA`, `ISRA`, `GFW`, `MPATLAS`.
`ISRA` (due Week 5, 28 Nov) and `GFW` (due Week 6, 5 Dec) are reserved: no loader and no data exist yet. `KBA`
has a loader in `backend/core/loaders.py`; its data (March 2026 release) is in `data/raw/KBA/` on
one machine since 23 Nov and is filtered to marine sites (decision 18). `IMMA`
has a loader and is in the weekly snapshots from week 3 (its raw data is downloaded
separately from the portal; see open decisions 9 and 15). `MPATLAS` (Marine
Conservation Institute) has a loader, `load_mpatlas`, merged into `integration`. It
is used by the stats overlay but is not in the weekly snapshots or `load_all()`, and
proposed zones are excluded unless requested.
`UPLOADED` is added by the upload endpoint for user files.

**Licences and citations** (shown by `GET /sources`, from `backend/config/sources.json`;
a value is null until recorded, and the panel then shows "Licence not recorded"):
- `IMMA`: licence CC BY-NC-SA 4.0 (non-commercial, decision 15). Citation: "IUCN
  MMPATF (2025) Global Dataset of Important Marine Mammal Areas (IUCN-IMMA)." The
  month and year of the version are not known, so they are omitted.
- EEZ outlines (not a dataset id, cited in the panel and the page footer): licence
  CC-BY 4.0. Citation: "Flanders Marine Institute (2024). The intersect of the
  Exclusive Economic Zones and IHO sea areas, version 5.
  https://doi.org/10.14284/699" (decision 7).
- `WDPA` (read from the WDPA and OECM Metadata 1.6 and the User Manual 1.6 in
  `data/raw/WDPA_WDOECM_Nov2026_Public_marine/Resources_in_English/`, 20 Nov 2026):
  licence "UNEP-WCMC WDPA and OECM Data License": no commercial use, no sub-licensing
  or redistribution; the data may be published online only if it is not downloadable
  and the attribution is clearly visible (http://www.protectedplanet.net/terms).
  Citation template: "UNEP-WCMC and IUCN (year), Protected Planet: The World Database
  on Protected Areas (WDPA) [On-line], [month/year of the version], Cambridge, UK:
  UNEP-WCMC and IUCN. Available at: www.protectedplanet.net." The data is the
  November 2026 release.
- `MPATLAS` (read from `READ ME.docx`, `How to cite MPAtlas data.docx` and
  `Metadata 2026.xlsx` in `data/raw/mpatlas_export_geo_w_tables_2026-09-14.gdb/`,
  20 Nov 2026): Marine Conservation Institute terms: no commercial use without
  written permission; the data may be published online only if it is not
  downloadable, the attribution is clearly visible, the month and year of the
  release are visible, and a clear link to mpatlas.org is given. Required citation:
  "Marine Conservation Institute [and Partners]. (year), MPAtlas [On-line]. Glen
  Ellen, CA. Available at: mpatlas.org [Accessed (date of download)]", plus the WDPA
  citation "[via MPAtlas, MM-YYYY]" because MPAtlas builds on WDPA records, plus the
  contributors listed under "Affiliated Reports". The release used is the September
  2026 export. The date of download is not recorded (open item).
- `EBSA`, `KBA`, `ISRA` and `GFW`: not recorded yet. Texts found later go in this
  file first, then in `sources.json`.
- Both WDPA and MPAtlas terms say the data must not be downloadable. `/regions`
  returns WDPA polygons as GeoJSON, which a visitor can save. This is an open
  licence question to put to the organisers (the same kind of risk as decision 15
  for IMMA); it is not decided here. Nothing may offer WDPA, MPAtlas or IMMA records
  for download (reports export derived statistics only).
- DECIDED 26 Nov (the user): MPAtlas zones are shown on the map (`GET /layers/mpatlas`),
  accepting the same download risk as for WDPA. The legend shows `MPATLAS_CITATION`
  (equal to `sources.json`; release September 2026) and a link to https://mpatlas.org
  whenever the MPAtlas layer or the well protected areas are shown. "Well protected"
  (also 26 Nov, the user): at least 50% of an important area inside MPAtlas zones at the
  highly protected levels (`metrics.json` `highly_protected.well_protected_min_pct`). The
  new files were uploaded to the project bucket with the user's approval (same day).

**Release schedule** (from the challenge portal; releases are cumulative and the portal asks for an extensible solution):

| Week | Date | New data |
|---|---|---|
| 1 | 4 Nov 2026 | WDPA (World Database on Protected Areas): the foundation, marine protected areas worldwide |
| 2 | 7 Nov 2026 | EBSA (Ecologically and Biologically Significant Marine Areas) |
| 3 | 14 Nov 2026 | IUCN-IMMA (Important Marine Mammal Areas) |
| 4 | 21 Nov 2026 | KBA (Key Biodiversity Areas) |
| 5 | 28 Nov 2026 | ISRA (Important Shark and Ray Areas) |
| 6 | 5 Dec 2026 | GFW (Global Fishing Watch), the pressure layer, with a download link supplied at release; plus an updated WDPA |

**Region types** (the `region_type` property):

| Value | Datasets |
|---|---|
| `protected_area` | `WDPA` (includes OECM sites; `SITE_TYPE` in `metadata` is `PA` or `OECM`), `MPATLAS` |
| `important_area` | `EBSA`, `IMMA`, `KBA`, `ISRA` |
| `pressure` | `GFW` |

**Region properties** (what `/regions` features carry; `metadata` is dropped):
`region_id` (`<dataset>:<source_id>`), `source_id`, `name`, `region_type`,
`dataset`, `iso3` (semicolon-separated when a region spans countries, null on
the high seas), `area_km2`.

## 3. Existing endpoints (IMPLEMENTED)

The last column is what the endpoint returns after the build steps in `README.md`.

| Endpoint | Purpose | Data needed | Today |
|---|---|---|---|
| `GET /` | the map page | none | 200 |
| `GET /health` | liveness | optional | 200 |
| `GET /eez` | EEZ polygons | `data/processed/eez.parquet` | 200 after build |
| `GET /country-boundaries` | country polygons | `data/processed/countries.parquet` | 200 after build |
| `GET /regions` | protection and importance regions | `data/processed/releases/week{N}.parquet` | 200 after `build_data.py` (weeks 1 to 3; 503 for later weeks) |
| `GET /releases` | which weekly snapshots exist | the files in `data/processed/releases/` | 200 always (an empty list when none exist) |
| `GET /gaps` | unprotected parts of important areas | `data/processed/gaps/week{N}.parquet` | 200 after `build_gaps.py` (week 3 today), else 503 |
| `GET /sources` | the scheduled datasets and whether each is loaded (**IMPLEMENTED**, spec `data-ingestion`; shape in the subsection below) | the build manifest and `backend/config/sources.json` | 200; 503 without a valid manifest or with an invalid schedule |
| `GET /layers/wdpa` | every WDPA polygon that counts as protected, simplified (the map's MPA and OECM rows) | `data/processed/layers/wdpa.geojson` | 200 after `build_wdpa_layer.py`, else 503 |
| `GET /layers/mpatlas` | every designated or implemented MPAtlas zone, simplified, with `level` (MPA Guide: full, high, light, minimal, incompatible, unknown) and `stage` (**IMPLEMENTED** 26 Nov; the map's MPATLAS row) | `data/processed/layers/mpatlas.geojson` from `scripts/build_mpatlas_layer.py` (manifest `layers/mpatlas_manifest.json`) | 200; 503 without the file |
| `GET /well-protected` | important areas at least `highly_protected.well_protected_min_pct` (50) percent inside MPAtlas full or high zones (**IMPLEMENTED** 26 Nov); optional `types`, `iso3`, `week`; properties `region_id, dataset, name, iso3, area_km2, highly_protected_km2, pct_highly_protected`, plus `matched`, `min_pct`, `levels` | `data/processed/gaps/well_protected_week{N}.parquet` from `scripts/build_gaps.py` (IMMA-derived for IMMA rows) | 200; 503 without the file |
| `POST /area/stats` | figures inside an area drawn on the map (**IMPLEMENTED** 26 Nov): body `{"geometry": GeoJSON Polygon or MultiPolygon}` (at most 500 corners, 5,000,000 km2; longitudes may pass 180); returns `area_km2`, `protected_km2`/`pct_protected`, `highly_protected_km2`/`pct_highly_protected`, `important_km2`/`pct_important`, `important_protected_km2`/`pct_important_protected`, `unprotected_important_km2`, `regions_by_dataset`, `week`, `imma_derived`, `notes` | newest snapshot plus the MPAtlas layer, computed live under the `/regions` geometry gate; definitions from `metrics.json`; approximate (simplified shapes, no KBA marine-only rule) | 200; 422 unusable area or more than 3,000 regions; 503 no snapshot or busy |
| `GET /overlaps` | where 2 to 4 groups of regions overlap in the view (**IMPLEMENTED** 26 Nov; `groups=EBSA;IMMA` or `MPA,OECM;EBSA,IMMA`, `min`, `bbox`, `zoom` 4 or more, optional `iso3`, `week`; features `{groups, count, area_km2}`, plus `groups`, `min`, `week`, `capped`, `considered`; see `backend/api/routes/overlaps.py`) | newest snapshot, computed live under the `/regions` geometry gate, nothing stored; shapes simplified to half a pixel, so areas are approximate | 200; 422 bad groups, min, bbox or zoom below 4; 503 no snapshot or busy |
| `GET /layers/wdpa/site-types` | the OECM region_ids of WDPA, so the map can split the layer into MPA and OECM (**IMPLEMENTED** 26 Nov; shape under `GET /layers/wdpa`) | newest `data/processed/releases/week*.parquet` (region_id and metadata of WDPA rows) | 200; 503 without a snapshot |
| `GET /stats/definitions` | the metric definitions | `backend/config/metrics.json` | 200 (503 if the file is missing, 500 if invalid) |
| `POST /api/upload`, `GET /api/upload` | user GeoJSON | none (in memory) | 200 |
| `GET /countries` | ISO3 list | `data/processed/ground_truth.json` | 200 after `build_data.py` (500 before) |
| `GET /countries/{iso3}/summary` | per-country ingestion summary | ground truth | 200 after build |
| `GET /stats/summary` | ingestion totals | ground truth | 200 after build |
| `GET /stats/country/{iso3}`, `GET /stats/countries` | per-country protection stats | `data/processed/country_stats.json` | 200 after `build_stats.py`, else 503 |
| `GET /quality/report` | data-quality counts | ground truth | 200 after build |
| `GET /api/report` | downloadable report of derived statistics for 1 to 25 countries (**IMPLEMENTED**, spec `reports`; shape in the subsection below) | `data/processed/country_stats.json`, optionally the gap files, `backend/config/sources.json` | 200 as JSON or CSV; 422 for a bad selection; 503 without statistics |
| `GET /glossary` | plain-language definitions of the datasets, region types, filters and figures (**IMPLEMENTED** 24 Nov; shape in the subsection below) | `backend/config/ontology.json` | 200; 503 if the file cannot be read |
| `POST /api/chat` | rule-based chat: answers, tables and map commands (**IMPLEMENTED**, spec `chat`; shape in the subsection below) | `data/processed/country_stats.json`, the gap files and snapshots (through the Query_Engine), `backend/config/chat.json` | 200 for every valid message (data problems are answered in the reply); 422 for a bad body |

`/health`, `/countries`, `/countries/{iso3}/summary`, `/stats/summary` and
`/quality/report` are documented in their code as the challenge's backend
endpoint contract and are graded. **Do not change their response
shapes.** (Taken from the route docstrings; not checked against the challenge
documents.)

### GET /health
`{"status": "ok", "ready": <bool>, "ground_truth_generated_at": <string|null>}`.
`ready` is false until `ground_truth.json` exists.

### GET /eez
Query: `iso3` (filters on the **sovereign** ISO3, so territories appear under
their sovereign), `limit` (1 to 500, default 500), `tolerance` (0 to 1 degrees
of extra simplification, default 0). Returns a FeatureCollection, 282 features
with the current build, one per EEZ. Properties: `EEZ_MRGID`, `EEZ`,
`SOVEREIGN1`, `ISO_SOV1`, `TERRITORY1`, `ISO_TER1`, `AREA_KM2`. Geometry is
pre-simplified (0.1 degree) and tiny holes are removed: fine for display, not
for area or overlap calculations. 503 with a build hint if the file is absent.

### GET /country-boundaries
Query: `tolerance` (0 to 1, default 0). FeatureCollection, 177 features
(Natural Earth 1:110m). Properties: `NAME`, `ISO_A3`, `ADM0_A3`, `CONTINENT`.
503 with a build hint if the file is absent.

### GET /regions
Query (all optional, combined with AND, applied before sampling):
- `week` 1 to 6 (default 1). 503 if that week's snapshot file is absent.
- `dataset`: one dataset id (the original parameter, still supported).
- `datasets`: comma-separated dataset ids, case-insensitive. With `dataset` too,
  the result is the intersection.
- `iso3`: one ISO3 code, matched as an exact token of the semicolon-separated
  `iso3` property. A **sovereign** code also matches its territory codes, taken
  from `eez.parquet` (`iso3=FRA` includes NCL, PYF and 10 more); a territory code
  matches only itself; `ABNJ` and unmapped codes match only themselves.
- `category`: comma-separated `region_type` values (`protected_area`,
  `important_area`, `pressure`).
- `q`: case-insensitive substring of the region name.
- `limit` 1 to 5000 (default 300; with `zoom`, default 2,000, see below).
- `bbox` and `zoom` (optional, spec `regions-coverage`, see "View-based requests" below).
Unknown dataset or category values match nothing (200, empty). When more rows
match than `limit`, the cap is split equally per dataset, unused shares
redistributed, `random_state=0`, so the result is repeatable and every matching
dataset shows. The response is a FeatureCollection with one extra top-level
member, `matched` (the count before sampling). Geometry simplified to 0.01 degree.
Without `bbox` and `zoom` this is exactly the behaviour above (a recorded-hash test,
`backend/tests/test_regions_baseline.py`, guards 8 queries).

#### View-based requests (`bbox`, `zoom`; IMPLEMENTED, spec `regions-coverage`)
- `bbox`: `west,south,east,north` in degrees (longitude -540 to 540, latitude -90 to 90, south
  below north, west different from east). `west > east` after wrapping crosses the 180th meridian
  and returns both sides. A width of 360 or more is the whole world. Only regions whose
  **bounding box** meets the box are kept (a shape that curls around the box can be included).
- `zoom`: a whole number 0 to 18. Drops regions too small to see: a region is kept when its area
  is at least `(3 pixels)^2` at that zoom and the latitude of the middle of the box (pixel =
  156.543 km x cos(lat) / 2^zoom; about 13,800 km2 at zoom 2, 860 at zoom 4, 54 at zoom 6, 3 at
  zoom 8). Point sites (WDPA points) are kept from zoom 6; an unknown area is kept. Geometry is
  simplified to half a pixel (0.005 to 0.35 degree) with coordinates rounded to 2 to 5 decimals.
- Capping: when more regions qualify than `limit` (default 2,000 with `zoom`, 300 without it), an
  equal share goes to each dataset and the **largest areas win** (ties by `region_id`), not a
  random sample.
- Extra response members (also present, uniformly, without the new parameters): `in_view`
  (matching the attribute filters inside `bbox`), `visible` (those big enough at `zoom`),
  `returned` (`len(features)`), `capped` (`visible > limit`), `min_area_km2` and `tolerance_deg`
  (the values used; `min_area_km2` is null without `zoom`). `matched >= in_view >= visible >=
  returned` always. A bad `bbox` or `zoom` gives 422 with a fixed sentence.
- Measured, week 3 snapshot, development machine: world zoom 2 575 regions, 0.36 MB, about 0.3 s;
  Europe zoom 5 1,242 regions, 0.91 MB, about 0.6 s; Caribbean zoom 6 407 regions, 0.41 MB;
  Fiji zoom 7 76 regions across the date line, 0.05 MB. Peak memory of the whole app in one
  process: 256 to 307 MB for realistic views, 352 MB for the worst view at the 2,000 cap.
- Licence: showing more WDPA geometry in the browser moves the project closer to the WDPA and
  MPAtlas condition that the data may be published online only if it is not downloadable
  (section 2). The cap and the simplification limit it; the question for the organisers is open and
  is not decided here. (The page does not request WDPA from `/regions` at all while the full WDPA
  layer is on, see section 7.)

### GET /releases
`{"weeks": [{"week": 1, "datasets": ["WDPA"]}, ...], "latest": 3}`, sorted by
week. A week is listed only if its snapshot file exists (1 to 6); `datasets`
comes from `manifest.json` and is `null` if the manifest is missing or lacks
that week. No snapshots gives `{"weeks": [], "latest": null}` with 200. Read on
every request, so a rebuild shows without a restart. The frontend uses `latest`
as its week.

### GET /regions memory (24 Nov)
The deployed task (`hk-core-participant-app:1`) has 512 MB and 0.25 vCPU. `/regions` used to
cache whole snapshots (`gpd.read_parquet`, up to 8 weeks); week 4 alone needs over 525 MB, so the
container was killed (`OutOfMemoryError`, exit 137, three times on 24 Nov) and the site answered
503 until ECS replaced it. Now it filters and samples a cached attribute table (no geometry, no
metadata) and reads geometry for the sampled rows only, in batches. The response is unchanged
(checked byte for byte against the old code for 9 queries). Measured peak for the whole app:
275 MB after the default page request, about 320 MB with `/regions` and `/gaps` both used, 416
MB for `limit=5000`. More task memory is an organizer question (option B, asked separately).
The view-based requests (`bbox`, `zoom`) follow the same rule: they select rows on the attribute
table and a per-week table of bounding boxes (`_load_bounds`, built once by reading the geometry
in batches, numbers only) and read the geometry of the selected rows only. The chat's
`list_regions` Tool reads attributes only (`data_access.load_release_attributes`). The old
whole-snapshot loader `data_access.load_release` was removed (24 Nov); a test fails if `/regions` or
`list_regions` reads a whole snapshot.
Concurrency (24 Nov): requests do not overlap in the heavy part. One lock covers the cold builds of
the two per-week tables, and one gate (`GEOMETRY_SLOTS = 1` in `routes/regions.py`) covers the whole
`/regions` request including its JSON serialisation (the HTTP route is `regions_endpoint`; the
response bytes are unchanged). A request that waits more than 20 s answers 503 with the fixed
sentence "The map server is busy. Try again in a moment."; `regions.js` retries that answer up to 3
times and cancels a request on its way when a newer one starts. Measured on week 4 (Windows, one
server process): 3 worst-case requests at once peaked at 449 MB (644 MB without the gate), 8 panning
requests at once 337 MB (718 MB without).

### GET /layers/wdpa
The full WDPA layer for the map, because `GET /regions` returned only a sample (the page
asked for 300 regions, split across the datasets that match; since spec `regions-coverage` it can
also be asked for the regions of a view, see `GET /regions`, but the page keeps WDPA on this layer). Built offline by
`scripts/build_wdpa_layer.py` (`--dry-run` first; about 30 s, several GB of memory) from the
newest `data/processed/releases/week*.parquet` into `data/processed/layers/wdpa.geojson`
(about 16 MB) plus `layers/manifest.json` (input file, tolerance, decimals, counts). The file is
served as it is (`application/geo+json`), no filters, no sampling, read on every request.

`GET /layers/wdpa/site-types` (26 Nov, additive): `{"week": int, "oecm_ids": [region_id, ...]
(sorted), "counts": {"PA": int, "OECM": int, "unknown": int}}` from the WDPA rows of the newest
snapshot, by `SITE_TYPE` in `metadata` (unknown = missing or unreadable). Week 4: PA 17,709, OECM
285; 176 of the OECMs are polygons in the layer file. Cached per snapshot file version; the first
call reads two columns of the WDPA rows (about 0.3 s, about 66 MB extra peak on Windows). 503
"No weekly snapshot found - run `python scripts/build_data.py` first" without a snapshot. The
browser draws every layer feature whose `region_id` is in `oecm_ids` as OECM, the rest as MPA.
Response: a GeoJSON FeatureCollection of `Polygon` and `MultiPolygon` features, each with
`properties` `{region_id, name, dataset: "WDPA", region_type, iso3, area_km2}`. 503 when the file is
missing. Which statuses are left out comes from `metrics.json` (`protected.exclude_statuses`,
today `Proposed`). Not drawn: WDPA point sites (480 in week 1, counted in the manifest). Shapes
are simplified at 0.01 degrees and rounded to 3 decimals; 332 shapes that are empty after
rounding are dropped (listed in the manifest), so tiny areas can be missing. Do not use 2
decimals: it drops about 4,000 areas. The frontend draws it with `wdpaFull.js` (see section 7), and no longer asks `GET /regions` for WDPA.
Not in git by default; to ship it, commit the file or sync it with the other processed data.

### GET /stats/country/{iso3}/releases (what each release added, 1 Dec)
Not graded. The data of Tool `country_releases` (`backend/services/query_engine/history_tools.py`;
Query_Engine VERSION 1.3.0-dev), also used by the chat ("What changed in Fiji?", rules intent
`country_releases`). Returns `{iso3, name, first_week, latest_week, week, pct_protected,
wdpa_changed, weeks: [{week, new_datasets, added_in_waters: {dataset: n}, wdpa_records}]}`.
`added_in_waters` is the country card's dataset count (country_stats.json `datasets`, EEZ
overlay), attributed to the week the dataset first appears in manifest.json; MPAtlas is left out
(not a weekly release dataset). `wdpa_records` counts WDPA records whose iso3 includes the
country or a territory, per weekly snapshot; `wdpa_changed` is true when they differ. Weeks 1 to
4 share one WDPA release, so today the protected share is the same in every week. 404 unknown
country, 422 not 3 letters, 503 not built.

### GET /priorities ("Where to act next", 1 Dec)
Not graded. Important-area gaps (`gaps/week{N}.parquet`) joined on `region_id` with the
per-site fishing table (`agents/fishing_week{N}.parquet`), ranked by
`priority = 1 + 9 x (0.5 x pct_unprotected/100 + 0.5 x f_fishing_pressure)` (1..10, the agents'
`risk_assessment.score` with two factors). Gaps without a fishing value or under `min_gap_km2`
(default 1) are left out and counted in `left_out`. Query: `iso3` (a sovereign also matches its
territories; not 3 letters = 422), `types`, `min_gap_km2`, `limit` (1..50, default 10), `week`,
`geometry` (true adds `geojson`, the gap shapes). Returns `{week, iso3, method, imma_included,
items, matched, ranked, left_out[, geojson]}`; each item has `rank, region_id, dataset, name,
iso3, area_km2, gap_km2, pct_unprotected, fishing_hours_per_km2, fishing_factor, fishing_level,
fishing_scope, main_gear, priority, bbox, reason`. `bbox` hugs areas across the 180th meridian
(east may be above 180). 503 when either file is missing. Indicative only.

### GET /gaps
Built offline by `scripts/build_gaps.py` into `data/processed/gaps/week{N}.parquet`
plus `gaps/manifest.json` (not in git or the image; about 2 minutes). A gap is the
part of an important area (EBSA, IMMA; KBA and ISRA when they exist) not covered
by protection, using the `metrics.json` `protected` definition (WDPA polygons that
are not Proposed, plus MPAtlas designated zones, merged). One row per important
feature that has any gap. Gaps are not clipped to EEZs and have no minimum size.
Each gap's `iso3` is the sovereign codes of the EEZ pieces it intersects,
semicolon-separated (EBSA has no source `iso3`). A gap that touches no EEZ keeps
the source value, which may be null (high seas). The source value is stored as
`source_iso3` in the file but not returned.

Query (all optional, combined with AND, applied before sampling):
- `types`: comma-separated dataset ids, case-insensitive. Absent or empty means
  every dataset in the file; unknown ids match nothing (200, empty).
- `iso3`: one ISO3 code, same matching as `/regions` (a sovereign also matches its
  territory codes).
- `week` 1 to 6 (default: the newest week with a gap file). A value outside 1 to 6
  gives 422; a week with no file gives 503.
- `limit` 1 to 5000 (default 1000), equal share per dataset, as in `/regions`.

Returns a FeatureCollection with two extra top-level members:
```json
{
  "type": "FeatureCollection",
  "features": [{"type": "Feature", "geometry": {...}, "properties": {
    "region_id": "EBSA:NWIO_18", "dataset": "EBSA", "name": "Socotra Archipelago",
    "iso3": "YEM", "area_km2": 11194.988, "gap_km2": 10077.314, "pct_unprotected": 90.02}}],
  "matched": 642,
  "summary": {"EBSA": {"gap_features": 330, "area_km2": 80188863.6, "gap_km2": 71189104.2},
              "IMMA": {"gap_features": 312, "area_km2": 44823207.3, "gap_km2": 36416865.1}}
}
```
(Real values from the week 3 build, `limit=1`.)
`matched` is the count after filters, before sampling. `summary` is a plain sum per
dataset over the matched features: overlapping important areas count twice and
water outside EEZs is included, so it is NOT a country gap total. For a country use
`important_km2 - important_protected_km2` from `GET /stats/country/{iso3}`.
Geometry is simplified by the builder (0.005 degree). 503 with a build hint when no
gap file exists. Cached on first read: restart after a rebuild.

### GET /sources (IMPLEMENTED, spec `data-ingestion`)
`{"built_at": <string or null>, "sources": [<source>, ...]}`, one `<source>` per
scheduled dataset (the ids of section 2), ordered by release week (weekless last),
then id:
`{"id", "label", "region_type", "release_week" (1 to 6 or null), "release_date"
("YYYY-MM-DD" or null), "state", "record_count" (integer or null), "licence"
(string or null), "citation" (string or null)}`.
`state` is one of `available` (the manifest marks the dataset `loaded` with
`rows` greater than 0; `record_count` is `rows`), `awaiting` (not available and the
release date has been reached, or there is no release date) and `announced` (not
available and the release date is later than today, UTC). `record_count` is null
unless `available`. `built_at` is the manifest value unchanged. The release
schedule, labels, licences and citations come from `backend/config/sources.json`;
`region_type` from section 2. Read on every request, so a rebuild shows without a
restart. 503 `detail` strings are fixed: "Build record not found - run 'python
scripts/build_data.py' first" (manifest missing), "Build record is not valid - run
'python scripts/build_data.py' first" (manifest unreadable, not JSON or not an
object) and "Source schedule is not available" (schedule file invalid). Manifest paths, git
commit and other build fields are never returned. Licence and citation are null
until recorded; the panel then shows "Licence not recorded". Additive: no existing
endpoint changes. Replaces the first draft shape `{"id", "label", "record_count",
"region_type"}`.

### GET /stats/definitions
`backend/config/metrics.json` exactly as stored, read on every request, so a
config edit shows after a page refresh. 503 if the file is missing, 500 with the
JSON error if it is invalid. The country panel builds its methodology line from
`highly_protected` and `protected.exclude_statuses`.

### POST /api/upload, GET /api/upload, DELETE /api/upload
POST takes multipart field `file`, a `.geojson` or `.json` FeatureCollection.
Anything else gets 400 with a `detail` message. Each feature gets
`dataset = "UPLOADED"` and, if missing, `region_type = "important_area"`.
Returns `{"status": "ok", "message": <string>, "feature_count": <int>,
"private": <bool>, "geojson": <FeatureCollection>}`.
Private per browser (1 Dec): the page sends a random id in the `X-Session-Id`
header (8 to 64 characters, letters, digits, `-` and `_`; otherwise 400). With
the header the features are kept for that id only (`private: true`); without it
nothing is kept. GET returns that id's FeatureCollection (empty without the
header, so the smoke check still gets 200). DELETE forgets that id's uploads and
returns `{"status": "ok", "removed": <int>}`.
Limits: 5 MB and 5,000 features per file, 20,000 features per id, 200 ids, each
dropped 24 hours after its last use (413 with a `detail` message when exceeded).
The server copy is in memory and lost on restart or redeploy; the page keeps its
own copy in the browser's IndexedDB and draws it again after a reload.

### Ground-truth endpoints
- `GET /countries` returns `{"countries": [<iso3>, ...]}`.
- `GET /countries/{iso3}/summary` returns `{"iso3", "protected_area_count",
  "total_area_km2"}`, or 404 `No data ingested for ISO3 '<ISO3>'`.
- `GET /stats/summary` returns `{"generated_at", "total_record_count",
  "sources": {"wdpa_polygons", "wdpa_points", "ebsa", "imma", "kba"},
  "country_count"}`. Since 24 Nov (decision 18) `sources` also lists each later dataset the
  build has, under its lower-case id (`kba` from week 4, so `isra` from week 5). The four
  original keys are unchanged, and the sources add up to `total_record_count`.
- `GET /quality/report` returns `{"generated_at", "duplicate_record_count",
  "invalid_geometry_count", "missing_required_field_count",
  "expected_record_count"}`.

Note: `backend/api/routes/assesment.py` (spelled that way) exists but is **not
registered** in `backend/api/main.py`, so its `/api/assessment/*` routes do
not exist. It also uses `pd` without importing pandas. Treat it as unfinished
and outside this contract.

### 3b. Country protection stats (IMPLEMENTED)

Built by `scripts/build_stats.py` into `data/processed/country_stats.json` (not in
git; about 8 minutes to build), from the definitions in
`backend/config/metrics.json`. `GET /stats/country/{iso3}` (case-insensitive, 404 if
unknown, 503 if not built) returns: `iso3`, `generated_at`, `week`, `name`,
`eez_km2`, `protected_km2`, `pct_protected`, `highly_protected_km2`,
`pct_highly_protected`, `important_km2`, `important_protected_km2`,
`pct_important_protected`, `pressure_level` (null until GFW is configured),
`datasets` (count of features per dataset touching the country's EEZ), and
`territories` (per-territory EEZ and protected area). `GET /stats/countries` returns
`iso3`, `name` and the four headline figures for all 153 sovereigns.

How it is measured: for every EEZ piece the protected features are merged (so overlaps
count once) and intersected with it in an equal-area projection. Protected means WDPA
polygons that are not Proposed plus MPAtlas designated zones; highly protected means
MPAtlas zones at the configured levels (`full`, `high`); important means EBSA and
IMMA (KBA and ISRA when they exist). Percentages are shares of the sovereign's EEZ
(important-protected is a share of important area). Not counted: WDPA point sites,
high-seas areas, anything outside an EEZ. A WDPA area counts as protected even if it
is multi-use, which is why "highly protected" is reported separately. France, for
example, shows 78% protected but 2.6% highly protected.

Full run: 546 EEZ pieces, 153 sovereigns, 0 errors. Fiji, Palau and Australia matched
an independent trial. EEZ areas matched the official figures to within 0.02%.

### GET /api/report (IMPLEMENTED, spec `reports`)

Query: `countries` (comma-separated ISO3 codes or country names, 1 to 25; duplicates
removed in order, a territory name resolves to its sovereign), `format` (`json`, the
default, or `csv`), `gaps` (`true`, the default, or `false`). Read-only; built from the
Query_Engine Tools (`country_summary`, `country_rank`, `gap_summary`), so every figure
equals the one `GET /stats/country/{iso3}` and the chat give. Responses carry
`Content-Disposition: attachment; filename="ocean-protection-report-week{N}-{YYYY-MM-DD}.{json|csv}"`
(date in UTC) and `Cache-Control: no-store`.

- JSON: `{"metadata": {report_version, generated_at, data_week, statistics_built_at,
  selection, contains}, "countries": [<section>, ...], "totals": <object or null>,
  "notices": {...}}`. A `<section>` holds `iso3`, `name`, the figures (`eez_km2`,
  `protected_km2`, `pct_protected`, `highly_protected_km2`, `pct_highly_protected`,
  `important_km2`, `important_protected_km2`, `pct_important_protected`,
  `unprotected_important_km2`, `pct_important_unprotected`, `pressure_level`),
  `dataset_region_counts` (counts only), `rank` (`{rank, of, tied}` for
  `pct_protected` and `pct_important_protected`), `gaps` (`{included, available,
  week, gap_features, fully_unprotected, by_dataset, note}`; `week` is the week of the
  gap file the counts come from, and `note` says so when it differs from the
  statistics week), `territory_note`,
  `important_note` and `missing` (the fields that are null). A missing figure is
  `null`, never 0. `important_note` is set when a country has 0 km2 of important area
  in the datasets loaded so far (then the share is null). `totals` is null for one
  country; otherwise sums of the sections and the shares of those sums, with
  `left_out` and `no_important_area`. `notices` carries the banner text word for word,
  the method notes, the highly-protected definition (named as proposed while the
  statistics file's `highly_protected.notes` contains "Proposed"; decision 11 was settled
  on 24 Nov, so the wording changes at the next `build_stats.py` run), the pressure
  and gap notes, the sources with licence and citation (only those behind the
  figures), `imma_derived` and `not_recorded` (sources whose licence or citation is not
  recorded, today EBSA).
- CSV: one table, 29 columns (includes `gap_week` and `gap_note`), one row per country in the order chosen, UTF-8 with a
  byte order mark, `\r\n` line ends. Missing values are empty cells. Text cells that
  start with `=`, `+`, `-`, `@`, tab or carriage return get a leading apostrophe. The
  banner and notice are repeated in the `notice` column of every row.
- Errors (fixed sentences, no paths): 422 for none or more than 25 countries, a bad
  `format`, or a name that matches nothing or is ambiguous (the detail names the value
  and, for ambiguous, up to 5 candidates); 503 "Country statistics have not been built
  yet." Missing gap data is not an error: each section says gaps are not available.
- Licence: derived statistics only. No geometry, no region or gap rows, no source
  record names (see the licence findings in section 2 and open decision 15 for IMMA).
  Gap figures are counts.
- Measured (20 Nov, development machine): 25 countries with gaps as CSV 77 to 147 ms.

### GET /glossary (IMPLEMENTED, 24 Nov)

`{"groups": [{"id", "label", "terms": [{"id", "label", "definition"}]}]}`. Groups in this
order: `dataset` (Datasets), `region_type`, `category` (Filter categories), `metric`
(Statistics), `protection_level`, `establishment_stage`, `site_type`, `wdpa_status`,
`iucn_category`; terms in file order (52 today). Built by `backend/services/glossary.py`
from `backend/config/ontology.json`, the vocabulary the chat uses, read once per process
(restart after an edit). `definition` is the concept's optional `glossary` text (plain
words for visitors) when it has one, otherwise its `definition`; the ontology `definition`
stays the precise one for the chat and the knowledge base. Synonyms, sources and internal
fields are not sent. 503 `"The glossary is not available."` when the file cannot be read
(the reason is only logged). Read-only.

### POST /api/chat (IMPLEMENTED, spec `chat`)

Body: `{"message": <string>, "filters": <filter state, optional>}`. `message` is trimmed and
must be 1 to 500 characters (`MAX_MESSAGE`), else 422. `filters` is the filter state of
section 4; unknown keys are ignored and invalid values are treated as absent
(`sanitise_filters`). Read-only: nothing on the server changes, and no message or data
leaves the server (rules only, no language model; open decision 19 A).

Reply (always 200 for a valid body):
`{"reply", "intent", "commands", "offer", "table", "week", "tools", "imma_derived"}`.
- `reply`: plain text, may contain line breaks. When it gives figures it ends with
  "Week N data, indicative only."
- `intent`: one of `help`, `clear_filters`, `define_region`, `region_summary`, `show_region`,
  `zoom_world`, `zoom_by`, `pan`, `show_gaps`, `query_gaps`, `gap_summary`, `query_countries`,
  `country_rank` (where one country stands: "where does Fiji rank?"), `rank_countries`
  (a list of the top or bottom countries), `compare` (also "is Fiji more protected than Tonga?"),
  `list_regions`, `filter_datasets` (with a country too: "show EBSA and KBA for Brazil"),
  `filter_category`, `filter_name` (also "filter by name X"), `select_country` (also "filter by
  Fiji"), `zoom_country` (also a named place: "zoom in on the Sargasso Sea", "highlight the
  Great Barrier Reef"), `country_summary`, `category_summary`, `unknown` (the first match in
  this order wins; `backend/services/chat/rules.py`). `region_summary` also answers "combined, how
  protected are Fiji, Tonga and Samoa?" (2 to 25 countries named with a word such as combined,
  together, total or group). Zoom amounts can be digits or the words one to three.
- `commands`: map commands of section 5, run at once by the chat panel. The route keeps
  only actions in `ACTIONS` (`backend/services/query_engine/map_tools.py`) that pass
  `validate_commands`; if any command fails the check, all are dropped and an error is
  logged.
- `offer`: `{"label", "commands"}` or null, shown as a "Show on map" button and run only
  when pressed. Dropped (null) when its commands fail the same check.
- `table`: `{"caption", "columns", "rows", "total"}` or null. Cells are formatted strings;
  `total` is the number of matches before the row limit (5 by default, 20 at most).
- `week`: the data week behind the figures, or null when the reply has no figures.
- `tools`: names of the Query_Engine Tools that ran, in order.
- `imma_derived`: true when a figure came partly from IMMA data.

Additions (25 Nov, spec `knowledge-and-agent`, additive; the reply now has 11 keys):
- Request: optional `history` (list of `{"role": "user"|"assistant", "text"}`; the agent
  uses at most the last 6, nothing is stored) and `session` (opaque string, at most 64
  characters used, for the per-session limit).
- `engine`: `"agent"` (Bedrock) or `"rules"`. `intent` is `"agent"` when the agent answered.
- `citations`: list, always empty until the knowledge base exists.
- `fallback_reason`: null when the agent answered, else why the rules did: `disabled`,
  `limit`, `budget`, `timeout`, `throttled`, `access_denied`, `unavailable`, `error`,
  `grounding`, `tool_limit`, `empty_reply`, `input_too_large`, and the guardrail reasons
  `guardrail:off_topic`, `guardrail:blocked_phrase` (the message never reached the model) and
  `guardrail:too_long`, `guardrail:link`, `guardrail:markdown` (the model's reply was rejected).
- Guardrails (24 Nov, `backend/config/guardrails.json`, read by `backend/services/guardrails.py`, checked by
  `python scripts/check_guardrails.py [--try "message"]`). Settings, edited in the file and deployed (no admin
  page): `enabled`, `mode` (`strict` refuses a message the chat rules do not understand that holds no word
  from the ontology or `allowed_terms`; `lenient` skips that test), `use_ontology_terms`, `allowed_terms`,
  `blocked_phrases` (attempts to change the assistant's instructions, refused in both modes), `refusal_message`
  and `example_questions` (the fixed reply), `followup_max_words` (a short follow-up after an on-topic turn is
  allowed), `max_reply_chars` and `block_links_and_markdown` (checks on model-written replies). The file is
  re-read when it changes. A missing or invalid file means the built-in defaults, never "allow all"
  (`GET /agents` shows `guardrails.config_valid` and the problems). Not settable: the number grounding check
  and the map command allow-list stay in code. On the page's chat (`POST /agents/ask`) a refusal comes back as
  `intent: "general"`, `intent_source: "guardrail:<rule>"`, `summary_source: "guardrail"`, with no model call;
  on `POST /api/chat` the agent is skipped and the rules answer. Not covered: the explanation agent's
  executive summary, whose numbers are checked but not its length or markdown.
- The agent is enabled in `backend/config/agent.json` since 25 Nov (Claude Haiku 4.5,
  `eu.` profile, IMMA-derived figures allowed; decision 19 E). Override with
  `CHAT_AGENT_ENABLED=false`. The code defaults (file missing or broken) are off and
  withholding. With `allow_imma_derived: false`, IMMA-derived fields are removed from
  Tool results before they reach Bedrock, and wholly IMMA-derived results (gaps, IMMA
  regions, rankings or filters on an important-area metric) are withheld.
- The agent does not return `offer` (always null); the rules still offer "Show on map".

Unknown countries, data not built and empty results are answers (200 with a sentence),
not errors. Not cached beyond the loaders. Checked 24 Nov on week 4 data, local server:
"how protected is France" (`country_summary`), "top 5 countries by protected"
(`rank_countries`, table), "countries with protected below 1%" (`query_countries`, 62
matches), "show only EBSA" (`setFilters` with `datasets: ["EBSA"]`), "zoom to Fiji"
(`zoomTo` FJI; since 27 Nov the chat tool `map_zoom_to` with a country returns `zoomTo` then
`selectCountry` for the same country, so the country and its waters are highlighted; a
bounds zoom is unchanged).

Decision, 27 Nov (the user, after the tester's finding): GET /gaps and GET /well-protected answer 200 with matched 0 for an iso3 that matches nothing, including a code that is not a country (ZZZ). This is deliberate and matches /gaps: a real country with no results (Fiji has no well protected area) must also give 200 and an empty collection, and a 404 would need a country list in these routes. /countries/{iso3}/summary and the other id routes keep 404 for unknown ids.

## 4. Filter state (IMPLEMENTED)

One object shared by the UI, the API calls and chat. All fields optional; an
empty array, null or empty string means "no filter" (empty `datasets` means all
datasets).

```json
{
  "datasets": ["WDPA", "EBSA"],
  "country": "FJI",
  "categories": ["protected_area", "important_area", "pressure"],
  "nameQuery": "reef",
  "gapsMode": false,
  "gapTypes": []
}
```

- `datasets`: array of dataset ids (section 2). Several at once. Since 26 Nov the map shows
  WDPA as two layers with their own ids, `MPA` (SITE_TYPE PA) and `OECM` (SITE_TYPE OECM), and
  the page starts with `["MPA", "OECM", "EBSA", "IMMA"]`. `WDPA` is still accepted everywhere
  (chat, commands, share links) and the browser's `setFilters` turns it into `MPA` and `OECM`.
  The data, `/regions`, the statistics and the graded endpoints keep the single dataset `WDPA`.
  The chat's `map_set_filters` accepts `MPA` and `OECM`; gap types do not (they are protected
  areas, not important areas).
- `countries` (26 Nov, decision B option a): array of 2 to 25 ISO3 codes selected at once, or
  `[]`. `country` stays the one focused country (the last one added) and keeps its meaning for
  `/regions`, `/gaps`, the stats panel and the national view; `countries` is used only by the
  "Compare countries" card (`countryCompare.js`, figures from `GET /api/report` with
  `format=json&gaps=false`, its `totals`), the national view (highlights every country) and the
  Reports panel's "Use selected country". Ctrl-click or Cmd-click on the map adds or removes a
  country (`toggleCountry`); a plain click, the search box, chat or a share link set `country`
  alone and end the multi-selection (`setFilters` clears `countries` when `country` is given
  without it). Not in share links; chat ignores the key.
- `regionName` (26 Nov): the name of a custom region defined in chat ("Pacific region") for the
  `countries` above, or `""`. Set by the chat command `setFilters {countries, country, regionName}`
  (tool `map_define_region`); any other change of `countries` clears it. The chat receives it with
  the filter state, so "How protected is the Pacific region?" uses the Query_Engine tool
  `group_summary` (the report's totals). Commands that set `countries` also re-frame the selection
  (window event `refitselection`). Not stored on the server, not in share links.
- `overlap` (26 Nov): `"off"` (default, layers drawn on top of each other), `"types"` (where
  the ticked important-area datasets overlap, 2 or more) or `"categories"` (only where the
  ticked categories "Already protected" and "Should be protected" overlap). Other values are
  ignored. While it is not `"off"`, `regions.js` and `wdpaFull.js` draw nothing and
  `overlaps.js` draws `GET /overlaps` for the view (from zoom 4). Not in share links.
- `country`: one ISO3 code, upper case.
- `categories`: array of `region_type` values (section 2). See OPEN item 2.
- `nameQuery`: case-insensitive substring of the region name.
- `gapsMode`: boolean, default false. True draws the gap layer from `GET /gaps`.
- `gapTypes`: array of important-area dataset ids for the gap layer; `[]` means
  all. `gaps.js` turns it into `/gaps?types=` and also passes `country` as `iso3`.

The state lives in `frontend/js/state.js`: `getFilters()` returns a copy;
`setFilters(partial)` merges known keys only and notifies subscribers once,
and only if something changed; `subscribe(fn)` returns an unsubscribe
function, and a listener that throws does not stop the others. Debug handle:
`window.__filterState`. Every panel and layer reads from it (`regions.js`,
`filtersPanel.js`, `countrySearch.js`, `nationalView.js`, `statsPanel.js`).
Chat changes filters only through the commands below, never by touching the DOM.
`regions.js` turns the state into `/regions` parameters (`datasets`, `category`,
`iso3`, `q`).

## 5. Map commands from chat (IMPLEMENTED)

Chat returns commands; the frontend executes them with
`window.executeMapCommand(command)` (also exported as `executeCommand` from
`frontend/js/commands.js`). It takes one command or an array (run in order), is
async, never throws, and returns `{ok, action, ...}` per command, with `reason`
when `ok` is false. A command is an object with an `action` and parameters:

| action | parameters | effect |
|---|---|---|
| `zoomTo` | `country` (ISO3) or `bounds` `[west, south, east, north]` | move and zoom the map |
| `setFilters` | partial filter state (section 4) | update the filters |
| `showLayers` | `datasets` (array of ids) | switch dataset layers on, others off |
| `selectCountry` | `country` (ISO3) | national view: zoom and highlight country and EEZ |
| `setGapMode` | `enabled` (boolean), optional `types` (array of dataset ids) | gap layer on or off; omitted `types` leaves `gapTypes` as is |
| `zoomBy` | `delta` (whole number -3 to 3, not 0) | zoom in (positive) or out, clamped to the map's limits; returns `zoom` reached |
| `panBy` | `direction` (`north`, `south`, `east`, `west`, any case) | move the map by a third of its size |

Unknown actions return `{ok: false, reason: "unknown action"}` and change nothing.
Details as built: `setFilters` accepts the keys nested under `filters` or flat on
the command, normalises them (dataset ids upper case, categories lower case) and
lists rejected keys, and also accepts `gapsMode` (boolean only) and `gapTypes`;
`setGapMode` returns `{ok, action, gapsMode}` plus `gapTypes` when given, and
fails when `enabled` is not a boolean or `types` is not an array of strings;
`showLayers` with `[]` means all datasets; `selectCountry`
with `null` clears the selection; `zoomTo` with a `country` moves the map only and
does not change the filters; `zoomTo` bounds need west < east (no antimeridian
wrap).

## 6. Proposed endpoints (PROPOSED)

None of these exist. Names and shapes are the starting point for whoever
builds them. (The filtered `/regions`, `/releases`, `/stats/definitions` and the
country stats endpoints and `/gaps` that used to be listed here are built: see section 3.)
- **Data sources.** Moved to section 3 (`GET /sources`, IMPLEMENTED).
- **Chat.** Moved to section 3 (`POST /api/chat`, IMPLEMENTED).
- **Report.** Moved to section 3 (`GET /api/report`, IMPLEMENTED).

## 7. Frontend module contract (IMPLEMENTED)

- `frontend/app.js` is the entry point and only wires modules together.
- Feature code lives in `frontend/js/` as ES modules. To add a feature,
  create a module there, then add one import and one call in `app.js`.
- Shared exports: `map` from `js/map.js` (the one Leaflet map),
  `API_BASE` from `js/config.js`, `showRegionDetails` from `js/details.js`.
- Map panes: `countriesPane` z-index 250, `eezPane` 260. Leaflet's default
  overlay pane (400) holds regions; `gapsPane` 420 holds gaps, so gaps draw over
  and click before regions. Anything new that must stay clickable goes at 400 or
  above.
- Styles: `layerStyles.js` holds one style per dataset; every outline dash is
  unique and none uses the EEZ dash `6 4` (WDPA solid 1, GFW solid 2.5, MPATLAS
  `1 4`, EBSA `3 3`, IMMA `10 3 2 3`, KBA `14 4`, ISRA `8 3 1 3 1 3`). Gaps are
  `#a3157f` with a hatch (`GAP_STYLE` in `gaps.js`).
- Colours (decision 23 Nov, the user): every dataset and both map outlines have a clearly
  different hue, replacing the earlier "green protected, blue important" families. WDPA
  `#007a3d` green, MPATLAS `#7a4a1e` brown, EBSA `#1565c0` blue, IMMA `#6a6a00` olive, KBA
  `#111111` black, ISRA `#311b92` indigo, GFW `#b71c1c` red (`layerStyles.js`); country
  borders `#7f8c8d` grey, EEZ `#006d77` dark teal (`boundaries.js`, was `#0077be`). All
  dataset and EEZ colours keep >= 3:1 contrast against OSM water `#aad3df`. They were chosen
  to maximise the smallest CIEDE2000 difference to each other and to the reserved colours
  (gaps `#a3157f`, national view `#e67e22`/`#d35400`, upload `#8e44ad`); closest pairs are GFW
  vs `#d35400` (17.5), ISRA vs upload (18.7), MPATLAS vs GFW (19.8). The filter swatches and
  the legend read these constants, so change colours only there.
- `legend.js` also lists "Country borders" and "Exclusive Economic Zones (EEZ)" at the top
  while their "Map outlines" boxes are ticked. `filtersPanel.js` fires the window event
  `outlinestoggled` with `{id: "countries" | "eez", on}` when a box changes; both start on.
- `details.js` writes with `textContent` only (no `innerHTML`; uploaded names
  are untrusted). Exports `showRegionDetails` and `showGapDetails`.
- Modules (all in `frontend/js/`): `state.js` (filter state), `regions.js`
  (regions layer, follows the state, picks the week from `/releases`),
  `boundaries.js` (country and EEZ layers, clickable, indexed by sovereign ISO3;
  exports `getCountryLayers(iso3)`, `whenBoundariesLoaded()`, `COUNTRY_STYLE`,
  `EEZ_STYLE`), `countries.js` (`/stats/countries` list and search),
  `nationalView.js` (highlight and zoom for the selected country; fires the
  window event `nationalview` with `{iso3, hasLand, hasEez, missing}` and exports
  `getNationalViewInfo()`), `countrySearch.js`, `filtersPanel.js`,
  `statsPanel.js`, `commands.js`, `layerStyles.js`, `gaps.js` (gap layer, follows
  `gapsMode`, `gapTypes` and `country`; fires `gapsresult` with
  `{status, matched, summary}`, status `ok`, `empty`, `not_built`, `unreachable`
  or `error`), `gapsPanel.js` (toggle and type checkboxes), `legend.js` (rows for
  the drawn datasets and gaps, IMMA citation; listens to `regionsdrawn` from
  `regions.js`, detail `{datasets}`, and to `gapsresult`), `dataNotes.js` (the
  "Data notes" card; reads `GET /quality/report` only and shows its counts, it
  changes no response shape), plus `upload.js`, `details.js`, `map.js`,
  `config.js`.
- Reveal the gaps (spec `insights`): `reveal.js` (`initReveal()`) is active exactly
  when `gapsMode` is on and the latest `gapsresult` for the current
  `gapsMode|gapTypes|country` has status `ok`. While active, `layerStyles.js`
  (`setProtectedDimmed`, `isProtectedDimmed`, `PROTECTED_DIM_FILL = 0.1`) gives
  protected features (WDPA, MPATLAS, or `region_type` `protected_area`) fill opacity
  0.1, with colour, weight and dashes unchanged. `regions.js` exports
  `restyleRegions()` to re-apply styles without a request. `reveal.js` fires the
  window event `revealchange` with `{active}`, which `legend.js` listens to. The gap
  pane carries the class `gaps-pane`, plus `reveal-pending` while a gap result is
  awaited (opacity 0, faded in by CSS; transitions off under
  `prefers-reduced-motion`). `gapsPanel.js` shows the indicative note
  `#gaps-reveal-note` (`role="status"`) while `gapsMode` is on.
- Reports (spec `reports`): `reportPanel.js` (`initReportPanel()`, mounts
  `#report-panel`: country picker from `countries.js`, chosen list, CSV or JSON choice,
  Download, "Open printable report", `role="status"` line; reads only the filter
  state's `country` and never changes a filter or the map) and `reportView.js`
  (`openReportWindow()` opens the window straight from the click with "Preparing report..."
  and returns null when the pop-up is blocked; `fillReportWindow(w, report)` builds the
  printable page in it from the report JSON with text nodes only; `openReportView(report)`
  does both in one step and returns false when blocked). The panel opens the window before
  the request and closes it again when the request fails (24 Nov). Neither
  uses `innerHTML`; a test reads the source to check that.
- Chat (spec `chat`): `chatPanel.js` (`initChatPanel()`; also exports `buildTable` and
  `runCommands`) mounts `#chat-panel` ("Ask the map"): heading `#chat-panel-title`, the log
  `#chat-log` (`role="log"`, `aria-live="polite"`), a `role="status"` line ("Thinking..."),
  and a form with the labelled input `#chat-input` (`maxlength` 500) and a Send button. It
  POSTs the message with `getFilters()` (20 s timeout), shows the reply, the table and the
  offer button, and runs `commands` through `window.executeMapCommand` only, adding a
  "Could not ..." line for each command that returns `ok: false`. It never changes the
  state or other DOM itself. Server text goes in through `textContent` only. A sequence
  number drops a reply that is no longer the latest.
- Shareable link (24 Nov): `shareLink.js`. The view lives in the URL fragment:
  `#v=<lat>,<lng>,<zoom>&ds=<ids|all>&cat=<region types>&c=<ISO3>&q=<name>&gaps=1&gt=<ids>`.
  `v` is always written; each filter only when it differs from the state the page opens with
  (`ds=all` means every dataset, an absent `ds` the opening datasets). `parseLink(hash)`
  checks every value (known dataset ids, `region_type` values, important-area ids for `gt`,
  three letters for `c`, at most 100 characters for `q`, latitude within 90, whole zoom 0 to
  18, longitude wrapped) and drops anything else; `buildLink(filters, view)` writes it.
  `applyLinkState()` is the first call in `app.js`, so panels and layers start from the
  shared state; with a country it waits for the first `nationalview` event (at most 15 s)
  and then applies the link's map position, so the sender's zoom wins over the national
  view's fit. `initShareLink()` keeps the address up to date with `history.replaceState`
  (no new history entries; 300 ms after a filter change or `moveend`) and fills
  `#share-panel` ("Share this view": read-only `#share-link`, a Copy button using the
  clipboard API with a select-and-copy fallback, a `role="status"` line). Not in the link:
  uploaded files and the clicked region.
- Glossary (24 Nov): `glossary.js` (`initGlossary()`; also exports `normalise` and
  `cleanGroups`) fills `#glossary-panel` (under the legend) from `GET /glossary` once at
  start: heading, a labelled search box `#glossary-search`, a `role="status"` line, and one
  closed `<details>` per group with a `<dl>` of terms. Typing narrows the terms (label and
  text, case and accents ignored), opens the groups that match and says how many match.
  Read-only (imports only `config.js`), `textContent` only; "Glossary not available." on
  any failure.
- Regions layer (spec `regions-coverage`): `regions.js` (`loadRegions()`, `restyleRegions()`,
  `whenRegionsSettled()`; also exports `paddedBox`, `covers`, `sampledDatasets`, `buildQuery`,
  `describeCoverage` for tests) asks `GET /regions` for the map view plus 25% and the integer zoom
  level, again only when the view leaves the loaded box, the zoom level or the ticked datasets
  change, after the map has been still for 300 ms. It draws with one canvas renderer, point sites as
  circle markers (from zoom 6), the new layer before the old one is removed, and keeps the layer on
  a failed request. It no longer moves the map on first load. `#regions-status` says how many
  regions are drawn of how many are in the area, how many are too small to see at this zoom, and
  whether the result was capped. A static test reads the source (no `innerHTML`, canvas, request
  carries `bbox` and `zoom`).
- Debug globals kept on `window`: `__demoRegionsLayer`, `__demoCountriesLayer`,
  `__demoEezLayer`, `__demoCountryIndex`, `__demoGapsLayer`, `__filterState`, and the public
  `executeMapCommand`. Do not rename them without checking for tests that use them.
- DOM ids in use: `map`, `selected-region`, `dataset-breakdown`,
  `dataset-upload`, `upload-status`, `country-search`, `country-search-input`,
  `filters-panel`, `filter-name`, `country-panel`, `regions-status`,
  `gaps-panel`, `gaps-toggle`, `gaps-status`, `legend`, `data-notes`, `report-panel`,
  `report-country-input`, `report-country-list`, `chat-panel`, `chat-panel-title`,
  `chat-log`, `chat-input`, `glossary-panel`, `glossary-search`, `share-panel`,
  `share-panel-title`, `share-link`, and `gap-type-<ID>`
  (one checkbox per important dataset).
- `progress.js` fills the DOM id `build-status` (under the page title) from
  `frontend/requirements-status.json`, read with `cache: "no-store"`. The file holds
  `total_weeks` (6) and, per week, `week`, `date`, `published` and a list of the NEW
  must-have requirements `{id, text, done, note}` (requirements are cumulative, so a week
  lists only what is new). The line "Status: Week 1-N requirements implemented" and the bar
  (filled N of 6, `role="progressbar"`) use the largest N for which weeks 1 to N are all
  published and every requirement in them is `done: true`. A week with `published: false`
  is never implemented. If the file is missing or malformed the line says "Status: not
  available" and no bar is drawn. The flags are a human judgement: set `done` to true only
  after the requirement has been run and looked at, and write what was checked in `note`.
  UPDATE 26 Nov: a requirement may carry an optional `blocked_by` string (for example
  "GFW pressure data (due 2026-12-05)") when it cannot be finished because data is missing;
  leave it out when the work can be done now. `progress.js` ignores it. This file is the
  single source of truth for what is done and open: `docs/requirements-checklist.md` was
  removed on 26 Nov (it is in git history), and `python scripts/open_work.py` prints the open
  items by week from this file (BLOCKED when `blocked_by` is set, otherwise BUILDABLE).
- UPDATE 26 Nov: the text below describes the single WDPA row. Since 26 Nov there are two
  rows, `filter-dataset-MPA` and `filter-dataset-OECM`; `wdpaFull.js` draws the features of the
  ticked ones (split with `GET /layers/wdpa/site-types`; MPA keeps the WDPA style, OECM is
  maroon `#500018`, dash "6 2 2 2"), puts status text in each ticked row, unticks both on a load
  failure, and fires `wdpafull` with `{on, layers}` (`layers` lists "MPA" and/or "OECM").
  If the OECM list cannot be loaded, everything is drawn as MPA and the OECM row says
  "cannot be told apart from MPAs right now".
- `wdpaFull.js` draws WDPA. It follows the filter state: the existing Datasets row
  `filter-dataset-WDPA` ("WDPA: protected areas and OECMs") is its switch, so chat commands
  that set `datasets` work too. While `datasets` contains `WDPA` it loads `GET /layers/wdpa`
  once and draws it on the Leaflet pane `wdpaFullPane` (z-index 300, between the EEZ pane 260
  and the region overlays 400) with a canvas renderer, outline only and not clickable, styled
  with the `WDPA` entry of `layerStyles.js`. Removing `WDPA` from `datasets` removes it;
  re-ticking reuses the loaded data. Status text goes in that row's `.filter-status`:
  "loading...", "not built yet" (route answered 503) or "failed to load" (any other failure;
  in both failure cases it also removes `WDPA` from `datasets`), and "hidden by category
  filter" when `categories` is not empty and lacks `protected_area`. It fires the window
  event `wdpafull` with `{on}` so `legend.js` lists WDPA while the layer is on. Since 24 Nov the
  country and name filters apply to this layer, in the browser on the data already loaded (no new
  request), with the rules of `GET /regions`: `country` matches the feature's semicolon-separated
  `iso3` against the sovereign's code plus its territory codes (`ISO_TER1` of the EEZ pieces indexed
  under it, so FRA includes NCL, PYF and 10 more), and `nameQuery` is a case-insensitive substring
  of `name`. With no match the row says "no WDPA areas match the country or name filter" and the
  legend drops WDPA. One canvas renderer is reused for every filtered layer. WDPA is drawn only
  when it is ticked.
- **Map rule (decision 23 Nov): a dataset is drawn only when its box is ticked.** With
  `datasets: []` the map draws nothing. This changes the map only: in the filter state and
  for the `GET /regions` API, `datasets: []` still means "all". `regions.js` sends
  `GET /regions` only the ticked datasets without `WDPA` (WDPA has its own full layer). When
  nothing is ticked it sends no request and the status line says "Tick a dataset to show it on
  the map"; when only `WDPA` is ticked it sends none and says WDPA is drawn as the full layer.
  A category, country or name filter with no dataset ticked also draws nothing. Since spec
  `regions-coverage` the ticked datasets are not a fixed sample of 300 any more: `regions.js` sends
  the visible box (the map view plus 25%) and the zoom level, and the server returns every region
  big enough to see (see "View-based requests" under `GET /regions`). The route still answers a
  request without `bbox` and `zoom` exactly as before.
  A chat command that sets `datasets` to `[]` now clears the map. The page opens with
  `datasets` = `["WDPA", "EBSA", "IMMA"]` (`INITIAL_DATASETS` in `state.js`, decision 24 Nov), so
  the map is not empty at load.
- `regions.js` exports `whenRegionsSettled()`, a promise that resolves (never rejects) once its
  first refresh has finished, whatever the outcome. `filtersPanel.js` ("no data yet") and
  `dataSources.js` (red badges) wait on it before their extra `/regions` checks. They used to
  wait for the first `regionsdrawn` event, which they could miss when nothing is drawn at start.
- `dataSources.js` fills the DOM id `data-sources` (the "Data sources" card, between
  "By dataset" and the selected-region box). It reads `GET /stats/summary` and
  `GET /regions` and changes no response shape. The summary has counts for WDPA
  (`wdpa_polygons` plus `wdpa_points`, shown as one total), EBSA (`ebsa`) and IMMA
  (`imma`); those rows get a green badge "N regions". For any other dataset id the card
  asks `GET /regions?week=<latest>&datasets=<ID>&limit=1` after the map's first draw:
  `matched` 0 gives a red badge "not available", more than 0 a green badge. If a request
  fails the badge stays grey ("not in the summary"), so "not available" is only shown
  after a zero was seen. Planned release dates (KBA 21 Nov, ISRA 28 Nov, GFW 5 Dec 2026)
  are plain text copied from the release plan in section 2.
- `filtersPanel.js` also shows (a) a colour square per dataset, taken from
  `DATASET_STYLES` in `layerStyles.js`; (b) "no data yet" and a disabled box for a
  dataset whose `matched` is 0 in `GET /regions?week=<latest>&datasets=<ID>&limit=1`
  (nothing is marked if `/releases` or `/regions` fails); (c) a "Map outlines" group with
  two boxes, `outline-countries` and `outline-eez`, ticked by default. They hide or show
  the Leaflet panes `countriesPane` and `eezPane` (`style.display`). They are not part of
  the filter state, so the Datasets boxes are unaffected by them, and chat commands cannot
  change them. A hidden pane also hides the country highlight and blocks clicks on it.

## 8. Open decisions

1. **MPA and OECM.** The requirements treat MPA and OECM as separate layers;
   the schema has one `WDPA` dataset that includes OECM sites. Decide whether to
   split them (and how, from the metadata) or keep one layer. Data check: WDPA `SITE_TYPE`
   separates them cleanly (17,709 PA and 285 OECM across polygons and points),
   and the updated WDPA loader keeps it in `metadata`. (`OECM_ASMT` is filled in
   on every row, so it is not a usable discriminator.) MPAtlas is not on the portal's
   release schedule, and the portal describes WDPA as "marine protected areas
   worldwide", so "MPA" most likely means WDPA protected areas (`SITE_TYPE` PA)
   and OECM means `SITE_TYPE` OECM. Confirm with the organizers.
   DECIDED 26 Nov (the user asked for the split; organizers not asked): split on the map
   only. MPA = WDPA `SITE_TYPE` PA, OECM = `SITE_TYPE` OECM, as two filter rows and map layers
   (section 4, `GET /layers/wdpa/site-types`). The data, `/regions`, the statistics and the
   graded endpoints keep one `WDPA` dataset; protected coverage still counts both.
   Multi-select (spec `country-interaction-and-filters` open decision B): DECIDED 26 Nov (the
   user, option a): several countries at once; the statistics and the report show them
   together. Not built yet; the shape is defined when it is designed.
2. **Category names.** The requirements filter by "already protected, should be
   protected, pressure". The schema's `region_type` values are `protected_area`,
   `important_area`, `pressure`. This document assumes they correspond; confirm.
3. **Statistic definitions.** "Highly or fully protected" and "pressure level"
   are not defined anywhere in the code. Define them (the portal names GFW, due Week 6 on 5 Dec, as the pressure
   layer, so pressure level cannot be built or tested before then, and how a
   level is calculated from fishing activity is still undefined) before building
   the stats endpoint. MPAtlas offers a basis
   for "highly or fully protected" (item 11). Its activity columns (fishing,
   mining, anchoring and so on) describe what is allowed inside a zone, not
   pressure on the ocean, so they should not be used as "pressure level"
   without asking.
   Proposed approach: keep both definitions in a config file (for example
   `backend/config/metrics.json`), not in code. It holds `highly_protected_levels`
   (default `full`, `high`) and a `pressure` block that names a method plus its
   thresholds and level labels. Methods are named functions chosen by the config;
   formula strings are never evaluated at runtime. The active definitions are
   shown in the app. Build it with the stats endpoint; pressure thresholds wait
   for GFW (5 Dec).
4. **Country joins.** `/regions` has semicolon-separated `iso3`, and
   Natural Earth's `ISO_A3` is known to hold `-99` for a few countries. Decide
   the join key, probably `ADM0_A3`.
   Checked on the real data (task 3.2):
   - Land file, 177 features: `ISO_A3` is `-99` for 5 (Norway, France, N. Cyprus,
     Somaliland, Kosovo). `ADM0_A3` is never `-99` and has no duplicates. They differ
     elsewhere for W. Sahara (ESH/SAH), Palestine (PSE/PSX), S. Sudan (SSD/SDS).
   - Of the 153 sovereigns, 128 match land by either code (124 by both, FRA and NOR by
     `ADM0_A3` only, so 126 by `ADM0_A3` in all). ESH and PSE match by `ISO_A3` only (2). 25 have no land
     feature at all (small islands, 1:110m): ATG BHR BRB COM CPV DMA FSM GRD KIR KNA
     LCA MCO MDV MHL MLT MUS NRU PLW SGP STP SYC TON TUV VCT WSM.
   - 49 land features match no sovereign: landlocked countries (not in the 153), and
     territories with their own outline (NCL, PRI, FLK, GRL, ATF, ATA) plus N. Cyprus,
     Somaliland, Kosovo, S. Sudan (SDS).
   - `/stats/country/{iso3}` `territories` is an object keyed by the EEZ `ISO_TER1`
     code: `{name, eez_km2, protected_km2, pct_protected}`. The sovereign's own
     piece uses the sovereign code (FRA, AUS and USA each list several territories); FJI has one key
     (`FJI`). The key `none` is a piece with no `ISO_TER1` (AUS `none` is Macquarie
     Island): show it by its `name`, it has no code.
   - Regions (week 3, 18653 rows, 336 null `iso3`): 905 tokens are not sovereign codes
     (62 distinct, 849 rows). Top: ABNJ 92, VGB 55, NCL 55, SJM 43, PYF 40, ATA 40,
     CYM 39, GLP 36, VIR 33, PRI 31. `ABNJ` is the only non-3-letter token. `eez.parquet`
     maps 46 territory codes to one sovereign each and resolves 46 of the 62 distinct
     tokens (699 of 905). Unresolved (16): ABNJ, ATA, HKG, ALA, AZE, KAZ, TKM, SAB,
     SIN, BVT, SVA, GMT, VCD, LVT, DNM, GBF.
   - EEZ: all 153 sovereigns have EEZ outlines in `/eez` (282 features). Pieces per
     sovereign: min 1, max 23 (FRA 23, GBR 18, USA 15, ESP 8, NLD 7, AUS 6, NOR 5).
   RECOMMENDED RULE: key is the Sovereign_ISO3. (a) Land: match `ADM0_A3 == iso3`,
   then `ISO_A3 == iso3` (covers FRA, NOR, ESH, PSE); also highlight land features
   whose `ADM0_A3` is a territory code of the sovereign (from the EEZ mapping), so
   NCL, PRI, FLK, GRL, ATF show with their sovereign. (b) EEZ: all `/eez` features
   with `ISO_SOV1 == iso3`; fit the bounds to the largest piece plus the land
   outline, not all pieces.
   AS BUILT (`boundaries.js`, `nationalView.js`): (a) land is indexed under both
   `ADM0_A3` and `ISO_A3`, so ESH and PSE are found; the territory-land highlight
   (NCL and the others with their sovereign) is NOT built. (b) all EEZ pieces are
   highlighted, and the map fits the land plus the EEZ piece nearest to it (the
   design rule), worked out per polygon part so the antimeridian does not span the
   world. Since 24 Nov the view is fitted with latitudes limited to 82 degrees (Canada's and
   Russia's EEZs reach 85-86 degrees north, which Web Mercator stretches so much that both opened at
   zoom 2, the whole world), and when the padded fit would still be zoom 2 or less it is fitted edge
   to edge (Russia is 153 degrees wide); every other country keeps its padded fit (checked for all
   153 countries in headless Edge: only CAN and RUS changed, to zoom 3). (c) Regions (IMPLEMENTED in `GET /regions`): the backend
   builds a territory map from `eez.parquet` (`ISO_TER1` -> `ISO_SOV1`, cached). When
   `iso3` is a sovereign code it matches that code plus its territory codes (FRA
   includes NCL, PYF); an exact territory code matches only itself; ABNJ and
   unmapped codes stay unmatched; a missing EEZ file means no expansion, no error.
   Sovereigns without land (the 25 above): no land highlight, use the EEZ only and
   say so in the panel.
5. **Report format.** DECIDED (user, "accept defaults", 20 Nov 2026), spec `reports`:
   JSON and CSV from `GET /api/report`, plus a printable page that the browser saves as
   PDF (no PDF library). Set size 25 countries; CSV is UTF-8 with a byte order mark;
   gap detail is counts only; ranks come from the `country_rank` Tool.
6. **`/regions` sampling.** DECIDED (24 Nov, spec `regions-coverage`, defaults accepted by
   "sure"): the map no longer shows a fixed sample. It asks for the view and zoom level and the
   server returns every region big enough to see there, largest first when capped (default 2,000),
   simplified to half a pixel; the status line says what is too small to see yet. No tiling or new
   infrastructure. Legacy requests are unchanged. Open: the WDPA licence question (a full-layer file
   or more WDPA shapes in the browser versus the "not downloadable" terms), and how WDPA is drawn
   (the full layer of `wdpaFull.js`, or view-based loading; constant `FULL_LAYER_DATASET` in
   `regions.js`), a decision for the team and the organisers.
7. **Deployment data.** The Dockerfile now copies `data/processed`, so the graded
   endpoints work when deployed (`ground_truth.json`) along with the EEZ and country
   outlines. `.dockerignore` keeps `data/processed/releases/` out, because those
   snapshots contain IMMA geometry, so the deployed map shows no protected-area
   shapes (`/regions` returns 503). `data/processed/gaps/` is excluded the same way
   (gaps are derived from IMMA), so `/gaps` also returns 503 when deployed. Decide: ship weeks 1 and 2 only (WDPA and EBSA,
   no IMMA; about 63 MB in git), fetch snapshots from S3 when the container starts
   (needs a task-role read permission, unknown), or settle the IMMA licence. The real
   `docker build` is untested (no Docker here). The EEZ data is CC-BY 4.0: the app
   must cite "Flanders Marine Institute (2024). The intersect of the Exclusive
   Economic Zones and IHO sea areas, version 5. https://doi.org/10.14284/699".
8. **Ground truth endpoints.** `/countries`, `/stats/summary` and
   `/quality/report` return 500 when `ground_truth.json` is missing, unlike
   `/health`. `scripts/build_data.py` now builds `ground_truth.json` and the
   weekly releases, so this only bites on a machine that has not run it.
9. **Raw data and loaders.** `Datasets.zip` holds WDPA plus OECM (a Nov2026
   marine release), EBSA (nested regional zips), EEZ and MPAtlas. It does not
   hold IMMA or KBA, which `loaders.py` expects under `data/raw/IMMA/` and
   `data/raw/KBA/`. KBA is scheduled for Week 4 (21 Nov). IMMA was released in
   Week 3 (14 Nov) but is not in the zip, so it must be downloaded separately
   from the portal (done locally; it is in `data/raw/IMMA/`, git-ignored). The WDPA
   and EBSA loaders were updated for the Nov2026 data and the zipped EBSA layout,
   and are merged into `integration`.
10. **MPAtlas and WDPA overlap (resolved by the overlay).** 1,248 of the 1,567 designated MPAtlas zones
    (80%) link to a WDPA site by `wdpa_pid` or `wdpa_id`; 319 do not. Adding both
    datasets together would double count most of MPAtlas. Proposal: use MPAtlas to
    enrich WDPA with protection level, and treat the unlinked zones as additions.
    The stats overlay merges the shapes, so nothing counts twice and MPAtlas zones
    add only the area WDPA does not already cover (section 3b).
11. **Highly or fully protected.** MPAtlas `protection_mpaguide_level` (from the
    MPA Guide) over the 1,567 designated polygons: full 348, high 205, light 300,
    minimal 67, incompatible 196, unknown 451. DECIDED (24 Nov, the team): full plus
    high counts as "highly or fully protected" (553 zones, about 35%), using MPAtlas
    only. Zones graded unknown (29%) are not counted as highly protected. MPAtlas
    grades zones in 78 countries, so a country with no MPAtlas zones shows 0%,
    which means "not graded", not "no strict protection"; say so wherever the
    figure is shown. WDPA `NO_TAKE` and `IUCN_CAT` are not used as a stand-in.
    Not asked of the organizers.
12. **MPAtlas conditions.** Its metadata says proposed-zone boundaries are
    estimates that must not be shared as official, so proposed zones are excluded
    by default and must be labelled if shown. Affiliated reports must be cited;
    the data ships a "How to cite MPAtlas data" file.
13. **fiona and geopandas.** `fiona` is not pinned in `backend/requirements.txt`.
    The installed fiona 1.10.1 breaks the default `gpd.read_file` of geopandas
    0.14.0. The loaders now pass `engine="pyogrio"`; any other `read_file` call
    without it will crash. Decide whether to pin `fiona`.
14. **Dataset updates.** Week 6 brings an updated WDPA, and the portal says
    solutions must accommodate updated versions of earlier datasets. The
    pipeline must be re-runnable on a new drop: find layers by pattern (done for
    WDPA, whose layer names already changed between releases), keep ids stable
    (WDPA uses `SITE_PID`) and record which data version a build used
    (`manifest.json`). `/regions` now accepts `week` 1 to 6, and the frontend
    picks the newest week from `GET /releases`, so a new week shows up after a
    rebuild without code changes.
15. **IMMA licence.** IMMA is supplied under a non-commercial user licence (CC
    BY-NC-SA 4.0; see `data/raw/IMMA/IUCN-IMMA Terms and Conditions of Use.txt`).
    It forbids passing the original data to third parties, publishing it in
    original form on a website, and any use by or for a for-profit entity
    (clause 3). Derived data may be passed on only under the same terms. Anything
    derived must cite: "IUCN MMPATF (2025) Global Dataset of Important Marine
    Mammal Areas (IUCN-IMMA)", with the month and year of the version used.
    So: keep IMMA out of git and out of the shared bucket (each person downloads
    it from the portal), show the citation in the app, and ask the organizers
    whether serving IMMA outlines through the app is allowed and whether the
    commercial-entity clause affects any team member. Not legal advice.
16. **Spec `country-interaction-and-filters`, its open decisions A to E.**
    A (metric definitions for the frontend): DECIDED, `GET /stats/definitions`.
    B (meaning of "select several regions at once"): OPEN; task 9.1 waits for it.
    C (`GET /sources` for the dataset list): DECIDED (user, 2026-11-20), see
    section 3 and spec `data-ingestion`; until it is built the filters panel uses a
    static list of the section 2 ids. D (territories): DECIDED for regions (`/regions`
    expands a sovereign to its territory codes); the national-view extent follows
    the design rule (item 4, AS BUILT). E (items 1, 2 and 4 above): items 1 and 2
    still need the organizers; item 4 is built as described. Which week the map
    shows: DECIDED, the newest from `GET /releases`.
17. **Spec `map-layers-and-gaps`, its open decisions A to G.**
    A (what a gap is): DECIDED (19 Nov), the unprotected part of each important
    area, with `pct_unprotected`; "no protection" is the 100% case.
    B (what counts as protection): DECIDED (19 Nov), the `metrics.json`
    `protected` definition, the same as the stats.
    C (MPA and OECM as separate layers): DECIDED 26 Nov with item 1: split on the map. Task
    3.7 built another way (MPA and OECM ids in `datasets`, not a separate `siteTypes` state;
    the full layer is split in the browser), so task 2.2 (`site_type` on `/regions`) was not
    needed and is not built.
    D (IMMA licence for derived gap shapes, and the IMMA version date for the
    citation): OPEN, parked with item 15; gap files stay out of git and the image.
    E (pressure highlighting once GFW lands, 5 Dec): OPEN, out of scope now.
    F (category names, item 2): OPEN; gaps show under "Should be protected" and are
    not a fourth category.
    G (clip gaps to EEZs, minimum size): DECIDED (19 Nov), not clipped, no minimum.
18. **KBA data (23 Nov).** The March 2026 release (`KBA_Data.zip` from the portal, unpacked into
    `data/raw/KBA/`) has 16,222 polygons (`KBAsGlobal_2026_March_01_POL.shp`) and 287 points
    (`_PNT.shp`, not loaded). `load_kba` fixes: it picked the points file (the name has `_POL`, not
    "poly"); names now come from `IntName`; `iso3` from `ISO3` ("MOZ; MWI" -> "MOZ;MWI", "---" ->
    null). KBAs cover land, freshwater and sea, so DECIDED (the user, option B): a KBA counts only
    when more than 1 km2 of it lies inside the EEZ pieces (`metrics.json`,
    `important.marine_only.KBA.min_area_at_sea_km2`). That keeps 4,679 of 16,222 (other thresholds
    measured: any touch 5,357, >10% at sea 4,602, >50% 3,776). KBAs entirely on the high seas are
    missed. The rule is applied by `apply_marine_only` in `scripts/build_stats.py` (inside
    `load_features`, so it covers the country stats and `build_gaps.py`), about 80 s, and needs
    `data/processed/eez.parquet`. It is NOT applied in `load_kba`: the weekly snapshots, the map
    layer and the graded counts keep every KBA polygon, because the grader compares
    `/stats/summary` with the full official release (route docstring). So the KBA map layer also
    shows inland KBAs; only gaps and stats are marine. The KBA terms in `KBA_metadata_March2026.docx` forbid
    commercial use and redistribution of the data in original form, whole or in part; derived work
    must stay non-commercial and cite BirdLife International. Not legal advice.
    DECIDED 24 Nov (the user; to be confirmed with the teammate who owns decision 15):
    - Licence: treat KBA like IMMA (decision 15, 20 Nov). Raw KBA stays out of git and the bucket;
      the built files that contain KBA (`releases/week4.parquet`, `gaps/week4.parquet`,
      `country_stats.json`) may go into the bucket and the image. The legend shows the BirdLife
      citation (`KBA_CITATION` in `legend.js`) whenever KBA is on the map or in the gaps.
    - `/stats/summary` gets a `kba` source (16,222), so the breakdown adds up to the total. This
      adds a key to a graded response; the four original keys are unchanged. Chosen because the
      week 4 grader compares the counts with the full release and a missing source seemed more
      costly. Not confirmed with the organizers.
    - KBA counts are polygons only (16,222), like EBSA and IMMA; the 287 point sites are not
      loaded. Not confirmed with the organizers (the full release has 16,509 records).
    - The marine filter above stays as decided.
    The rebuild ran on 24 Nov (`docs/status.md`).
19. **Chat (spec `chat`, decisions A to D).**
    A (engine): DECIDED 19 Nov (the user), rules first. The Bedrock agent of spec
    `knowledge-and-agent` would replace the rules and keep them as the fallback; it is not
    built, so no message leaves the server.
    B (memory): each message is answered from the message and the current filter state only.
    Follow-ups such as "and Tonga?" work only through the selected country. Built that way;
    a history is a later choice.
    C (query results on the map): offered as a "Show on map" button, not run automatically.
    Built that way.
    D (region questions beyond gaps): one Intent, `list_regions`, served from the same
    snapshot files as `/regions` and reading attributes only (no whole snapshot, see the
    `/regions` memory subsection).
    UPDATE 25 Nov (A, B): the agent is built (`backend/services/chat/agent.py`) but off by
    default, so with the shipped settings still no message leaves the server. When enabled,
    the message, the filter state, up to 6 client-sent turns and Tool results go to
    Bedrock in eu-west-3 through an `eu.` inference profile.
    E (IMMA-derived figures to Bedrock, spec `knowledge-and-agent` open decision D):
    DECIDED 25 Nov (the user, reporting the organizers' answer): allowed. Bedrock in the
    team account (eu-west-3, `eu.` inference profile) may receive IMMA-derived figures
    in Tool results; `allow_imma_derived: true`. The same day the user reported that the
    app role may call Bedrock, and the agent was enabled. Not covered by this decision:
    a knowledge base with IMMA content, or any other new place for IMMA data.

## 9. Changing this file

- A change to an IMPLEMENTED shape needs a pull request touching both this file
  and the code, reviewed by whoever consumes it.
- Fill in a PROPOSED item the moment you build it: change the label, correct
  the shape, and note the date in the pull request.
- Record every decision here or in the pull request, not only in chat. A
  teammate in another timezone cannot see a chat thread.

### Chat changes from the 1 Dec evaluation run (Query_Engine VERSION 1.2.1-dev)
- New Tools, also offered to the Bedrock agents (`backend/services/query_engine/fishing_tools.py`):
  `fishing_pressure_ranking {by: areas|countries, country?, dataset?, limit 1..20}` (important areas
  of at least 100 km2 by AIS fishing hours per km2 measured inside them, or countries by hours per
  1,000 km2 of EEZ) and `dataset_counts {country?}` (record counts: worldwide from the graded ground
  truth, or the country card's counts in its waters). Rules intents `fishing_ranking` and
  `count_records`; the fishing reply offers "Show the fishing layer" (GFW added to the shown layers).
- `/agents/ask` routing: a protection, gap or priority question that names an IHO sea area or UN
  region and no country goes to the regional analysis (`threatened_habitats` for "which important
  areas / sites", else `regional_biodiversity_risk`; `intent_source` "keywords:geo-region"). Map moves
  ("zoom to the Mediterranean") keep the team chat. A "how protected is X" answer starts with X's
  own row and outlines X. A shorter name only counts at a phrase end ("Coral Triangle" is not the
  Coral Sea).
- "need/lack protection most" ranks the least protected first. A named country with a pressure word
  gets the country summary. Unknown names: the reply also suggests a sea area or UN region.
- Ontology: GFW, the pressure region type and the pressure category no longer say "not available until
  5 December"; the agent prompt names the two new Tools. "Show GFW" no longer says GFW has no data.
