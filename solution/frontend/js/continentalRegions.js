// Continental regions (6 Dec): broad groupings of EEZs by UN M49 region, a distinct outline layer.
// Built by scripts/build_continental_regions.py into frontend/data/continental_regions.geojson:
// Africa, Latin America and the Caribbean, Northern America, Asia, Europe and Oceania, each with
// its EEZ area and protected share.
//
// Shown with the "Continental regions" box under Map outlines (filtersPanel.js) or the
// "Regions" map button (mapOverlays.js); both go through setContinentsShown(). Loaded the
// first time it is shown. The shapes are not clickable themselves, so countries, EEZs and
// regions below keep their clicks; a map click inside a group opens a popup with the group's
// figures as well. Tells the legend: window "continentsresult", detail {on, groups: [{id, name, color}]}.
// All text goes in with textContent.
import { map } from "./map.js";

export const PANE = "continentsPane";
const URL_PATH = "data/continental_regions.geojson";
// Distinct from the dataset colours; dark enough for 3:1 on the OSM water and land.
export const GROUP_COLORS = {
  africa: "#b35806",
  latin_america: "#c51b7d",
  northern_america: "#4d4d4d",
  asia: "#6a51a3",
  europe: "#1b7837",
  oceania: "#01665e",
};
export const M49_CITATION = "Groups: UN M49 regions (United Nations Statistics Division), Americas split into Latin America and the Caribbean and Northern America.";

let layer = null;
let data = null;
let shown = false;
let loading = null;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// Ray casting on one ring of [lng, lat] points.
function inRing(lng, lat, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if ((yi > lat) !== (yj > lat) && lng < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function inPolygon(lng, lat, rings) {
  if (!rings.length || !inRing(lng, lat, rings[0])) return false;
  return !rings.slice(1).some((hole) => inRing(lng, lat, hole));
}

// The group feature that contains a point, or null. Exported for tests.
export function groupAt(geojson, lat, lng) {
  const x = ((((lng + 180) % 360) + 360) % 360) - 180;
  for (const feature of (geojson && geojson.features) || []) {
    const g = feature.geometry || {};
    const polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
    if (polys.some((rings) => inPolygon(x, lat, rings))) return feature;
  }
  return null;
}

function fmt(n, digits = 0) {
  return Number(n).toLocaleString("en-GB", { maximumFractionDigits: digits });
}

function popupContent(p) {
  const box = el("div", "continent-popup");
  box.append(el("strong", "", p.name));
  const list = el("dl", "stat-rows");
  const add = (term, value) => list.append(el("dt", "", term), el("dd", "", value));
  add("Protected", p.pct_protected === null ? "not available" : `${fmt(p.pct_protected, 1)}% of its EEZs`);
  add("EEZ area", `${fmt(p.eez_km2)} km2`);
  add("Countries and territories", String(p.territories.length));
  box.append(list, el("p", "hint", `Week ${data.week} data, indicative only. ${M49_CITATION}`));
  return box;
}

function announce() {
  const groups = shown && data
    ? data.features.map((f) => ({ id: f.properties.id, name: f.properties.name, color: GROUP_COLORS[f.properties.id] || "#333" }))
    : [];
  window.dispatchEvent(new CustomEvent("continentsresult", { detail: { on: shown && !!data, groups } }));
}

async function load() {
  if (data) return data;
  if (!loading) {
    loading = fetch(URL_PATH) // a static file served with the page, not an API route
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(String(r.status)))))
      .then((json) => {
        data = json;
        layer = L.geoJSON(json, {
          pane: PANE,
          interactive: false,
          style: (feature) => {
            const color = GROUP_COLORS[feature.properties.id] || "#333";
            return { color, weight: 3, dashArray: "8 4", fillColor: color, fillOpacity: 0.1 };
          },
        });
        return data;
      })
      .catch((err) => {
        loading = null;
        throw err;
      });
  }
  return loading;
}

// Shows or hides the layer; returns a promise that settles when it is drawn (or failed).
export async function setContinentsShown(on) {
  shown = !!on;
  window.dispatchEvent(new CustomEvent("continentstoggled", { detail: { on: shown } }));
  if (!shown) {
    if (layer) map.removeLayer(layer);
    announce();
    return true;
  }
  try {
    await load();
  } catch (err) {
    shown = false;
    window.dispatchEvent(new CustomEvent("continentstoggled", { detail: { on: false, error: "Continental regions could not be loaded." } }));
    announce();
    return false;
  }
  if (shown && layer && !map.hasLayer(layer)) layer.addTo(map);
  announce();
  return true;
}

export function continentsShown() {
  return shown;
}

export function initContinentalRegions() {
  map.createPane(PANE).style.zIndex = 265; // just above the EEZ outlines (260), below every dataset layer
  map.getPane(PANE).style.pointerEvents = "none";
  map.on("click", (e) => {
    if (!shown || !data || map.getContainer().classList.contains("is-drawing")) return;
    const feature = groupAt(data, e.latlng.lat, e.latlng.lng);
    if (feature) L.popup({ maxWidth: 280 }).setLatLng(e.latlng).setContent(popupContent(feature.properties)).openOn(map);
  });
}
