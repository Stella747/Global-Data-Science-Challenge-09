import json
import threading
import time
from collections import OrderedDict

from fastapi import APIRouter, File, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api", tags=["upload"])

ALLOWED_EXTENSIONS = (".geojson", ".json")

# Limits (1 Dec): one upload at most 5 MB and 5,000 features; one session keeps at most
# 20,000 features; the server keeps at most 200 sessions, each for 24 hours after its last use.
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_FEATURES_PER_UPLOAD = 5_000
MAX_FEATURES_PER_SESSION = 20_000
MAX_SESSIONS = 200
SESSION_TTL_S = 24 * 3600
SESSION_HEADER = "X-Session-Id"

# Uploads are private to the browser that sent them: the page sends a random id in the
# X-Session-Id header and only that id sees its features. Without the header nothing is
# kept (the file is only checked and echoed back). This store is still in server memory,
# so it is lost on restart or redeploy; the page keeps its own copy in the browser
# (IndexedDB) and draws that after a reload.
_sessions: "OrderedDict[str, dict]" = OrderedDict()
_lock = threading.Lock()


def _valid_session(session_id: str | None) -> str | None:
    """The session id if it is well formed, None when absent; 400 when malformed."""
    if session_id is None or session_id == "":
        return None
    sid = session_id.strip()
    if not (8 <= len(sid) <= 64) or not all(c.isalnum() or c in "-_" for c in sid):
        raise HTTPException(status_code=400, detail=f"Invalid {SESSION_HEADER} header.")
    return sid


def _prune(now: float) -> None:
    """Drop sessions unused for SESSION_TTL_S, then the oldest beyond MAX_SESSIONS. Caller holds _lock."""
    for sid in [s for s, v in _sessions.items() if now - v["used"] > SESSION_TTL_S]:
        del _sessions[sid]
    while len(_sessions) > MAX_SESSIONS:
        _sessions.popitem(last=False)


def session_features(session_id: str | None) -> list[dict]:
    """A copy of the features uploaded by one session (empty for no or unknown session)."""
    if not session_id:
        return []
    with _lock:
        _prune(time.time())
        entry = _sessions.get(session_id)
        return list(entry["features"]) if entry else []


def _validate_geojson_feature_collection(filename: str, parsed: object) -> list[dict]:
    if not filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type for '{filename}'. Only GeoJSON files "
                "(.geojson or .json, a FeatureCollection) are accepted."
            ),
        )
    if (
        not isinstance(parsed, dict)
        or parsed.get("type") != "FeatureCollection"
        or not isinstance(parsed.get("features"), list)
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "File is not a valid GeoJSON FeatureCollection (expected a JSON "
                'object with "type": "FeatureCollection" and a "features" array).'
            ),
        )
    features = parsed["features"]
    if len(features) > MAX_FEATURES_PER_UPLOAD:
        raise HTTPException(
            status_code=413,
            detail=(
                f"'{filename}' has {len(features):,} features; at most "
                f"{MAX_FEATURES_PER_UPLOAD:,} are accepted per file."
            ),
        )
    if not all(isinstance(f, dict) and f.get("type") == "Feature" for f in features):
        raise HTTPException(
            status_code=400,
            detail='Every item in "features" must be a GeoJSON Feature object.',
        )
    return features


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    x_session_id: str | None = Header(None, alias=SESSION_HEADER),
) -> JSONResponse:
    """Accept a GeoJSON FeatureCollection and echo it back for immediate map
    rendering. Rejects anything that isn't a well-formed GeoJSON file. With a
    session header the features are also kept for that session only."""
    sid = _valid_session(x_session_id)
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"'{file.filename}' is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Could not parse '{file.filename}' as JSON. Only GeoJSON files "
                "(.geojson or .json) are accepted."
            ),
        )

    features = _validate_geojson_feature_collection(file.filename or "", parsed)

    for feature in features:
        if not isinstance(feature.get("properties"), dict):
            feature["properties"] = {}
        feature["properties"]["dataset"] = "UPLOADED"
        feature["properties"].setdefault("region_type", "important_area")

    kept = False
    if sid:
        with _lock:
            now = time.time()
            entry = _sessions.setdefault(sid, {"features": [], "used": now})
            entry["used"] = now
            _sessions.move_to_end(sid)
            _prune(now)  # after adding, so the newest session is kept and the cap holds
            if len(entry["features"]) + len(features) > MAX_FEATURES_PER_SESSION:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        f"This browser already has {len(entry['features']):,} uploaded features; "
                        f"at most {MAX_FEATURES_PER_SESSION:,} are kept. Remove your uploads first."
                    ),
                )
            entry["features"].extend(features)
            kept = True

    return JSONResponse(
        status_code=200,
        content={
            "status": "ok",
            "message": (
                f"Uploaded '{file.filename}' successfully: {len(features)} "
                "feature(s) added to the map."
            ),
            "feature_count": len(features),
            "private": kept,
            "geojson": {"type": "FeatureCollection", "features": features},
        },
    )


@router.get("/upload")
def list_uploaded_dataset(
    x_session_id: str | None = Header(None, alias=SESSION_HEADER),
) -> dict:
    """What this browser session uploaded (empty without a session header), so
    filters can apply to uploaded data the same way as the built-in datasets."""
    return {"type": "FeatureCollection", "features": session_features(_valid_session(x_session_id))}


@router.delete("/upload")
def delete_uploaded_dataset(
    x_session_id: str | None = Header(None, alias=SESSION_HEADER),
) -> dict:
    """Forget everything this browser session uploaded."""
    sid = _valid_session(x_session_id)
    removed = 0
    if sid:
        with _lock:
            entry = _sessions.pop(sid, None)
            removed = len(entry["features"]) if entry else 0
    return {"status": "ok", "removed": removed}
