import { API_BASE } from "./config.js";
import { map } from "./map.js";
import { showRegionDetails } from "./details.js";
import { getFilters, setFilters, subscribe } from "./state.js";
import { getCountryLayers, whenBoundariesLoaded } from "./boundaries.js";
import { countryCodes, featureMatches } from "./wdpaFull.js";

// ---- Dataset upload (GeoJSON only) ----
// Renders the server's response directly, so new regions appear on the map
// immediately after a successful upload with no page reload needed.
// Filters apply to uploaded data too (week 5 requirement, 30 Nov), like the built-in datasets:
//   dataset   - the "UPLOADED" row of the filters panel (the server sets dataset "UPLOADED" on
//               every uploaded feature); an upload ticks it when a dataset list is active
//   category  - the feature's region_type (the server defaults it to important_area)
//   country   - the feature's iso3 (semicolon-separated, territories included, as /regions);
//               a feature without iso3 matches when it overlaps the country's land or EEZ outline
//   name      - the feature's name contains the search text
//   overlap view on - hidden, like the other layers
// Private and kept (1 Dec): uploads go with a random id of this browser (X-Session-Id, kept in
// localStorage), so the server shows them to this browser only. The page also saves them in
// this browser (IndexedDB), so they come back after a reload or a redeploy. "Remove my uploads"
// forgets them in the browser and on the server.
// Uploads of this page session accumulate. Tells the legend: window "uploadlayer", detail {on, shown, total}.
export const DATASET = "UPLOADED";
export const UPLOAD_LAYER_COLOR = "#8e44ad";
const uploaded = []; // every feature uploaded in this browser (restored from IndexedDB on load)
let shownLayer = null;
let updates = 0;

const SESSION_KEY = "uploadSession";
const DB_NAME = "ocean-uploads";
const DB_STORE = "uploads";

// A random id for this browser, sent as X-Session-Id so uploads stay private to it.
function newId() {
  if (window.crypto && typeof window.crypto.randomUUID === "function") return window.crypto.randomUUID();
  const bytes = new Uint8Array(16);
  window.crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

let sessionId = null;
export function uploadSessionId() {
  if (sessionId) return sessionId;
  try {
    sessionId = localStorage.getItem(SESSION_KEY);
    if (!sessionId || !/^[A-Za-z0-9_-]{8,64}$/.test(sessionId)) {
      sessionId = newId();
      localStorage.setItem(SESSION_KEY, sessionId);
    }
  } catch (err) {
    sessionId = sessionId || newId(); // storage blocked: private for this page load only
  }
  return sessionId;
}

// The saved copy in this browser. Every call resolves (null or false on any storage problem),
// so a blocked or full IndexedDB never breaks the upload itself.
function openDb() {
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(DB_STORE);
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => resolve(null);
      req.onblocked = () => resolve(null);
    } catch (err) {
      resolve(null);
    }
  });
}

async function dbRun(mode, action) {
  const db = await openDb();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(DB_STORE, mode);
      const req = action(tx.objectStore(DB_STORE));
      tx.oncomplete = () => { db.close(); resolve(req ? req.result ?? true : true); };
      tx.onerror = () => { db.close(); resolve(null); };
      tx.onabort = () => { db.close(); resolve(null); };
    } catch (err) {
      db.close();
      resolve(null);
    }
  });
}

const saveUploads = () => dbRun("readwrite", (store) => store.put(uploaded.slice(), uploadSessionId()));
const loadUploads = () => dbRun("readonly", (store) => store.get(uploadSessionId()));
const clearUploads = () => dbRun("readwrite", (store) => store.delete(uploadSessionId()));

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// Bounds of each separate part (outer ring) of an outline layer. One box around a whole country
// is far too big for countries that cross the 180th meridian (Fiji's EEZ is split in two, so its
// box covers the whole world and every upload matched it; found 6 Dec). Falls back to the layer's
// own bounds when the layer has no rings.
export function partBounds(layer) {
  const out = [];
  const walk = (node) => {
    if (!Array.isArray(node) || !node.length) return;
    if (node[0] && typeof node[0].lat === "number") out.push(L.latLngBounds(node));
    else node.forEach(walk);
  };
  try {
    if (layer && layer.getLatLngs) walk(layer.getLatLngs());
    else if (layer && layer.eachLayer) layer.eachLayer((inner) => out.push(...partBounds(inner)));
  } catch (err) {
    out.length = 0;
  }
  if (!out.length && layer && layer.getBounds) out.push(layer.getBounds());
  return out;
}

function boundsOverlap(a, b) {
  return a && b && a.isValid() && b.isValid() && a.intersects(b);
}

// True when an uploaded feature passes the current filters. `outlines` are the Leaflet
// bounds of the selected country's land and EEZ layers (used only for features without iso3).
export function uploadedFeatureVisible(feature, filters, codes, query, outlines) {
  const props = (feature && feature.properties) || {};
  if (filters.overlap && filters.overlap !== "off") return false;
  if (filters.datasets.length && !filters.datasets.includes(DATASET)) return false;
  if (filters.categories.length && !filters.categories.includes(props.region_type)) return false;
  const hasIso3 = typeof props.iso3 === "string" && props.iso3.trim() !== "";
  if (codes && !hasIso3) {
    // No iso3 in the file: decide by geometry against the country's outlines.
    let box = null;
    try {
      box = L.geoJSON(feature).getBounds();
    } catch (err) {
      box = null;
    }
    if (!outlines.some((b) => boundsOverlap(box, b))) return false;
    return featureMatches(props, null, query);
  }
  return featureMatches(props, codes, query);
}

function setStatus(shown, total) {
  const note = document.getElementById("upload-filter-note");
  if (note) {
    note.textContent = total === 0 ? "" : shown === total
      ? `Showing all ${total} uploaded feature(s). The filters above apply to them.`
      : `Showing ${shown} of ${total} uploaded feature(s): the others are hidden by the current filters.`;
  }
  const row = document.getElementById(`filter-dataset-${DATASET}`);
  const status = row && row.closest(".filter-option") && row.closest(".filter-option").querySelector(".filter-status");
  if (status) status.textContent = total === 0 ? "nothing uploaded yet" : `${shown} of ${total} shown`;
  const item = document.getElementById("dataset-breakdown-uploaded");
  if (item) item.lastChild.textContent = String(total);
  window.dispatchEvent(new CustomEvent("uploadlayer", { detail: { on: shown > 0, shown, total } }));
}

async function redraw() {
  const token = ++updates;
  const filters = getFilters();
  const query = String(filters.nameQuery || "").trim().toLowerCase();
  let codes = null;
  let outlines = [];
  if (filters.country && uploaded.length) {
    await whenBoundariesLoaded();
    if (token !== updates) return;
    codes = countryCodes(filters.country);
    const { land, eez } = getCountryLayers(filters.country);
    outlines = [...land, ...eez].flatMap(partBounds);
  }
  const visible = uploaded.filter((f) => uploadedFeatureVisible(f, filters, codes, query, outlines));
  if (shownLayer) map.removeLayer(shownLayer);
  shownLayer = null;
  if (visible.length) {
    shownLayer = L.geoJSON({ type: "FeatureCollection", features: visible }, {
      style: () => ({ color: UPLOAD_LAYER_COLOR, weight: 2, fillOpacity: 0.4 }),
      onEachFeature: (feature, leafletLayer) => {
        leafletLayer.on("click", () => showRegionDetails(feature.properties));
      },
    }).addTo(map);
  }
  setStatus(visible.length, uploaded.length);
}

function addUploaded(geojson, { fit = true } = {}) {
  const features = Array.isArray(geojson && geojson.features) ? geojson.features : [];
  if (!features.length) return;
  uploaded.push(...features);
  updateRemoveButton();
  // Make sure the new data is shown: tick UPLOADED when only some datasets are ticked.
  const filters = getFilters();
  if (filters.datasets.length && !filters.datasets.includes(DATASET)) {
    setFilters({ datasets: [...filters.datasets, DATASET] }); // subscribe() redraws
  } else {
    redraw();
  }
  if (fit) {
    const fresh = L.geoJSON({ type: "FeatureCollection", features });
    if (fresh.getBounds().isValid()) map.fitBounds(fresh.getBounds(), { maxZoom: 8 });
  }

  const list = document.getElementById("dataset-breakdown");
  if (list && !document.getElementById("dataset-breakdown-uploaded")) {
    const li = el("li");
    li.id = "dataset-breakdown-uploaded";
    li.append(el("span", "", DATASET), el("span", "", String(uploaded.length)));
    list.appendChild(li);
  }
}

function updateRemoveButton() {
  const button = document.getElementById("upload-remove");
  if (button) button.hidden = uploaded.length === 0;
}

// "Remove my uploads": forget them in this browser and on the server.
async function removeUploads() {
  const status = document.getElementById("upload-status");
  uploaded.length = 0;
  if (shownLayer) map.removeLayer(shownLayer);
  shownLayer = null;
  setStatus(0, 0);
  updateRemoveButton();
  await clearUploads();
  try {
    await fetch(`${API_BASE}/api/upload`, { method: "DELETE", headers: { "X-Session-Id": uploadSessionId() } });
    if (status) status.textContent = "Your uploads were removed from this browser and the server.";
  } catch (err) {
    if (status) status.textContent = "Your uploads were removed from this browser (the server could not be reached).";
  }
  if (status) status.classList.remove("upload-error");
}

// After a reload or a redeploy: draw what this browser saved earlier (no zoom).
async function restoreUploads() {
  const saved = await loadUploads();
  if (!Array.isArray(saved) || !saved.length || uploaded.length) return;
  addUploaded({ type: "FeatureCollection", features: saved }, { fit: false });
  const status = document.getElementById("upload-status");
  if (status && !status.textContent) {
    status.textContent = `Restored ${saved.length} feature(s) you uploaded earlier in this browser. Only this browser can see them.`;
  }
}

async function handleDatasetUpload(event) {
  const file = event.target.files[0];
  const status = document.getElementById("upload-status");
  if (!file) {
    return;
  }

  status.textContent = "Uploading...";
  status.classList.remove("upload-error");

  const formData = new FormData();
  formData.append("file", file);

  try {
    const response = await fetch(`${API_BASE}/api/upload`, {
      method: "POST",
      headers: { "X-Session-Id": uploadSessionId() },
      body: formData,
    });
    const body = await response.json();

    if (!response.ok) {
      status.textContent = body.detail ?? "Upload failed.";
      status.classList.add("upload-error");
      return;
    }

    addUploaded(body.geojson);
    const saved = await saveUploads();
    status.textContent = `${body.message} Only this browser can see it${saved ? ", and it is kept after a reload." : "."}`;
  } catch (err) {
    status.textContent = "Upload failed: could not reach the server.";
    status.classList.add("upload-error");
  } finally {
    // Allow re-uploading the same file path again (e.g. during testing).
    event.target.value = "";
  }
}

export function initUpload() {
  document.getElementById("dataset-upload").addEventListener("change", handleDatasetUpload);
  const status = document.getElementById("upload-status");
  if (status && !document.getElementById("upload-filter-note")) {
    const note = el("p", "hint");
    note.id = "upload-filter-note";
    note.setAttribute("aria-live", "polite");
    status.after(note);
  }
  if (status && !document.getElementById("upload-remove")) {
    const remove = el("button", "upload-remove", "Remove my uploads");
    remove.type = "button";
    remove.id = "upload-remove";
    remove.hidden = true;
    remove.addEventListener("click", removeUploads);
    (document.getElementById("upload-filter-note") || status).after(remove);
  }
  subscribe(() => {
    if (uploaded.length) redraw();
  });
  setStatus(0, 0);
  restoreUploads();
}
