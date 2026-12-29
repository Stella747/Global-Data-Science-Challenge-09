// Multi-agent assistant panel (#agents-panel): POST /agents/ask.
// The orchestrator routes the question to the data, spatial, risk,
// explanation, recommendation and mapping agents and returns a threat score,
// risk factors, recommendations, evidence and map output. The map output is
// drawn on this module's own layers (hotspots, risk points, a geographic
// region outline); filter and view changes go through window.executeMapCommand
// only, as in chatPanel.js. Everything from the server goes in through
// textContent: answers contain dataset names and LLM-written text.
// Since 30 Nov it is the one chat on the page: the server routes map, filter, query
// and summary requests to the team chat engine (intent "map_chat", reply in `chat`,
// rendered like the former "Ask the map" panel) and risk questions to the agents.
import { API_BASE } from "./config.js";
import { map } from "./map.js";
import { buildTable, runCommands } from "./chatPanel.js";
import { getFilters } from "./state.js";

const MAX_LENGTH = 500;
const MSG_GREETING = "Hi. Ask about risks, a country or the map, or pick an example below.";
const TIMEOUT_MS = 120000; // the first question loads every dataset (tens of seconds)
const MAX_HEAT_POINTS = 2000;
const SESSION_KEY = "agentSession";
// The first FEATURED are shown as chips; the rest behind "More examples".
const FEATURED = 4;
const EXAMPLES = [
  ["Threatened shark habitats", "Which shark habitats are most threatened?"],
  ["How protected is Fiji?", "How protected is Fiji?"],
  ["Show gaps for KBAs", "Show gaps for KBA"],
  ["How do I filter by country?", "How do I filter by country?"],
  ["Highest-risk regions", "What regions have the highest biodiversity risk?"],
  ["Protected areas needing action", "Which protected areas require conservation intervention?"],
  ["ISRAs and fishing", "Which ISRAs overlap with intense fishing activity?"],
  ["Show evidence", "Show evidence supporting the risk assessment."],
  ["What changed in Fiji?", "What changed in Fiji?"],
];

const hotspots = L.geoJSON(null, {
  style: () => ({ color: "#b71c1c", weight: 2, fillColor: "#e53935", fillOpacity: 0.35 }),
  onEachFeature: (feature, layer) => {
    const p = feature.properties || {};
    // bindTooltip with an element: the name is server text, never parsed as HTML.
    const tip = document.createElement("span");
    tip.textContent = `#${p.rank} ${p.name}: threat ${p.threat_score}/10`;
    layer.bindTooltip(tip);
  },
});
const riskPoints = L.layerGroup();
const regionOutline = L.geoJSON(null, {
  style: () => ({ color: "#6a1b9a", weight: 2, fill: false, dashArray: "4 3" }),
  interactive: false,
});

let seq = 0;
let sessionId = null;
try {
  sessionId = sessionStorage.getItem(SESSION_KEY);
} catch (err) {
  sessionId = null; // storage blocked: one session per page load
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function list(items) {
  const ul = el("ul");
  for (const item of items) ul.appendChild(el("li", "", String(item)));
  return ul;
}

const pct = (v) => `${Math.round((Number(v) || 0) * 100)}%`;

function clearAgentLayers() {
  hotspots.clearLayers();
  riskPoints.clearLayers();
  regionOutline.clearLayers();
}

async function outlineGeoRegion(id) {
  try {
    const res = await fetch(`${API_BASE}/geo-regions/${encodeURIComponent(id)}/geometry`);
    if (!res.ok) return false;
    regionOutline.addData(await res.json()).addTo(map);
    const b = regionOutline.getBounds();
    if (b.isValid()) map.fitBounds(b, { padding: [20, 20], maxZoom: 6 });
    return true;
  } catch (err) {
    return false;
  }
}

// Draws the agents' map output and returns "Could not ..." lines for failures.
async function applyAgentMap(m) {
  if (!m) return [];
  clearAgentLayers();
  if (m.hotspots && Array.isArray(m.hotspots.features) && m.hotspots.features.length) {
    hotspots.addData(m.hotspots).addTo(map);
    hotspots.bringToFront();
  }
  for (const [lat, lon, w] of (m.heatmap || []).slice(0, MAX_HEAT_POINTS)) {
    // simple risk "heat": circle size and colour by threat score (0..1)
    L.circleMarker([lat, lon], {
      radius: 2 + 5 * w,
      weight: 0,
      fillOpacity: 0.55,
      fillColor: w >= 0.8 ? "#b71c1c" : w >= 0.6 ? "#ef6c00" : "#fbc02d",
      interactive: false,
    }).addTo(riskPoints);
  }
  if (riskPoints.getLayers().length) riskPoints.addTo(map);

  const c = m.commands || {};
  const commands = [];
  if (c.gap_mode) commands.push({ action: "setGapMode", enabled: true });
  if (c.select_country) commands.push({ action: "selectCountry", country: c.select_country });
  else if (Array.isArray(c.fit_bounds) && c.fit_bounds.length === 4) commands.push({ action: "zoomTo", bounds: c.fit_bounds });
  const problems = await runCommands(commands);
  if (!c.select_country && c.select_geo_region && !(await outlineGeoRegion(c.select_geo_region))) {
    problems.push("Could not outline the region: its geometry is not available.");
  }
  return problems;
}

// A team chat reply (same fields as POST /api/chat): text lines, optional result
// table and an optional "Show on map" offer. Its `commands` are run by the caller.
function renderChatReply(reply) {
  const parts = [];
  const text = el("div", "chat-text");
  String(reply.reply || "").split("\n").forEach((line) => text.appendChild(el("p", "chat-line", line)));
  parts.push(text);
  if (reply.table && Array.isArray(reply.table.columns) && Array.isArray(reply.table.rows)) {
    parts.push(buildTable(reply.table));
  }
  if (reply.offer && Array.isArray(reply.offer.commands) && reply.offer.commands.length) {
    const offer = el("button", "chat-offer", String(reply.offer.label || "Show on map"));
    offer.type = "button";
    offer.addEventListener("click", async () => {
      offer.disabled = true;
      const problems = await runCommands(reply.offer.commands);
      offer.disabled = false;
      problems.forEach((p) => offer.after(el("p", "chat-line chat-error", p)));
    });
    parts.push(offer);
  }
  return parts;
}

function hasMapOutput(m) {
  if (!m) return false;
  const features = m.hotspots && m.hotspots.features;
  return Boolean((features && features.length) || (m.heatmap && m.heatmap.length) ||
    (m.commands && Object.keys(m.commands).length));
}

function renderAnswer(box, r) {
  box.replaceChildren();
  if (r.intent === "general") {
    // Greeting, small talk or an off-topic question: a plain reply, no ranking or map.
    box.append(el("p", "agents-summary", r.summary || ""));
    return;
  }
  if (r.location) {
    box.append(el("p", "agents-location", r.location));
    const line = el("p", "agents-score-line");
    line.append(el("span", "agents-score", `${r.threat_score ?? "n/a"}/10`),
      el("span", "agents-conf", ` threat score, confidence ${pct(r.confidence)}`));
    box.append(line);
  }
  if (r.summary) box.append(el("p", "agents-summary", r.summary));
  if (Array.isArray(r.risk_factors) && r.risk_factors.length) {
    box.append(el("h3", "agents-subhead", "Risk factors"), list(r.risk_factors));
  }
  if (Array.isArray(r.recommendations) && r.recommendations.length) {
    box.append(el("h3", "agents-subhead", "Recommendations"), list(r.recommendations));
  }
  if (Array.isArray(r.ranking) && r.ranking.length > 1) {
    const d = el("details");
    d.append(el("summary", "", `Full ranking (${r.ranking.length})`),
      list(r.ranking.map((x) => `${x.rank}. ${x.location} - ${x.threat_score ?? "n/a"}/10 (confidence ${pct(x.confidence)})`)));
    box.append(d);
  }
  const ev = el("details");
  ev.append(el("summary", "", "Evidence and method"), el("pre", "agents-evidence", JSON.stringify(
    { evidence: r.evidence, not_assessed: r.not_assessed, research_gaps: r.research_gaps }, null, 1)));
  box.append(ev);
  const source = r.summary_source === "llm" ? "summary by Claude (grounded)" : "template summary";
  box.append(el("p", "agents-meta",
    `intent: ${r.intent} - ${source} - ${r.seconds}s${r.cached ? " (cached)" : ""}`));
  if (hasMapOutput(r.map)) {
    const show = el("button", "chat-offer", "Show on map");
    show.type = "button";
    show.addEventListener("click", async () => {
      show.disabled = true;
      const problems = await applyAgentMap(r.map);
      show.disabled = false;
      problems.forEach((p) => box.appendChild(el("p", "chat-line chat-error", p)));
    });
    const clear = el("button", "agents-clear", "Clear from map");
    clear.type = "button";
    clear.addEventListener("click", clearAgentLayers);
    const row = el("div", "agents-actions");
    row.append(show, clear);
    box.append(row);
  }
}

export function initAgentsPanel() {
  const root = document.getElementById("agents-panel");
  if (!root) return;

  const title = el("h2", "", "Ask the Ocean Intelligence agents");
  title.id = "agents-panel-title";
  root.setAttribute("aria-labelledby", title.id);
  const hint = el("p", "hint", "Risk rankings with evidence, country figures, or map changes.");

  // Conversation log (as the former "Ask the map" panel): one entry per turn.
  const log = el("div", "chat-log");
  log.id = "agents-log";
  log.setAttribute("role", "log");
  log.setAttribute("aria-live", "polite");
  log.setAttribute("aria-label", "Assistant conversation");
  log.tabIndex = 0;
  function add(className, ...children) {
    const item = el("div", `chat-msg ${className}`);
    item.append(...children);
    log.appendChild(item);
    log.scrollTop = log.scrollHeight;
    return item;
  }
  add("chat-bot", el("p", "chat-line", MSG_GREETING));
  const history = []; // last turns, for the team chat engine (map/filter requests)

  const form = el("form", "chat-form");
  form.noValidate = true;
  const label = el("label", "", "Your question");
  label.htmlFor = "agents-input";
  const row = el("div", "chat-row");
  const input = el("input");
  input.id = "agents-input";
  input.type = "text";
  input.maxLength = MAX_LENGTH;
  input.autocomplete = "off";
  input.placeholder = "e.g. Which shark habitats are most threatened?";
  const send = el("button", "chat-send", "Ask");
  send.type = "submit";
  row.append(input, send);
  form.append(label, row);

  const examples = el("div", "agents-examples");
  examples.setAttribute("role", "group");
  examples.setAttribute("aria-label", "Example questions");
  const status = el("p", "chat-status");
  status.setAttribute("role", "status");

  async function ask(question) {
    const mine = ++seq;
    add("chat-user", el("p", "chat-line", question));
    send.disabled = true;
    status.textContent = "Working on it...";
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
    let body = null;
    let failure = null;
    try {
      const res = await fetch(`${API_BASE}/agents/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, session_id: sessionId, filters: getFilters(), history: history.slice(-6) }),
        signal: controller.signal,
      });
      body = await res.json().catch(() => null);
      if (!res.ok) failure = res.status === 503 ? "the data is not built yet" : `server error ${res.status}`;
    } catch (err) {
      failure = err && err.name === "AbortError" ? "it took too long" : "could not reach the server";
    } finally {
      clearTimeout(timer);
    }
    if (mine !== seq) return; // a newer question was sent: drop this answer
    send.disabled = false;
    status.textContent = "";
    if (failure || !body) {
      add("chat-bot chat-error", el("p", "chat-line", `Sorry, I could not answer (${failure || "empty reply"}).`));
      return;
    }
    if (body.session_id) {
      sessionId = body.session_id;
      try {
        sessionStorage.setItem(SESSION_KEY, sessionId);
      } catch (err) {
        // storage blocked: keep the id in memory only
      }
    }
    history.push({ role: "user", text: question }, { role: "assistant", text: String(body.summary || "").slice(0, 500) });
    if (history.length > 12) history.splice(0, history.length - 12);

    if (body.intent === "map_chat" && body.chat) {
      // Map, filter, query or summary request, answered by the team chat engine.
      const item = add("chat-bot", ...renderChatReply(body.chat));
      const problems = await runCommands(body.chat.commands);
      problems.forEach((p) => item.appendChild(el("p", "chat-line chat-error", p)));
      return;
    }
    const answer = el("div", "agents-answer");
    renderAnswer(answer, body);
    add("chat-bot", answer);
    const problems = await applyAgentMap(body.map);
    problems.forEach((p) => answer.appendChild(el("p", "chat-line chat-error", p)));
    log.scrollTop = log.scrollHeight;
  }

  // The first FEATURED examples are shown; "More examples" shows the rest (30 Nov, tidier panel).
  const more = el("button", "agents-example agents-more", "More examples");
  more.type = "button";
  more.setAttribute("aria-expanded", "false");
  const extra = [];
  EXAMPLES.forEach(([text, question], i) => {
    const b = el("button", "agents-example", text);
    b.type = "button";
    b.addEventListener("click", () => {
      if (send.disabled) return; // one question at a time, so every question gets its answer
      ask(question);
    });
    if (i >= FEATURED) {
      b.hidden = true;
      extra.push(b);
    }
    examples.appendChild(b);
  });
  if (extra.length) {
    more.addEventListener("click", () => {
      const open = more.getAttribute("aria-expanded") !== "true";
      extra.forEach((b) => { b.hidden = !open; });
      more.setAttribute("aria-expanded", String(open));
      more.textContent = open ? "Fewer examples" : "More examples";
    });
    examples.appendChild(more);
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const question = input.value.trim();
    if (question.length < 2 || send.disabled) {
      input.focus();
      return;
    }
    input.value = "";
    input.focus();
    ask(question);
  });

  root.append(title, hint, log, status, form, examples);
}
