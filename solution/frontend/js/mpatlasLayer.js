// The MPAtlas layer (26 Nov): the "MPATLAS: MPAtlas zones" row of the filters panel. While MPATLAS
// is in the state's datasets, GET /layers/mpatlas (about 2 MB, built by
// scripts/build_mpatlas_layer.py) is loaded once and every designated or implemented MPAtlas zone is
// drawn, shaded by its MPA Guide protection level: the darker the fill, the stronger the protection
// (full and high count as highly protected in metrics.json). The outline is the MPATLAS style of
// layerStyles.js; levels differ by fill and are named in the legend, so colour is not the only signal.
// Like the WDPA layer: outline only, not clickable, the country and name filters and the category
// filter apply, and the overlap view hides it. regions.js never asks /regions for MPATLAS.
// Tells the legend which levels are drawn: window "mpatlaslayer", detail {on, levels}.
// All text goes in with textContent.
import { API_BASE } from "./config.js";
import { map } from "./map.js";
import { getFilters, setFilters, subscribe } from "./state.js";
import { styleForFeature } from "./layerStyles.js";
import { whenBoundariesLoaded } from "./boundaries.js";
import { countryCodes, featureMatches } from "./wdpaFull.js";

const DATASET = "MPATLAS";
const CATEGORY = "protected_area";
const PANE = "mpatlasPane";
export const LEVELS = ["full", "high", "light", "minimal", "incompatible", "unknown"];
// Fill opacity by level: strongest protection darkest; "unknown" has no fill, only the outline.
export const LEVEL_FILL = { full: 0.6, high: 0.45, light: 0.25, minimal: 0.15, incompatible: 0.06, unknown: 0 };
export const LEVEL_LABEL = {
  full: "Full protection", high: "High protection", light: "Light protection", minimal: "Minimal protection",
  incompatible: "Incompatible with conservation", unknown: "Level unknown",
};
const OWN = ["loading...", "hidden by category filter", "no zones match the country or name filter"];

function announce(levels) {
  window.dispatchEvent(new CustomEvent("mpatlaslayer", { detail: { on: levels.length > 0, levels } }));
}

export function levelOf(props) {
  const level = props && props.level;
  return LEVELS.includes(level) ? level : "unknown";
}

export function initMpatlasLayer() {
  const input = document.getElementById(`filter-dataset-${DATASET}`);
  if (!input) return;
  const status = input.closest(".filter-option").querySelector(".filter-status");
  map.createPane(PANE).style.zIndex = 305; // just above the WDPA layer (300), below region overlays (400)
  const base = styleForFeature({ dataset: DATASET });
  const renderer = L.canvas({ pane: PANE });
  let data = null;
  let built = null; // { key, layer, levels }
  let shown = null;
  let loading = false;
  let updates = 0;

  const say = (text) => {
    status.textContent = text;
  };
  const clearOwn = () => {
    if (OWN.includes(status.textContent)) say("");
  };
  const options = () => ({
    pane: PANE,
    renderer,
    interactive: false,
    style: (feature) => ({
      color: base.color,
      weight: base.weight,
      dashArray: base.dashArray,
      fillColor: base.color,
      fillOpacity: LEVEL_FILL[levelOf(feature && feature.properties)],
    }),
  });

  function hide() {
    if (shown && map.hasLayer(shown)) map.removeLayer(shown);
    shown = null;
    announce([]);
  }

  async function layerFor(filters) {
    const query = String(filters.nameQuery || "").trim().toLowerCase();
    const key = `${filters.country || ""}|${query}`;
    if (!built || built.key !== key) {
      if (filters.country) await whenBoundariesLoaded();
      const codes = countryCodes(filters.country);
      const features = (data.features || []).filter((f) => featureMatches(f.properties, codes, query));
      if (built && built.layer !== shown) built.layer.remove();
      const levels = LEVELS.filter((lv) => features.some((f) => levelOf(f.properties) === lv));
      built = { key, layer: L.geoJSON({ type: "FeatureCollection", features }, options()), levels, count: features.length };
    }
    return built;
  }

  async function update() {
    const token = ++updates;
    const filters = getFilters();
    const overlapOn = filters.overlap && filters.overlap !== "off";
    if (overlapOn || !filters.datasets.includes(DATASET)) {
      hide();
      clearOwn();
      return;
    }
    if (filters.categories.length && !filters.categories.includes(CATEGORY)) {
      hide();
      say("hidden by category filter");
      return;
    }
    if (!data) {
      if (loading) return;
      loading = true;
      say("loading...");
      try {
        const response = await fetch(`${API_BASE}/layers/mpatlas`);
        if (!response.ok) throw new Error(response.status === 503 ? "not built" : `HTTP ${response.status}`);
        data = await response.json();
        clearOwn();
      } catch (error) {
        say(String(error.message) === "not built" ? "not built yet" : "failed to load");
        setFilters({ datasets: getFilters().datasets.filter((id) => id !== DATASET) });
        return;
      } finally {
        loading = false;
      }
      update(); // the state may have changed while loading
      return;
    }
    const target = await layerFor(filters);
    if (token !== updates) return;
    if (shown && shown !== target.layer && map.hasLayer(shown)) map.removeLayer(shown);
    if (!map.hasLayer(target.layer)) target.layer.addTo(map);
    shown = target.layer;
    if (target.count === 0) say("no zones match the country or name filter");
    else clearOwn();
    announce(target.count === 0 ? [] : target.levels);
  }

  subscribe(update);
  update();
}
