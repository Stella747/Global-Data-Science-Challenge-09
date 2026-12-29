# Test report: milestone 2026-11-21 (week 4 optional extra `w4-well-protected`)

Tester run. No application code was changed. Nothing was committed or pushed. The date in the file name is the
milestone date (week 4, 21 Nov); the checks were run on the 26 Nov build.

## Summary
- Requirement checked: `w4-well-protected` ("Show which important areas are already well protected, using MPAtlas protection levels (optional extra)").
- Result: **PASS**. 22 checks passed, 0 failed, 5 not checked (listed below). `done` was set to `true`.
- Automated suite: 772 passed, 0 failed, 8 skipped. Smoke check passed.
- Bugs found: none that block. 3 small notes.

## Automated suite
- `..\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` from `solution`: **772 passed, 0 failed, 8 skipped**, 1 warning (a shapely deprecation message), 92 s. Same counts as 26 Nov.
- `scripts/smoke_check.py` (it starts its own app on a free port): `/`, `/health`, `/eez?limit=1`, `/country-boundaries`, `/regions?week=1&limit=1` and `/api/upload` all 200. "SMOKE CHECK PASSED".
- Existing tests for this feature are in `backend/tests/test_well_protected.py`: the definition lives in `metrics.json`; the route returns the file with filters; 503 without the file (both routes); routes registered; real build outputs consistent (77); the MPAtlas layer matches its manifest; a text check that the frontend files contain the card, legend rows and citation.
- **Criteria with no automated test (gaps):** no test runs `wellProtected.js` or `mpatlasLayer.js` in a browser. These were covered only by the manual checks below: drawing on the map, the country filter in the card, the 503, 500 and unreachable messages, keyboard use, text shown as text, the legend rows per level, and the link attributes. I did not add test files: the JS has no unit test harness in the repo (no node tests), so a new Python test would only repeat the existing text check.

## How it was checked
- The app on port 8000 was **already running an older server** (process 6952, started 26 Nov 13:33 with the system Python). It answers 404 for `/well-protected`, so it was started before this feature was built. I did not stop it. I started a fresh server from the `solution` folder with the project Python on **port 8013** (`CHAT_AGENT_ENABLED=false`, rule-based chat), week 4 data. The page and API results below all come from that server.
- Browser: headless Microsoft Edge driven over the DevTools protocol, with real mouse events (move, press, release) and real key events (typing, Space, Enter, Tab), on a freshly loaded page each time. A few JavaScript calls were used only to read results (layers on the map, legend text) and to move the map. Two JS calls set state directly (`setFilters({country:'ATA'})` and the fetch overrides for the error states, see below). Temporary scripts were in the system temp folder, not the repo, and were deleted afterwards.
- The deployed site was not opened (Edge blocks it here, as in the 26 Nov report).

## Results
| Criterion | Result | What I did and saw |
|---|---|---|
| Card exists, unticked at start, no layer drawn | Pass | `#well-protected-panel` shows the title "Well protected", the checkbox "Show important areas that are already well protected" and the hint. Checkbox unchecked, 0 layers in `wellPane`, no "Well protected" legend row. |
| Real click draws the well protected areas | Pass | Real mouse click on the checkbox: status "77 well protected important areas." 77 layers in the map pane, 77 unique ids, **the same 77 `region_id`s as `GET /well-protected`**. By dataset: EBSA 3, IMMA 10, KBA 64. Screenshot read: dark green thick outlines with a light green fill, drawn over the other layers. |
| Count compared with API and data | Pass, no difference | `GET /well-protected`: `matched` 77, `min_pct` 50, `levels` [full, high]; EBSA 3, IMMA 10, KBA 64; share range 50.13% to 100.0%; no duplicate ids; no empty geometry; no area with highly protected km2 above its area (0 cases). Matches the expected 77 (3 / 10 / 64). Not re-derived from the raw MPAtlas geodatabase: I did not run the build scripts. |
| Percentages never above 100% | Pass | Maximum 100.0 in `pct_highly_protected` (Northwestern Hawaiian Islands, KBA). |
| MPATLAS row draws all zones shaded by level | Pass | Real click on `#filter-dataset-MPATLAS` ("MPATLAS: MPAtlas zones"): 1,567 layers in `mpatlasPane`: full 348, high 205, light 300, minimal 67, incompatible 196, unknown 451 (same counts as the data file and the status notes). Screenshot at Fiji / Vanuatu read: brown zones, darker fill for stronger levels, "unknown" outline only. |
| Legend lists the levels | Pass | Legend rows: "MPAtlas: Full protection", "High protection", "Light protection", "Minimal protection", "Incompatible with conservation", "Level unknown" (6 rows) plus "Well protected important area (half or more in full or high MPAtlas protection)" when the card is on. Level names are in text, so colour is not the only signal. |
| MPAtlas citation and link shown | Pass | Legend citation starts "Marine Conservation Institute (2026). MPAtlas [On-line], September 2026 release...". Link "mpatlas.org": `href` https://mpatlas.org/, `rel="noopener noreferrer"`, `target="_blank"`, visible. Shown when the MPATLAS row or the card is on. |
| IMMA citation shown when IMMA is involved | Pass | With IMMA ticked: IMMA citation shown. With **no dataset ticked** (`#ds=all`) and only the card on: the IMMA, KBA and MPAtlas citations all appear (the card's results contain IMMA and KBA). Without the card and no datasets: no citations. |
| Card with a country selected | Pass | Typed in the real "Find a country" box and pressed Enter. France: 10 on the map, API 10, status "10 well protected important areas in or near FRA." United States: 20, API 20. Fiji: "No well protected important areas for this country." and 0 drawn. Antarctica (ATA): 1 (Ross Sea, whose iso3 is `ATA;ABNJ`; the API finds it with `iso3=ATA` and `iso3=ABNJ`). Country changed while the card is on: redraws. Country removed: back to 77. |
| Card with nothing ticked | Pass | Untick by real click: layers removed (0), status empty, "Well protected" row gone from the legend. With all datasets unticked, the card still draws its 77 areas by itself. |
| Dataset with no data (ISRA, GFW) | Pass | ISRA and GFW rows are greyed and cannot be ticked (still unchecked after a real click). Row text "no data yet". Data sources card lists them as "Announced", Week 5, 28 Nov and Week 6, 5 Dec, under "NOT AVAILABLE YET". No numbers shown for them, nothing in the legend. (The wording is "no data yet" on the row and "Not available yet" on the card, not "not available" word for word.) |
| MPATLAS shown in the data sources card | Pass | "MPATLAS ... Supplementary, no release week, 1,567 regions, Already protected" with the citation. |
| Text inserted as text | Pass | Typed `<b>x</b>`, `<img src=x onerror=window.__pwn=1>` and 300 "A"s into the name search box, and `<b>x</b>` into the country search. 0 `<b>` or `<img>` elements in the panels, `window.__pwn` stayed undefined, messages "no areas match the country or name filter" and "No country matches." as plain text. The hover tooltip is built with `textContent`. |
| Tooltip | Pass | Real mouse move over Northwestern Hawaiian Islands: "Northwestern Hawaiian Islands (KBA): 100% in full or high protection". |
| Keyboard | Pass | Focus on the checkbox, real Space key: ticked, 77 drawn. Space again: unticked, 0 drawn. Label linked to the checkbox (`for`), outline style solid on focus, Tab moves on to the next button. Status line has `role="status"`, `aria-live="polite"`. |
| Error states | Pass (simulated) | I replaced `fetch` in the page so that `/well-protected` answers 503, 500, or fails to connect: "This has not been built yet.", "Could not load the well protected areas.", "Could not reach the server." Nothing drawn, no script error. The 503 on the real server was not triggered (it needs the data file removed); the route 503 is covered by an existing unit test. |
| Quick repeated clicks | Pass | 5 real clicks in a row (odd number): ends ticked, 77 drawn, no duplicate layers. |
| Category filter | Pass | With "Should be protected" ticked, the MPATLAS row says "hidden by category filter" and 0 zones are drawn. |
| Indicative-only banner | Pass | "Indicative findings only. An area with no protection status may still be ecologically important, and nothing on this map is a recommendation to protect an area." Visible at the top, in all screenshots. The card also says "Indicative only: zones MPAtlas has not graded do not count." |
| Share link | Pass (as designed) | `#v=-18,178,5&ds=MPATLAS` on a fresh load: MPATLAS ticked, 1,567 zones, 6 legend rows, view -18, 178 zoom 5, and the Share box shows the same address. The card is **not** in the link by design (code comment); ticking it left the address unchanged, and a reload opens with it unticked. |
| Date line | Pass | Ross Sea IMMA (bbox 360 degrees wide), Northwestern Hawaiian Islands and Papahānaumokuākea zones draw on both sides; the world view at zoom 2 has no stray long lines. The map does not repeat data beyond 180 degrees east (the empty strip at the right edge at lng 180), which is the known map behaviour, not new. |
| Layout at 360 px | Pass (partly) | No horizontal scrolling; the label is 242 x 36 px, so the clickable area is large. The checkbox itself is 13 x 13 px (the same as every other checkbox on the page). |
| Console errors | Pass | None in any run (script errors and `console.error` were recorded). |

## Bugs found
None blocking. Small notes:
1. The port 8000 server that was already running is out of date (no `/well-protected`, so the card would show "Could not load the well protected areas." there). Steps: `GET http://127.0.0.1:8000/well-protected`. Expected 200 with 77 features. Actual 404. Cause: it is process 6952, started 26 Nov 13:33, before the feature. Not an app bug; restart it before the next manual check. Small.
2. Unknown country code gives an empty answer, not 404: `GET /well-protected?iso3=ZZZ` returns 200 with 0 features (also `iso3=<b>x</b>`, `types=GFW`, `types=ISRA`). The project rule says unknown ids give 404. The page handles it ("No well protected important areas for this country."), and `/gaps` follows the same pattern per the route comment, so I treat it as a design choice to confirm. Small.
3. Wording: ISRA and GFW rows say "no data yet" rather than "not available". Small (the data sources card says "NOT AVAILABLE YET").

Known issues from `docs/status.md`: the Russia zoom-out issue was not part of this card and was not re-checked here.

## Status file
| Requirement id | Before | After | Why (what I saw) |
|---|---|---|---|
| `w4-well-protected` | false | **true** | Seen working in the running app with real mouse and keyboard events: 77 areas (EBSA 3, IMMA 10, KBA 64) equal to the API; 1,567 MPAtlas zones shaded by level with 6 legend rows; MPAtlas citation and `noopener noreferrer` link; IMMA citation; country filter, error and text edge cases pass. `note` rewritten with the check and the date. |
| all other ids | unchanged | unchanged | Not part of this task; I did not touch them. `w2-country-stats` and `w3-highlight` stay `false` (GFW). |

The file is valid JSON, same layout, no byte order mark. `updated` and the other fields were not changed.

## Not checked
- The deployed site (Edge blocks it here). The 26 Nov report showed the deployed frontend files equal the local ones; I did not repeat that comparison for the files added later.
- Touch use, a screen reader, and measured contrast (the colours were read in screenshots only; the 9.2:1 figure in the code comment was not re-measured).
- Edge only (headless). Chrome, Firefox and Safari were not tried.
- The raw MPAtlas data: I did not rebuild or re-derive the 77 areas (building is a slow script I must not run); I compared page, API and built files only.
- A live 503 from the real server and the chat AI agent (the chat was not used for this feature).

## Handoff
- Developer: no blocking bugs. Optional: decide on notes 2 and 3 above.
- Code Reviewer: ready to review. Items to look at: the `rel="noopener noreferrer"` link (done), text inserted with `textContent` (seen working), the IMMA-derived data in `/well-protected` and the legend citations (decision 15 / data-licensing), and that `docs/testing` was added by the Tester.
- The user: restart the server on port 8000 before checking by hand.
