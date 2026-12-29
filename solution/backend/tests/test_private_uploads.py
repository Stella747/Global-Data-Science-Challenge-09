"""Uploads are private to the browser that sent them and bounded in size (1 Dec).

Server: POST/GET/DELETE /api/upload keyed by the X-Session-Id header; no header keeps nothing.
Page: upload.js sends the header, saves a copy in IndexedDB, restores it on load, and offers
"Remove my uploads".
"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.api.routes import upload as route

ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)


def fc(n=1, name="A"):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": f"{name}{i}"},
         "geometry": {"type": "Point", "coordinates": [178, -17]}} for i in range(n)]}


def post(body, session=None, filename="t.geojson"):
    headers = {"X-Session-Id": session} if session else {}
    data = body if isinstance(body, (bytes, str)) else json.dumps(body)
    return client.post("/api/upload", files={"file": (filename, data, "application/geo+json")}, headers=headers)


@pytest.fixture(autouse=True)
def clean_store():
    route._sessions.clear()
    yield
    route._sessions.clear()


def test_each_browser_sees_only_its_own_uploads():
    a, b = "browser-aaaa-1111", "browser-bbbb-2222"
    assert post(fc(2, "A"), a).json()["private"] is True
    assert post(fc(1, "B"), b).status_code == 200
    names = lambda s: [f["properties"]["name"] for f in client.get("/api/upload", headers={"X-Session-Id": s}).json()["features"]]
    assert names(a) == ["A0", "A1"]
    assert names(b) == ["B0"]
    # No header: nothing (the smoke check's GET /api/upload still gets 200 and an empty collection).
    r = client.get("/api/upload")
    assert r.status_code == 200 and r.json() == {"type": "FeatureCollection", "features": []}


def test_no_session_keeps_nothing_but_still_echoes():
    r = post(fc(3))
    assert r.status_code == 200 and r.json()["feature_count"] == 3 and r.json()["private"] is False
    assert route._sessions == {}


def test_delete_forgets_only_that_browser():
    a, b = "browser-aaaa-1111", "browser-bbbb-2222"
    post(fc(2), a)
    post(fc(1), b)
    r = client.delete("/api/upload", headers={"X-Session-Id": a})
    assert r.json() == {"status": "ok", "removed": 2}
    assert client.get("/api/upload", headers={"X-Session-Id": a}).json()["features"] == []
    assert len(client.get("/api/upload", headers={"X-Session-Id": b}).json()["features"]) == 1
    assert client.delete("/api/upload").json() == {"status": "ok", "removed": 0}


@pytest.mark.parametrize("bad", ["short", "has space here!", "x" * 65, "semi;colon-1234"])
def test_malformed_session_id_is_rejected(bad):
    assert post(fc(), bad).status_code == 400
    assert client.get("/api/upload", headers={"X-Session-Id": bad}).status_code == 400


def test_size_and_feature_limits(monkeypatch):
    monkeypatch.setattr(route, "MAX_UPLOAD_BYTES", 200)
    r = post(fc(5))
    assert r.status_code == 413 and "larger than" in r.json()["detail"]
    monkeypatch.setattr(route, "MAX_UPLOAD_BYTES", 5 * 1024 * 1024)
    monkeypatch.setattr(route, "MAX_FEATURES_PER_UPLOAD", 3)
    r = post(fc(4))
    assert r.status_code == 413 and "at most 3" in r.json()["detail"]
    monkeypatch.setattr(route, "MAX_FEATURES_PER_UPLOAD", 10)
    monkeypatch.setattr(route, "MAX_FEATURES_PER_SESSION", 5)
    s = "browser-cap-12345"
    assert post(fc(4), s).status_code == 200
    r = post(fc(2), s)
    assert r.status_code == 413 and "Remove your uploads" in r.json()["detail"]
    assert len(route.session_features(s)) == 4  # the refused file added nothing


def test_bad_files_are_still_rejected():
    assert post(fc(), filename="t.csv").status_code == 400
    assert post(b"not json").status_code == 400
    assert post(b"\xff\xfe\x00bad").status_code == 400
    assert post({"type": "FeatureCollection", "features": [1, 2]}).status_code == 400
    assert post({"type": "Feature"}).status_code == 400


def test_old_and_surplus_sessions_are_dropped(monkeypatch):
    monkeypatch.setattr(route, "MAX_SESSIONS", 2)
    for s in ("browser-one-00001", "browser-two-00002", "browser-three-003"):
        post(fc(), s)
    assert list(route._sessions) == ["browser-two-00002", "browser-three-003"]
    route._sessions["browser-two-00002"]["used"] -= route.SESSION_TTL_S + 1
    assert route.session_features("browser-two-00002") == []
    assert "browser-two-00002" not in route._sessions


def code(name):
    return re.sub(r"//.*", "", (ROOT / "frontend" / "js" / name).read_text(encoding="utf-8"))


def test_page_sends_its_id_saves_restores_and_removes():
    js = code("upload.js")
    assert js.count('"X-Session-Id": uploadSessionId()') == 2  # POST and DELETE
    assert 'localStorage.getItem(SESSION_KEY)' in js and "randomUUID" in js
    assert "indexedDB.open(DB_NAME, 1)" in js
    assert "restoreUploads();" in js and "await saveUploads()" in js and 'method: "DELETE"' in js
    assert 'el("button", "upload-remove", "Remove my uploads")' in js
    assert "{ fit: false }" in js  # restoring does not move the map
    assert "innerHTML" not in js
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    assert "Only this browser can see your uploads" in html and "5 MB" in html


def test_cors_allows_delete_for_the_local_dev_page():
    r = client.options("/api/upload", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "DELETE",
                                               "Access-Control-Request-Headers": "x-session-id"})
    assert r.status_code == 200 and "DELETE" in r.headers.get("access-control-allow-methods", "")
