"""Static checks on the report panel and print view source (spec reports, tasks 3.1 and 3.2).

Validates: Requirements 6.3, 7.1-7.6 of spec reports. These read the JavaScript and HTML
as text; behaviour was checked in headless Edge and by hand (MANUAL_reports.md).
"""
from __future__ import annotations

import re
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"


def code(name: str) -> str:
    text = (FRONTEND / "js" / name).read_text(encoding="utf-8")
    return re.sub(r"(?m)^\s*//.*$", "", text)


PANEL = code("reportPanel.js")
VIEW = code("reportView.js")
BANNED = ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function")


def test_no_html_injection_apis():
    for source in (PANEL, VIEW):
        for banned in BANNED:
            assert banned not in source


def test_panel_never_changes_filters_or_the_map():
    assert "setFilters" not in PANEL and "executeMapCommand" not in PANEL and "__filterState" not in PANEL
    assert '/map.js"' not in PANEL and not re.search(r"\bL\.\w+\(", PANEL)  # no Leaflet use
    assert re.findall(r'^import .* from "(.*)";', PANEL, re.M) == [
        "./config.js", "./countries.js", "./state.js", "./reportView.js"]
    assert "getFilters" in PANEL  # reads the selected country only


def test_print_view_makes_no_requests_and_is_built_from_text_nodes():
    assert "fetch(" not in VIEW and "XMLHttpRequest" not in VIEW and "import " not in VIEW
    assert "textContent" in VIEW and "createTextNode" in VIEW


def test_panel_accessibility_and_states():
    assert "label.htmlFor" in PANEL and 'legend' in PANEL and 'setAttribute("role", "status")' in PANEL
    assert 'setAttribute("aria-live", "polite")' in PANEL
    assert 'setAttribute("aria-label", `Remove ${c.name}`)' in PANEL
    assert "Preparing report..." in PANEL and "Report downloaded:" in PANEL
    assert "Could not reach the server." in PANEL and "pop-up was blocked" in PANEL
    assert "download.disabled" in PANEL and "print.disabled" in PANEL


def test_limits_and_download_rules():
    assert "MAX_COUNTRIES = 25" in PANEL
    assert "response.ok" in PANEL  # nothing is saved for an error response
    assert re.search(r"filename=\"\(\[A-Za-z0-9\._-\]\+\)\"", PANEL)  # only plain file names are accepted
    assert "encodeURIComponent" in PANEL


def test_print_view_has_print_button_and_print_styles():
    assert "@media print" in VIEW and "no-print" in VIEW and "Print or save as PDF" in VIEW
    assert 'setAttribute("role", "note")' in VIEW and "not recorded" in VIEW


def test_wired_into_the_page():
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    app = (FRONTEND / "app.js").read_text(encoding="utf-8")
    assert 'id="report-panel"' in html
    assert 'from "./js/reportPanel.js"' in app and "initReportPanel();" in app
    # the assistant panel took the chat panel's place (30 Nov)
    assert html.index('id="agents-panel"') < html.index('id="report-panel"') < html.index('id="filters-panel"')
