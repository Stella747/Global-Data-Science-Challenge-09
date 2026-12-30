# Setup

How to get the project running on a fresh machine. Commands are for
Windows PowerShell and run from the repo root (`solution/`).

## Prerequisites

- Python 3.12 (this setup was verified with 3.12.10).
- Git.
- A browser.

## 1. Create the virtual environment and install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

Dependencies are pinned in `backend/requirements.txt`. Do not unpin
`pyarrow` (it is pinned to 17.0.0): newer pyarrow needs NumPy 2, which
conflicts with `numpy==1.26.2` and makes every Parquet read or write fail.

Check the install:

```powershell
.\.venv\Scripts\python.exe -c "from backend.api.main import app; print('import OK')"
```

## 2. Run the app

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api.main:app --reload --port 8000
```

Open http://localhost:8000/. The backend serves the frontend from the same
origin, so there is nothing else to start. Stop with Ctrl+C.

## 3. Data

Data lives in `data/` and is not all in git.

| Path | In git? | Notes |
|---|---|---|
Everything so far lives on the local branch `integration`, which contains all
other branches. All code is committed and pushed to the public GitHub repository:
https://github.com/Stella747/Global-Data-Science-Challenge-09 (branch master).

Everything is committed except `data/processed/country_stats.json` (built locally;
see "Blocked or waiting"), `data/processed/manifest.json` (a local build record) and
the unbuilt `requirements-sync-agent` spec.
| `data/raw/Datasets.zip` | No (ignored) | About 560 MB. Share it through agreed storage, not git. |
| `data/raw/Datasets/Datasets/EEZ.zip` | No (ignored) | Marine Regions EEZ x IHO v5 shapefile (about 127 MB zipped). |
| `data/processed/eez.parquet` | Not yet | Built by `scripts/build_eez_layers.py`. Small (about 661 KB). |
| `data/processed/countries.parquet` | Not yet | Natural Earth countries, built by the same script. |

Build the EEZ and country layers (about 3.5 minutes; downloads Natural
Earth from the internet unless you pass a local zip):

```powershell
.\.venv\Scripts\python.exe scripts/build_eez_layers.py
# or, with a local Natural Earth zip:
.\.venv\Scripts\python.exe scripts/build_eez_layers.py --countries-zip PATH
```

Weekly snapshots, ground truth and country stats are built by `scripts/build_data.py` and `scripts/build_stats.py` from the raw data in `data/raw/`. Without raw data those data endpoints return 503/500 — the designed graceful state, not a setup error. For the tested synthetic demo path see `github-portfolio/ocean-protection-gap-intelligence/scripts/run_portfolio_demo.py`.

## 4. What works today

| Endpoint | Expected result |
|---|---|
| `GET /` | 200, the map page |
| `GET /health` | 200, `{"status":"ok","ready":false,...}` |
| `GET /eez` | 200 after the build script has run; 503 with a build hint before |
| `GET /country-boundaries` | 200 after the build script has run; 503 before |
| `GET /regions` | 503 until `week1.parquet` exists |
| `GET /countries` | 500 until `ground_truth.json` exists |
| `GET /api/upload` | 200, empty FeatureCollection |

The 503 and 500 responses for `/regions` and `/countries` are expected until
their data is built. They are not setup errors.

## 5. Optional: MCP bridge (`mcp_client.py`)

Only needed to reach the challenge MCP server from an editor.

- Needs `botocore` (not in `backend/requirements.txt`) in the Python that
  launches it.
- Needs valid AWS credentials and the `MCP_URL` environment variable set to
  the server's AWS Lambda Function URL.

## Troubleshooting

- `ModuleNotFoundError: No module named 'fastapi'`: you are not using the
  repo `.venv`. Use `.\.venv\Scripts\python.exe` as shown above.
- Parquet read or write fails with a NumPy error: check that `pyarrow` is
  17.0.0 (`.\.venv\Scripts\python.exe -m pip show pyarrow`).
- The app's network address is already in use: stop the other process, or run
  the same command on another number, for example `--port 8001`.
- `/eez` returns 503: run `scripts/build_eez_layers.py` first, then restart
  the server (the data is cached after the first read).
- Docker: the current Dockerfile copies only `backend/` and `frontend/`, so a
  container has no `data/` and the data endpoints return 503. See the open
  decision about committing `data/processed/`.

## Python path for agents and tests (26 Nov 2026)
The commands above assume the venv is `solution\.venv`. If yours is one folder up (as on one team machine, `sol_gds\.venv`), use `..\.venv\Scripts\python.exe` instead, or activate the venv and use `python`. The squad files call this `<py>` (defined in `.kiro/steering/quality.md`). Always install from `backend/requirements.txt` so FastAPI is the pinned 0.104.1: with a newer FastAPI (0.165.0 was seen) five tests that list `app.routes` fail, because newer versions wrap included routers.
