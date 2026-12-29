"""Responder (spec chat, task 1.3): Interpretation -> ChatResponse.

    respond(interpretation, filters) -> dict

Every figure in a reply comes from a Query_Engine tool result: this module only
formats what the tools return and never calculates a figure of its own (chat
requirement 1.8). Tool errors become plain sentences; map Commands come from
the map tools, which validate them against the browser's rules.

ChatResponse (docs/contracts.md section 6):
  reply, intent, commands (list), offer ({label, commands} or None),
  table ({caption, columns, rows, total} or None), week, tools, imma_derived
"""
from __future__ import annotations

from backend.services.chat import entities
from backend.services.chat.rules import Interpretation
from backend.services.query_engine import data_access as da
from backend.services.query_engine import ontology
from backend.services.query_engine.registry import call

MAX_ROWS = 20
WORLD_BOUNDS = [-180, -60, 180, 80]
TOOL_CATEGORY = {"protected_area": "already_protected", "important_area": "should_be_protected", "pressure": "pressure"}
METRIC_LABEL = {
    "pct_protected": "% protected",
    "pct_highly_protected": "% highly protected",
    "pct_important_protected": "% of important areas protected",
    "pct_important_unprotected": "% of important areas unprotected",
    "unprotected_important_km2": "unprotected important area (km2)",
    "protected_km2": "protected area (km2)",
    "eez_km2": "EEZ area (km2)",
}
OP_WORDS = {"<": "below", "<=": "at most", ">": "above", ">=": "at least", "=": "exactly"}
HELP = (
    "I answer from the project's own data. You can ask me to:\n"
    "- Give figures for a country: \"How protected is Fiji?\"\n"
    "- Compare countries: \"Compare Fiji and Tonga\"\n"
    "- Rank countries: \"Which 5 countries are least protected?\"\n"
    "- Find countries by condition: \"Which countries are below 10% protected?\"\n"
    "- Find gaps: \"IMMA gaps in Australia over 90% unprotected\"\n"
    "- Change the filters: \"Show only EBSA and IMMA\", \"Show only OECMs\", \"Search reef\", \"Clear the filters\"\n"
    "- Define your own region: \"The Pacific region covers Fiji, Papua New Guinea and the Solomon Islands\"\n"
    "- Move the map: \"Zoom to Australia\", \"Move north\", \"Zoom out\", \"Show the whole world\""
)


# ------------------------------------------------------------------ formatting

def _pct(v) -> str:
    return "not available" if v is None else f"{v:.1f}%"


def _km2(v) -> str:
    return "not available" if v is None else f"{v:,.0f} km2"


def _cell(v, kind: str) -> str:
    if v is None:
        return "n/a"
    if kind == "pct":
        return f"{v:.1f}"
    if kind == "km2":
        return f"{v:,.0f}"
    return str(v)


def _kind(metric: str) -> str:
    return "km2" if metric.endswith("_km2") else "pct"


def _names(candidates: list[dict]) -> str:
    return ", ".join(f"{c['name']} ({c['iso3']})" for c in candidates[:5])


def _label(metric: str) -> str:
    return METRIC_LABEL.get(metric, metric)


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


COND_LABEL = {"pct_protected": "protected", "pct_highly_protected": "highly protected",
              "pct_important_protected": "of important areas protected",
              "pct_important_unprotected": "of important areas unprotected"}


def _conditions_text(conditions: list[dict]) -> str:
    return " and ".join(f"{COND_LABEL.get(c['field'], c['field'])} {OP_WORDS.get(c['op'], c['op'])} {c['value']:g}%"
                        for c in conditions)


# ------------------------------------------------------------------ the reply object

class _Reply:
    def __init__(self, intent: str):
        self.intent = intent
        self.text = ""
        self.commands: list[dict] = []
        self.offer: dict | None = None
        self.table: dict | None = None
        self.week: int | None = None
        self.tools: list[str] = []
        self.imma = False
        self.figures = False

    def run(self, name: str, args: dict | None = None) -> dict:
        env = call(name, args or {})
        self.tools.append(name)
        if env["ok"]:
            if env["flags"].get("imma_derived"):
                self.imma = True
            week = (env["data"].get("week") if isinstance(env["data"], dict) else None) or (env["source"] or {}).get("week")
            if week is not None:
                self.week = week
        return env

    def say(self, text: str, figures: bool = False) -> "_Reply":
        self.text = text
        self.figures = self.figures or figures
        return self

    def as_dict(self) -> dict:
        text = self.text
        if self.figures:
            text += f" Week {self.week} data, indicative only." if self.week is not None else " Data week unknown, indicative only."
        return {
            "reply": text, "intent": self.intent, "commands": self.commands, "offer": self.offer,
            "table": self.table, "week": self.week if self.figures else None,
            "tools": self.tools, "imma_derived": self.imma,
        }


def _failure(env: dict, subject: str = "") -> str:
    """One plain sentence for a tool error."""
    err = env.get("error") or {}
    code = err.get("code")
    cands = err.get("candidates") or []
    if code == "not_built":
        return f"{err.get('message', 'The data has not been built yet.')} I cannot give figures yet."
    if code == "ambiguous":
        return f"{err.get('message', 'That could mean several countries.')} Which did you mean: {_names(cands)}?"
    if code == "not_found":
        base = f"I could not find {subject}." if subject else "I could not find a match."
        if cands:
            return f"{base} Did you mean: {_names(cands)}?"
        # 1 Dec: say what else works, so a sea or region name gets somewhere ("Coral Triangle").
        return (f"{base} Try the full country name or its 3-letter code. For a sea or region, name an IHO "
                "sea area or UN region, for example \"gaps in the Celebes Sea\" or \"How protected is Melanesia?\".")
    if code == "invalid_input":
        return f"I could not run that: {err.get('message', 'the request was not valid')}"
    return "Something went wrong while looking that up. Please try again."


def _limit(p: dict) -> int:
    return max(1, min(int(p.get("limit") or 5), MAX_ROWS))


def _country_arg(p: dict):
    """(tool argument, is_selection). The first named country, else a leftover name, else the Selection."""
    if p.get("countries"):
        return p["countries"][0], False
    if p.get("unknown_country"):
        return p["unknown_country"], False
    if p.get("selection"):
        return p["selection"], True
    return None, False


ASK_COUNTRY = "Which country? Name one (for example \"How protected is Fiji?\") or select one on the map."


# How to use the page, by topic (6 Dec). Fixed text: it names real controls of this page.
HOW_TO = {
    "filter": (
        "To filter by country, type a name in the Country box at the top of the sidebar, or click a country on the map. "
        "To filter by dataset or category, tick them under Explore (the \"All filters\" button on the map opens it). "
        "You can also ask me: \"Show only EBSA and IMMA\" or \"Search reef\"."
    ),
    "draw": (
        "To draw your own area, press Draw area on the map (top left), click the map to add corners, then press Finish "
        "in the Explore tab. The protection figures for the area appear under the buttons. You can also type corners there."
    ),
    "upload": (
        "To add your own data, open the Data tab and choose a GeoJSON file under Upload your own dataset. "
        "It shows on the map as your uploaded data, and the filters apply to it."
    ),
    "select_several": (
        "To select several countries, press Select several on the map and click each country, or Ctrl or Cmd click. "
        "Compare them under Compare countries in the Analyse tab."
    ),
    "export": (
        "To export, select a country and press Download report (CSV) on its card on the map. "
        "The Analyse tab has Reports for several countries (CSV or JSON)."
    ),
    "share": "To share a view, copy the link under Share this view in the Analyse tab. It keeps the map position, filters and country.",
    "display": "To change the theme (light or dark), text size or colour scheme, use Display settings at the top of the sidebar.",
    "overlap": "To see where important-area types overlap, press Overlaps on the map, or pick an option under Overlaps in the Explore tab. Zoom in to level 4 or closer.",
    "gaps": "To see gaps (important areas with no protection found), press Gaps on the map, or ask me: \"Show gaps for KBA\".",
    "layers": "To show or hide layers, use the buttons at the top right of the map (Protected, Important, Gaps, Fishing) or tick datasets under All filters.",
    "zoom": "To move the map, drag to pan and use + and - to zoom. You can also ask me: \"Zoom to Australia\" or \"Show the whole world\".",
    "general": (
        "Start with the Country box at the top of the sidebar, or click a country on the map. "
        "The map buttons give you layers, gaps, Draw area, Select several and Overlaps. "
        "The tabs hold Ask (me), Explore (filters), Analyse (compare, reports, share) and Data (sources and upload). "
        "Ask me \"help\" for the questions I can answer."
    ),
}


# ------------------------------------------------------------------ intents

def _help(r: _Reply, p: dict, f: dict) -> _Reply:
    return r.say(HELP)


def _how_to(r: _Reply, p: dict, f: dict) -> _Reply:
    return r.say(HOW_TO.get(p.get("topic"), HOW_TO["general"]))


def _unknown(r: _Reply, p: dict, f: dict) -> _Reply:
    ex = entities.config().get("examples", {})
    lines = "\n".join(f"- {ex[k]}" for k in ("insight", "query", "filter", "map") if k in ex)
    return r.say(f"I did not understand that. Here are some things you can ask:\n{lines}\nSay \"help\" for more.")


def _country_summary(r: _Reply, p: dict, f: dict) -> _Reply:
    arg, from_selection = _country_arg(p)
    if arg is None:
        return r.say(ASK_COUNTRY)
    env = r.run("country_summary", {"country": arg})
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{arg}'"))
    d = env["data"]
    who = f"{d['name']} (the selected country)" if from_selection else d["name"]
    if p.get("focus") == "unprotected" and d.get("pct_important_unprotected") is not None:
        # "How much of Australia's important areas is not protected?": the answer first, then the context.
        return r.say(f"{who}: {_pct(d['pct_important_unprotected'])} of its important areas are not protected "
                     f"({_km2(d['unprotected_important_km2'])}); {_pct(d['pct_important_protected'])} are protected. "
                     f"{_pct(d['pct_protected'])} of its EEZ is protected.", figures=True)
    text = (f"{who}: {_pct(d['pct_protected'])} of its EEZ is protected and {_pct(d['pct_highly_protected'])} highly protected.")
    if d.get("pct_important_protected") is None:
        text += " Important-area figures are not available for this country."
    else:
        text += (f" Of its important areas, {_pct(d['pct_important_protected'])} are protected, leaving "
                 f"{_km2(d['unprotected_important_km2'])} unprotected.")
    if d.get("pressure_level"):  # Global Fishing Watch, scripts/build_pressure.py
        text += (f" Fishing pressure is {d['pressure_level']} ({d.get('fishing_hours_per_1000km2', 0):,.1f} AIS "
                 f"fishing hours per 1,000 km2 of EEZ in {d.get('pressure_year')}).")
    if d.get("note"):
        text += f" {d['note']}"
    return r.say(text, figures=True)


DATASET_WORDS = {"WDPA": ("protected area (WDPA)", "protected areas (WDPA)"), "EBSA": ("EBSA", "EBSAs"),
                 "IMMA": ("IMMA", "IMMAs"), "KBA": ("KBA", "KBAs"), "ISRA": ("ISRA", "ISRAs")}


def _dataset_words(ds: str, n: int) -> str:
    one, many = DATASET_WORDS.get(ds, (ds, ds))
    return one if n == 1 else many


def _country_releases(r: _Reply, p: dict, f: dict) -> _Reply:
    """What each weekly release added (1 Dec). Every number is a value of the country_releases Tool."""
    arg, from_selection = _country_arg(p)
    if arg is None:
        return r.say(ASK_COUNTRY)
    env = r.run("country_releases", {"country": arg})
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{arg}'"))
    d = env["data"]
    who = f"{d['name']} (the selected country)" if from_selection else d["name"]
    steps = []
    for w in d["weeks"]:
        added = [f"{n:,} {_dataset_words(ds, n)}" for ds, n in w["added_in_waters"].items()]
        if added:
            steps.append(f"week {w['week']} added {' and '.join(added)}")
    text = f"{who}, by weekly release (areas in its waters): " + "; ".join(steps) + "." if steps else \
        f"{who}: no release added data in its waters."
    if d["wdpa_changed"]:
        counts = ", ".join(f"week {w['week']} {w['wdpa_records']:,}" for w in d["weeks"])
        text += f" Its protected-area records (WDPA) changed between releases: {counts}."
    else:
        text += (f" Its protected-area records (WDPA) are the same in every release, so the protected share has not "
                 f"changed: {_pct(d['pct_protected'])} of its EEZ.")
    r.table = {
        "caption": f"What each release added: {d['name']}",
        "columns": ["Week", "New datasets", "Areas in its waters", "WDPA records"],
        "rows": [[str(w["week"]), ", ".join(w["new_datasets"]) or "none",
                  ", ".join(f"{ds} {n:,}" for ds, n in w["added_in_waters"].items()) or "0",
                  f"{w['wdpa_records']:,}"] for w in d["weeks"]],
        "total": len(d["weeks"]),
    }
    return r.say(text, figures=True)


def _fishing_ranking(r: _Reply, p: dict, f: dict) -> _Reply:
    """Where fishing is highest (1 Dec). Every number is a value of the fishing_pressure_ranking Tool."""
    args = {"by": p.get("by", "areas"), "limit": _limit(p)}
    arg, _ = _country_arg(p)
    if arg and args["by"] == "areas":
        args["country"] = arg
    if p.get("dataset"):
        args["dataset"] = p["dataset"]
    env = r.run("fishing_pressure_ranking", args)
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{arg}'" if arg else ""))
    d = env["data"]
    if not d["rows"]:
        if p.get("dataset") == "ISRA":
            return r.say("ISRA areas have no data yet, so their fishing pressure cannot be shown.")
        where = f" in {d['country']['name']}" if d.get("country") else ""
        return r.say(f"No important area{where} has AIS fishing measured inside it. {d['note']}")
    if d["by"] == "countries":
        items = [f"{x['name']} ({x['fishing_hours_per_1000km2']:,.1f} hours per 1,000 km2, {x['pressure_level']})"
                 for x in d["rows"]]
        text = f"Highest fishing pressure by country, AIS fishing hours per 1,000 km2 of EEZ in {d['year']}: " + "; ".join(items) + "."
        r.table = {"caption": "Fishing pressure by country", "columns": ["Country", "Hours per 1,000 km2", "Level"],
                   "rows": [[x["name"], f"{x['fishing_hours_per_1000km2']:,.1f}", x["pressure_level"] or "n/a"] for x in d["rows"]],
                   "total": d["countries_rated"]}
    else:
        where = f" in {d['country']['name']}" if d.get("country") else ""
        items = [f"{x['name']} ({x['dataset']}, {x['fishing_hours_per_km2']:,.2f} hours per km2)" for x in d["rows"]]
        text = (f"Important areas{where} with the most AIS fishing inside them in {d['year']}: " + "; ".join(items) + ".")
        r.table = {"caption": f"Fishing pressure in important areas{where}",
                   "columns": ["Area", "Dataset", "Country", "Hours per km2", "Main gear"],
                   "rows": [[x["name"], x["dataset"], x["iso3"] or "", f"{x['fishing_hours_per_km2']:,.2f}",
                             (x["main_gear"] or "").replace("_", " ")] for x in d["rows"]],
                   "total": d["areas_measured"]}
        # "Show the fishing layer": GFW added to the layers already shown (showLayers replaces the list).
        current = [d for d in (f.get("datasets") or ["MPA", "OECM", "EBSA", "IMMA"]) if d != "GFW"]
        r.offer = {"label": "Show the fishing layer",
                   "commands": [{"action": "showLayers", "datasets": _as_layers(current + ["GFW"])}]}
    return r.say(f"{text} {d['note']}", figures=True)


def _count_records(r: _Reply, p: dict, f: dict) -> _Reply:
    """How many records each dataset has (1 Dec). Every number is a value of the dataset_counts Tool."""
    arg, from_selection = _country_arg(p)
    env = r.run("dataset_counts", {"country": arg} if arg else {})
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{arg}'"))
    d = env["data"]
    parts = [f"{n:,} {ds}" for ds, n in d["counts"].items()]
    if d["scope"] == "world":
        text = (f"The newest release has {d['total']:,} records: " + ", ".join(parts) +
                f" (WDPA is protected areas and OECMs: {d['wdpa_polygons']:,} polygons and {d['wdpa_points']:,} points).")
    else:
        who = f"{d['name']} (the selected country)" if from_selection else d["name"]
        text = f"In the waters of {who}: " + ", ".join(parts) + f", {d['total']:,} in all."
    return r.say(text, figures=True)


def _country_rank(r: _Reply, p: dict, f: dict) -> _Reply:
    """Where each named country stands among all countries (rank 1 is the highest share)."""
    names = p.get("countries") or []
    if not names:
        return r.say(ASK_COUNTRY)
    parts = []
    for arg in names[:4]:
        env = r.run("country_rank", {"country": arg})
        if not env["ok"]:
            return r.say(_failure(env, f"a country called '{arg}'"))
        d = env["data"]
        ranks = d["ranks"]

        def one(metric: str, label: str) -> str | None:
            x = ranks.get(metric) or {}
            if x.get("rank") is None:
                return None
            tie = f", tied with {x['tied'] - 1} other{'s' if x['tied'] > 2 else ''}" if (x.get("tied") or 1) > 1 else ""
            return f"{x['rank']} of {x['of']} {label}{tie}"
        bits = [b for b in (one("pct_protected", "countries by share protected"),
                            one("pct_important_protected", "by share of important areas protected")) if b]
        parts.append(f"{d['name']} ranks " + " and ".join(bits) if bits else f"{d['name']} has no rank: its figures are missing")
    return r.say("; ".join(parts) + ". Rank 1 is the highest share, and only countries with the figure are ranked.", figures=True)


def _compare(r: _Reply, p: dict, f: dict) -> _Reply:
    names = p.get("countries") or []
    if len(names) < 2:
        return r.say("Name two countries to compare, for example \"Compare Fiji and Tonga\".")
    env = r.run("compare_countries", {"countries": names[:4]})
    if not env["ok"]:
        return r.say(_failure(env, "one of those countries"))
    d = env["data"]
    parts = [f"{c['name']}: {_pct(c['pct_protected'])} protected, {_pct(c['pct_highly_protected'])} highly protected, "
             f"{_pct(c['pct_important_protected'])} of important areas protected" for c in d["countries"]]
    by_iso = {c["iso3"]: c["name"] for c in d["countries"]}
    words = {"pct_protected": "protected", "pct_highly_protected": "highly protected",
             "pct_important_protected": "of important areas protected"}
    diffs = [f"{words[x['metric']]}: {by_iso[x['highest']]} is {x['gap_points']:.1f} points above {by_iso[x['lowest']]}"
             for x in d["differences"]]
    text = "; ".join(parts) + "."
    if diffs:
        text += " Differences, " + "; ".join(diffs) + "."
    r.table = {
        "caption": "Country comparison",
        "columns": ["Country", "% protected", "% highly protected", "% important protected", "Unprotected important (km2)"],
        "rows": [[c["name"], _cell(c["pct_protected"], "pct"), _cell(c["pct_highly_protected"], "pct"),
                  _cell(c["pct_important_protected"], "pct"), _cell(c["unprotected_important_km2"], "km2")]
                 for c in d["countries"]],
        "total": len(d["countries"]),
    }
    return r.say(text, figures=True)


def _rank(r: _Reply, p: dict, f: dict) -> _Reply:
    metric, order, n = p.get("metric", "pct_protected"), p.get("order", "desc"), _limit(p)
    env = r.run("rank_countries", {"metric": metric, "order": order, "limit": n})
    if not env["ok"]:
        return r.say(_failure(env))
    d = env["data"]
    kind = _kind(metric)
    rows = [[str(x["rank"]), x["name"], _cell(x["value"], kind)] for x in d["rows"]]
    r.table = {"caption": f"{'Lowest' if order == 'asc' else 'Highest'} {len(rows)} countries by {_label(metric)}",
               "columns": ["Rank", "Country", _label(metric)], "rows": rows, "total": d["total"]}
    text = f"{'Lowest' if order == 'asc' else 'Highest'} {len(rows)} of {d['total']} countries with data, by {_label(metric)}."
    if d["excluded_null"]:
        text += f" {d['excluded_null']} countries are left out because the figure is missing."
    return r.say(text, figures=True)


def _query_countries(r: _Reply, p: dict, f: dict) -> _Reply:
    conditions, n = p.get("conditions") or [], _limit(p)
    if not conditions:
        return r.say("I need a condition, for example \"Which countries are below 10% protected?\"")
    env = r.run("filter_countries", {"conditions": conditions, "limit": n})
    if not env["ok"]:
        return r.say(_failure(env))
    d = env["data"]
    said = _conditions_text(conditions)
    if d["total"] == 0:
        return r.say(f"No countries match: {said}.", figures=True)
    metrics = list(dict.fromkeys(c["field"] for c in conditions))
    r.table = {"caption": f"Countries with {said}", "columns": ["Country"] + [_label(m) for m in metrics],
               "rows": [[x["name"]] + [_cell(x[m], _kind(m)) for m in metrics] for x in d["rows"]], "total": d["total"]}
    text = f"{d['total']} countries match: {said}."
    text += f" Showing {d['returned']}." if d["returned"] < d["total"] else f" Showing all {d['total']}."
    if d["excluded_null"]:
        text += f" {d['excluded_null']} countries were left out because a figure is missing."
    return r.say(text, figures=True)


def _gap_args(p: dict) -> tuple[dict, bool]:
    args: dict = {}
    arg, from_selection = _country_arg(p)
    if arg is not None:
        args["country"] = arg
    if p.get("datasets"):
        args["datasets"] = list(p["datasets"])
    return args, from_selection


def _query_gaps(r: _Reply, p: dict, f: dict) -> _Reply:
    args, _ = _gap_args(p)
    args["limit"] = _limit(p)
    if p.get("conditions"):
        args["conditions"] = p["conditions"]
    env = r.run("filter_gaps", args)
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{args.get('country')}'"))
    d = env["data"]
    scope = " ".join(filter(None, [
        "/".join(d["filters"].get("datasets", [])) or None, "gap features",
        f"in {d['filters']['country']['name']}" if "country" in d["filters"] else None]))
    said = ""
    if d["conditions"]:
        said = " with " + " and ".join(
            f"% unprotected {OP_WORDS.get(c['op'], c['op'])} {c['value']:g}" for c in d["conditions"])
    if d["total"] == 0:
        return r.say(f"No {scope}{said} found.", figures=True)
    r.table = {"caption": f"{scope[:1].upper()}{scope[1:]}{said}, largest gap first",
               "columns": ["Name", "Dataset", "Area (km2)", "% unprotected"],
               "rows": [[x["name"] or "(unnamed)", x["dataset"], _cell(x["area_km2"], "km2"), _cell(x["pct_unprotected"], "pct")]
                        for x in d["rows"]], "total": d["total"]}
    text = f"{d['total']} {scope}{said}."
    text += f" Showing the largest {d['returned']}." if d["returned"] < d["total"] else f" Showing all {d['total']}."
    if d["offer_commands"]:
        r.offer = {"label": "Show on map", "commands": d["offer_commands"]}
    return r.say(text, figures=True)


def _gap_summary(r: _Reply, p: dict, f: dict) -> _Reply:
    args, _ = _gap_args(p)
    env = r.run("gap_summary", args)
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{args.get('country')}'"))
    d = env["data"]
    where = f" in {d['filters']['country']['name']}" if "country" in d["filters"] else ""
    ds = "/".join(d["filters"].get("datasets", []))
    text = (f"There are {d['gap_features']} {ds + ' ' if ds else ''}gap features{where}. "
            f"Fully unprotected: {d['fully_unprotected_features']}.")
    if d.get("country_unprotected_important_km2") is not None:
        text += f" The unprotected important area of {d['filters']['country']['name']} is {_km2(d['country_unprotected_important_km2'])}."
    types = d["filters"].get("datasets")
    show = r.run("map_set_gap_mode", {"enabled": True, **({"types": types} if types else {})})
    if show["ok"]:
        r.offer = {"label": "Show on map", "commands": show["data"]["commands"]}
    return r.say(text, figures=True)


def _show_gaps(r: _Reply, p: dict, f: dict) -> _Reply:
    enabled = bool(p.get("enabled", True))
    types = p.get("datasets") or []
    env = r.run("map_set_gap_mode", {"enabled": enabled, **({"types": types} if types else {})})
    if not env["ok"]:
        return r.say(_failure(env))
    r.commands = list(env["data"]["commands"])
    if not enabled:
        return r.say("Gaps are off.")
    text = "Showing gaps" + (f" for {' and '.join(types)}" if types else "")
    arg, from_selection = _country_arg(p)
    if arg is not None:
        sel = r.run("map_select_country", {"country": arg})
        if not sel["ok"]:
            r.commands = []
            return r.say(_failure(sel, f"a country called '{arg}'"))
        r.commands = sel["data"]["commands"] + r.commands
        text += f" in {sel['data']['summary'].removeprefix('Selected ').rstrip('.')}"
    return r.say(text + ".")


def _list_regions(r: _Reply, p: dict, f: dict) -> _Reply:
    args = {"dataset": p["dataset"], "order": p.get("order", "area_desc"), "limit": _limit(p)}
    arg, _ = _country_arg(p)
    if arg is not None:
        args["country"] = arg
    env = r.run("list_regions", args)
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{arg}'"))
    d = env["data"]
    if not d["dataset_in_latest_snapshot"]:
        return r.say(f"There are no {args['dataset']} regions in the latest snapshot (week {d['week']}) yet.")
    if d["total"] == 0:
        return r.say(f"No {args['dataset']} regions found for that country.", figures=True)
    big = "Smallest" if args["order"] == "area_asc" else "Largest"
    r.table = {"caption": f"{big} {args['dataset']} regions", "columns": ["Name", "Countries", "Area (km2)"],
               "rows": [[x["name"] or "(unnamed)", x["iso3"] or "", _cell(x["area_km2"], "km2")] for x in d["rows"]],
               "total": d["total"]}
    text = f"{d['total']} {args['dataset']} {'region' if d['total'] == 1 else 'regions'}"
    text += f" for {d['filters']['country']['name']}." if "country" in d["filters"] else "."
    text += f" Showing the {big.lower()} {d['returned']}." if d["returned"] < d["total"] else ""
    return r.say(text, figures=True)


def _category_summary(r: _Reply, p: dict, f: dict) -> _Reply:
    cat = TOOL_CATEGORY.get(p.get("category", ""), "already_protected")
    env = r.run("category_summary", {"category": cat})
    if not env["ok"]:
        return r.say(_failure(env))
    d = env["data"]
    if not d["available"]:
        return r.say(d["note"])
    if cat == "already_protected":
        text = (f"Across the EEZs of {d['countries_in_scope']} countries, {_pct(d['pct_protected'])} is protected "
                f"({_km2(d['protected_km2'])} of {_km2(d['total_eez_km2'])}) and {_pct(d['pct_highly_protected'])} is highly protected.")
    elif cat == "pressure":  # Global Fishing Watch fishing pressure (scripts/build_pressure.py)
        lv = d["by_level"]
        top = ", ".join(f"{t['name']} ({t['fishing_hours_per_1000km2']:,.0f})" for t in d["highest_density"][:3])
        text = (f"Fishing pressure in {d['year']}: {lv['high']} countries high, {lv['medium']} medium and {lv['low']} low "
                f"(of {d['countries_rated']} rated). Highest fishing hours per 1,000 km2 of EEZ: {top}. {d['note']}")
        return r.say(text, figures=True)
    else:
        text = (f"Important areas inside {d['countries_with_important_areas']} countries' EEZs cover {_km2(d['important_km2'])}; "
                f"{_pct(d['pct_important_protected'])} is protected, leaving {_km2(d['unprotected_important_km2'])} unprotected.")
    return r.say(f"{text} {d['scope']}", figures=True)


# ------------------------------------------------------------------ map and filter intents

def _map(r: _Reply, tool: str, args: dict) -> _Reply:
    env = r.run(tool, args)
    if not env["ok"]:
        return r.say(_failure(env, f"a country called '{args.get('country')}'" if "country" in args else ""))
    r.commands = list(env["data"]["commands"])
    return r.say(env["data"].get("summary", "Done."))


def _zoom_country(r: _Reply, p: dict, f: dict) -> _Reply:
    """Zoom to a named region (an MPA, EBSA, seascape...) when one is named, else to the country."""
    arg, _ = _country_arg(p)
    place = p.get("place")
    if place:
        args = {"name": place, **({"country": p["countries"][0]} if p.get("countries") else {})}
        env = r.run("map_zoom_to_region", args)
        if env["ok"]:
            r.commands = list(env["data"]["commands"])
            d = env["data"]
            text = d["summary"]
            if d["other_matches"]:
                text += f" Other matches: {', '.join(d['other_matches'][:3])}."
            return r.say(text)
        if p.get("countries"):  # "zoom to <unknown place> in <country>": the country at least
            return _map(r, "map_zoom_to", {"country": p["countries"][0]}).say(
                f"I could not find a region named '{place}', so I zoomed to the country instead.")
        country = r.run("map_zoom_to", {"country": arg}) if arg else {"ok": False}
        if country["ok"]:
            r.commands = list(country["data"]["commands"])
            return r.say(country["data"]["summary"])
        return r.say(f"I could not find a country or a region named '{place}' in the loaded datasets "
                     "(protected areas, EBSA, IMMA, KBA and ISRA). Try another name, for example "
                     "\"Zoom to the Great Barrier Reef\" or \"Zoom to Fiji\".")
    return r.say(ASK_COUNTRY) if arg is None else _map(r, "map_zoom_to", {"country": arg})


def _select_country(r: _Reply, p: dict, f: dict) -> _Reply:
    arg, _ = _country_arg(p)
    return r.say(ASK_COUNTRY) if arg is None else _map(r, "map_select_country", {"country": arg})


def _clear(r: _Reply, p: dict, f: dict) -> _Reply:
    return _map(r, "map_clear", {})


WDPA_LAYERS = ("MPA", "OECM")  # the map shows WDPA as these two layers (docs/contracts.md section 4)


def _layer_ids() -> list[str]:
    """Map layer ids in dataset order, with WDPA replaced by MPA and OECM."""
    out: list[str] = []
    for d in ontology.ids("dataset"):
        out.extend(WDPA_LAYERS if d == "WDPA" else [d])
    return out


def _as_layers(ids, wdpa_parts=None) -> list[str]:
    """Dataset ids as map layer ids: WDPA becomes the parts named (or both). Unknown ids are dropped."""
    allowed = _layer_ids()
    out: list[str] = []
    for d in ids:
        parts = (list(wdpa_parts or []) or list(WDPA_LAYERS)) if d == "WDPA" else [d]
        out.extend(x for x in parts if x in allowed and x not in out)
    return out


def _filter_datasets(r: _Reply, p: dict, f: dict) -> _Reply:
    picked = _as_layers(p.get("datasets", []), p.get("wdpa_layers") or [])
    if not picked:
        return r.say("Which datasets? For example \"Show only EBSA and IMMA\".")
    current = _as_layers(f.get("datasets", []))
    mode = p.get("mode", "only")
    if mode == "only":
        target = picked
    elif mode == "add":
        target = list(dict.fromkeys(current + picked)) if current else picked
    else:
        base = current or _layer_ids()
        target = [d for d in base if d not in picked]
        if not target:
            return r.say("That would hide every dataset, so I left the filters as they are.")
    env = r.run("map_set_filters", {"datasets": target})
    if not env["ok"]:
        return r.say(_failure(env))
    r.commands = list(env["data"]["commands"])
    text = {"only": f"Showing {_join(target)} only.",
            "add": f"Showing {_join(target)}.",
            "remove": f"Hiding {_join(picked)}; showing {_join(target)}."}[mode]
    if p.get("countries"):  # "show EBSA and KBA for Brazil": the country filter too
        sel = r.run("map_select_country", {"country": p["countries"][0]})
        if not sel["ok"]:
            r.commands = []
            return r.say(_failure(sel, f"a country called '{p['countries'][0]}'"))
        r.commands = list(env["data"]["commands"]) + list(sel["data"]["commands"])
        text = text.rstrip(".") + f" for {sel['data']['summary'].removeprefix('Selected ').rstrip('.')}."
    latest = da.release_weeks()["latest"]
    if latest is not None:
        def week_of(d: str) -> int:
            return ontology.get("dataset", "WDPA" if d in WDPA_LAYERS else d).get("release_week") or 0
        waiting = [d for d in picked if mode != "remove" and week_of(d) > latest and not _loaded_early(d)]
        if waiting:
            text += (f" {' and '.join(waiting)} has no data yet: the newest release is week {latest}." if len(waiting) == 1
                     else f" {' and '.join(waiting)} have no data yet: the newest release is week {latest}.")
    return r.say(text)


def _loaded_early(dataset: str) -> bool:
    """A dataset loaded before its official release week (1 Dec): GFW fishing effort, built by
    scripts/build_pressure.py on 30 Nov, is on the map although its release week is 6."""
    if dataset != "GFW":
        return False
    try:
        from backend.services.fishing_grid import grid_path

        path = grid_path()
        return bool(path and path.exists())
    except Exception:  # noqa: BLE001 - a missing module or file means not loaded
        return False


def _filter_category(r: _Reply, p: dict, f: dict) -> _Reply:
    cats = list(p.get("categories") or [])
    if not cats:
        return r.say("Which category? For example \"Show only protected areas\".")
    env = r.run("map_set_filters", {"categories": cats})
    if not env["ok"]:
        return r.say(_failure(env))
    r.commands = list(env["data"]["commands"])
    return r.say(f"Showing {_join([c.replace('_', ' ') + 's' for c in cats])} only.")


def _filter_name(r: _Reply, p: dict, f: dict) -> _Reply:
    text = (p.get("text") or "").strip()
    if not text:
        return r.say("What name should I search for? For example \"Search reef\".")
    env = r.run("map_set_filters", {"name_query": text})
    if not env["ok"]:
        return r.say(_failure(env))
    r.commands = list(env["data"]["commands"])
    return r.say(f"Searching for regions named \"{text}\".")


def _define_region(r: _Reply, p: dict, f: dict) -> _Reply:
    """A custom region: name the group, select and highlight its countries (26 Nov)."""
    unknown = list(p.get("unknown") or [])
    missing = f" I could not find {_join([repr(u) for u in unknown])} as {'a country' if len(unknown) == 1 else 'countries'}." if unknown else ""
    if len(p.get("countries") or []) < 2:
        return r.say(f"A region needs at least two countries I can find.{missing} Try the full country names.")
    env = r.run("map_define_region", {"name": p.get("name") or "Custom region", "countries": list(p.get("countries") or [])})
    if not env["ok"]:
        return r.say(_failure(env, "one of those countries"))
    d = env["data"]
    r.commands = list(d["commands"])
    names = _join([c["name"] for c in d["countries"]])
    return r.say(f"Defined {d['name']} as {names}.{missing} They are highlighted on the map, and the Compare countries card "
                 f"shows their combined figures. Ask \"How protected is {d['name']}?\" for the totals.")


def _region_summary(r: _Reply, p: dict, f: dict) -> _Reply:
    env = r.run("group_summary", {"countries": list(p.get("countries") or []), "name": p.get("name") or ""})
    if not env["ok"]:
        return r.say(_failure(env, "one of the region's countries"))
    d = env["data"]
    t = d["totals"]
    text = (f"{p.get('name') or 'Together'} ({len(d['countries'])} countries: {_join([c['name'] for c in d['countries']])}): "
            f"{_pct(t.get('pct_protected'))} of their combined EEZs is protected and {_pct(t.get('pct_highly_protected'))} "
            f"highly protected; {_pct(t.get('pct_important_protected'))} of their important areas are protected.")
    if t.get("left_out", {}).get("important"):
        text += f" Left out of the important-area total for missing figures: {', '.join(t['left_out']['important'])}."
    text += " Totals add up the countries' areas; percentages are shares of those sums."
    return r.say(text, figures=True)


def _show_region(r: _Reply, p: dict, f: dict) -> _Reply:
    codes = list(p.get("countries") or [])
    r.commands = [{"action": "setFilters", "filters": {"countries": codes, "country": codes[-1], "regionName": p.get("name") or ""}}]
    return r.say(f"Showing {p.get('name') or 'the region'} on the map.")


HANDLERS = {
    "define_region": _define_region, "region_summary": _region_summary, "show_region": _show_region,
    "help": _help, "how_to": _how_to, "unknown": _unknown, "country_summary": _country_summary, "compare": _compare,
    "country_releases": _country_releases, "fishing_ranking": _fishing_ranking, "count_records": _count_records,
    "country_rank": _country_rank,
    "rank_countries": _rank, "query_countries": _query_countries, "query_gaps": _query_gaps,
    "gap_summary": _gap_summary, "show_gaps": _show_gaps, "list_regions": _list_regions,
    "category_summary": _category_summary, "zoom_country": _zoom_country, "select_country": _select_country,
    "clear_filters": _clear, "filter_datasets": _filter_datasets, "filter_category": _filter_category,
    "filter_name": _filter_name,
    "zoom_world": lambda r, p, f: _map(r, "map_zoom_to", {"bounds": WORLD_BOUNDS}).say("Showing the whole world."),
    "zoom_by": lambda r, p, f: _map(r, "map_zoom_by", {"delta": int(p.get("delta", 1))}),
    "pan": lambda r, p, f: _map(r, "map_pan", {"direction": p.get("direction", "north")}),
}


def respond(interpretation: Interpretation, filters: dict | None = None) -> dict:
    """Run the Intent through the Query_Engine and build the ChatResponse."""
    reply = _Reply(interpretation.intent)
    handler = HANDLERS.get(interpretation.intent, _unknown)
    handler(reply, interpretation.params, filters or {})
    out = reply.as_dict()
    for note in interpretation.notes:
        out["reply"] += f" Note: {note}" + ("" if note.endswith((".", ")")) else ".")
    return out
