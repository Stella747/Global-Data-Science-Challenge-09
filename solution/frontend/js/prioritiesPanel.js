// "Where to act next" card (Explore tab, 1 Dec).
//
// GET /priorities: important-area gaps ranked 1-10 by the share left unprotected and the AIS
// fishing pressure (method in backend/services/priorities.py). Follows the selected country
// (none = the whole world) and a dataset choice. Each row is a button: it zooms to the area
// and outlines its gap shape; "Show all on map" outlines the whole list with rank tooltips.
// Loads only when the card comes near the view of the scrolling sidebar (IntersectionObserver),
// so the start of the page is not slowed. All text goes in through textContent. Indicative only: a starting point for where to
// look, not a recommendation.
import { API_BASE } from "./config.js";
import { map } from "./map.js";
import { getFilters, subscribe } from "./state.js";
import { executeCommand } from "./commands.js";
import { IMMA_CITATION } from "./citations.js";

const LIMIT = 10;
const TYPES = [["", "All important areas"], ["EBSA", "EBSA only"], ["IMMA", "IMMA only"], ["KBA", "KBA only"]];
// Dusty rose, thick dotted line: the colour furthest (CIEDE2000 19.5, from MPATLAS) from every
// colour in layerStyles.js and the reserved ones (national view orange, gaps, upload); contrast
// water 3.16, land 4.42. The selected area is drawn solid and thicker.
const LINE = "#886666";

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

// The nearest ancestor that scrolls vertically, or null (the window).
function scrollParent(node) {
  for (let n = node.parentElement; n; n = n.parentElement) {
    const y = getComputedStyle(n).overflowY;
    // The style alone, not the current size: at start-up the sidebar may not overflow yet.
    if (y === "auto" || y === "scroll") return n;
  }
  return null;
}

export function prioritiesUrl(country, type) {
  const q = new URLSearchParams({ limit: String(LIMIT), geometry: "true" });
  if (country) q.set("iso3", country);
  if (type) q.set("types", type);
  return `${API_BASE}/priorities?${q}`;
}

export function initPrioritiesPanel() {
  const root = document.getElementById("priorities-panel");
  if (!root) return;
  const title = el("h2", "", "Where to act next");
  title.id = "priorities-title";
  root.setAttribute("aria-labelledby", title.id);
  const intro = el("p", "hint",
    "Important areas with the least protection and the most fishing, ranked 1 to 10. Click one to zoom to its unprotected part.");
  const controls = el("div", "priorities-controls");
  const typeLabel = el("label", "", "Show ");
  const select = el("select");
  select.id = "priorities-type";
  for (const [value, text] of TYPES) {
    const opt = el("option", "", text);
    opt.value = value;
    select.appendChild(opt);
  }
  typeLabel.htmlFor = select.id;
  const showAll = el("label", "priorities-showall");
  const box = el("input");
  box.type = "checkbox";
  box.id = "priorities-show-all";
  showAll.append(box, document.createTextNode(" Show all on map"));
  controls.append(typeLabel, select, showAll);
  const status = el("p", "hint");
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  const list = el("ol", "priorities-list");
  const note = el("p", "hint priorities-note");
  root.replaceChildren(title, intro, controls, status, list, note);

  map.createPane("prioritiesPane").style.zIndex = 430;
  const layer = L.geoJSON(null, {
    pane: "prioritiesPane",
    style: () => ({ color: LINE, weight: 3, dashArray: "2 5", lineCap: "round", fillColor: LINE, fillOpacity: 0.12 }),
    onEachFeature: (feature, leafletLayer) => {
      const tip = el("span", "", `#${feature.properties.rank} ${feature.properties.name}`);
      leafletLayer.bindTooltip(tip, { sticky: true });
    },
  });
  let shapes = [];
  let selected = null;
  let counter = 0;
  let loadedKey = null;
  let visible = false;

  function draw() {
    layer.clearLayers();
    const wanted = box.checked ? shapes : shapes.filter((f) => f.properties.rank === selected);
    if (wanted.length) {
      layer.addData({ type: "FeatureCollection", features: wanted });
      layer.eachLayer((l) => {
        if (l.feature.properties.rank === selected) l.setStyle({ weight: 4, dashArray: null, fillOpacity: 0.28 });
      });
      if (!map.hasLayer(layer)) layer.addTo(map);
    } else if (map.hasLayer(layer)) {
      map.removeLayer(layer);
    }
  }

  function render(body, country) {
    list.replaceChildren();
    shapes = (body.geojson && body.geojson.features) || [];
    selected = null;
    const where = country ? `in or near ${country}` : "worldwide";
    if (!body.items.length) {
      status.textContent = `No important-area gaps with fishing data ${where}.`;
    } else {
      status.textContent = `Top ${body.items.length} of ${body.ranked} ranked areas ${where} (week ${body.week} data).`;
    }
    for (const item of body.items) {
      const li = el("li");
      const button = el("button", "priorities-item");
      button.type = "button";
      button.append(
        el("span", "priorities-name", `${item.rank}. ${item.name}`),
        el("span", "priorities-score", `${item.priority}/10`),
      );
      button.setAttribute("aria-label", `${item.rank}. ${item.name}, ${item.dataset}, priority ${item.priority} of 10. Zoom to it.`);
      button.addEventListener("click", async () => {
        selected = item.rank;
        list.querySelectorAll(".priorities-item").forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
        draw();
        if (item.bbox) await executeCommand({ action: "zoomTo", bounds: item.bbox });
      });
      button.setAttribute("aria-pressed", "false");
      const meta = el("span", "priorities-meta", `${item.dataset} · ${item.iso3 || "no country"}`);
      li.append(button, meta, el("p", "priorities-reason", item.reason));
      list.appendChild(li);
    }
    const parts = [];
    const lo = body.left_out || {};
    if (lo.no_fishing_data) parts.push(`${lo.no_fishing_data} without fishing data`);
    if (lo.small_gap) parts.push(`${lo.small_gap} with a gap under 1 km2`);
    note.textContent = `${body.method}${parts.length ? ` Left out: ${parts.join(", ")}.` : ""} Indicative: a starting point for where to look, not a recommendation.`;
    if (body.imma_included) note.append(document.createElement("br"), document.createTextNode(`IMMA data: ${IMMA_CITATION}`));
    draw();
  }

  async function refresh(force = false) {
    if (!visible) return;
    const country = getFilters().country || null;
    const key = `${country}|${select.value}`;
    if (!force && key === loadedKey) return;
    loadedKey = key;
    const id = ++counter;
    status.textContent = "Loading...";
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 30000);
    try {
      const response = await fetch(prioritiesUrl(country, select.value), { signal: controller.signal });
      const body = await response.json().catch(() => null);
      if (id !== counter) return; // a newer request was sent
      if (!response.ok || !body) {
        loadedKey = null;
        list.replaceChildren();
        shapes = [];
        draw();
        status.textContent = response.status === 503 ? "This has not been built yet." : "Could not load the ranking.";
        return;
      }
      render(body, country);
    } catch (err) {
      if (id !== counter) return;
      loadedKey = null;
      status.textContent = err && err.name === "AbortError" ? "The ranking took too long." : "Could not reach the server.";
    } finally {
      clearTimeout(timer);
    }
  }

  select.addEventListener("change", () => refresh());
  box.addEventListener("change", draw);
  subscribe(() => refresh());
  // Load when the card comes near the view. Since 6 Dec every tab panel is visible and the sidebar
  // scrolls, so the observer's root is that scrolling sidebar (an element clipped by a scrolling
  // ancestor never intersects the window). A hidden panel never intersects either. No observer: load.
  const scroller = scrollParent(root);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((entries) => {
      visible = entries.some((e) => e.isIntersecting);
      if (visible) refresh();
    }, { root: scroller, rootMargin: "0px 0px 400px 0px" }).observe(root);
  } else {
    visible = true;
    refresh();
  }
}
