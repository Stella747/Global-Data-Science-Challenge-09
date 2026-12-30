# Ocean Protection Gap Intelligence Tool

A map-based tool for the WWF GDSC hackathon. It shows where the ocean is
protected, where important marine areas are not, and per-country protection
statistics. Requirements come from the challenge server (`solution-mcp`, tool
`current_requirements`); datasets are released weekly on the challenge portal.

## Start here

| Read | For |
|---|---|
| `docs/status.md` | what is done, in progress, next, blocked. Update it every shift. |
| `docs/setup.md` | install and run |
| `docs/data.md` | where the data lives, how to download it, checksums |
| `docs/contracts.md` | API shapes, shared names, open decisions |
| `.kiro/specs/` | specs (requirements, design, tasks) |
| `.kiro/steering/project.md` | rules for the Kiro assistant working in this repo |

## Quick start (Windows PowerShell, from the repo root)

```powershell
# 1. environment (details and troubleshooting in docs/setup.md)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r solution/backend/requirements.txt

# 2. raw data: see docs/data.md (Datasets.zip from the bucket, IMMA from the portal)

# 3. build the data the API serves, in this order
.\.venv\Scripts\python.exe solution/scripts/build_eez_layers.py   # EEZ and country outlines (about 4 min)
.\.venv\Scripts\python.exe solution/scripts/build_data.py         # weekly snapshots, ground truth (about 4 min)
.\.venv\Scripts\python.exe solution/scripts/build_stats.py        # per-country protection stats
.\.venv\Scripts\python.exe solution/scripts/build_wdpa_layer.py   # full WDPA map layer (about 30 s; optional)

# 4. run the app
.\.venv\Scripts\python.exe -m uvicorn solution.backend.api.main:app --reload --port 8000
# then open http://localhost:8000/

# 5. check it works (starts its own temporary server)
.\.venv\Scripts\python.exe solution/scripts/smoke_check.py
```

`build_data.py` and `build_stats.py` accept `--dry-run` to report without
writing. Restart the server after rebuilding, because it caches what it reads.

## How the data flows

```
data/raw/ (portal downloads, not in git)
   -> backend/core/loaders.py      one loader per dataset, common schema
   -> backend/core/registry.py     which datasets exist and their release week
   -> scripts/build_data.py        data/processed/releases/week{N}.parquet,
                                   ground_truth.json, manifest.json
   -> scripts/build_stats.py       data/processed/country_stats.json
                                   (definitions in backend/config/metrics.json)
   -> backend/api/                 the API
   -> frontend/                    the map (app.js wires modules in frontend/js/)
```

## Adding a dataset (new weekly release)
Put the raw files in `data/raw/`, add a loader in `backend/core/loaders.py` if
none exists, add one line to `backend/core/registry.py`, then re-run
`scripts/build_data.py` and `scripts/build_stats.py`.

## Rules that matter
- **Do not change the response shape** of `/health`, `/countries`,
  `/countries/{iso3}/summary`, `/stats/summary` or `/quality/report`. They are
  documented as graded.
- **IMMA data** is licensed non-commercial and may not be passed on. Keep it out
  of git and out of the shared bucket; each person downloads it from the portal.
  Anything derived must carry the citation (see `docs/contracts.md`, decision 15).
  The licensing question for the demo app is still open.
- **Do not commit** `data/raw/` or `data/processed/releases/` (git ignores them).
- **Definitions** such as "highly protected" live in `backend/config/metrics.json`,
  not in code. Label any approximation as one.
- Use `engine="pyogrio"` with `geopandas.read_file`; the default engine crashes
  with the installed fiona.