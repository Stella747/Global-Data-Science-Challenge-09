# Manual test report: week 4 extras (26 Nov 2026)

Tester run. No production code was changed. Nothing was committed or pushed.

## How it was checked
- Local app: `uvicorn backend.api.main:app --port 8012` with `CHAT_AGENT_ENABLED=false` (rule-based chat), week 4 data.
- Browser: headless Microsoft Edge driven through the DevTools protocol, with **real mouse events including the
  Ctrl modifier** (`Input.dispatchMouseEvent`), plus a temporary page `frontend/zz_tester_a.html` (deleted) that
  exposed the state and map modules.
- Deployed app (http://hk-core-participant-228395384.eu-west-3.elb.amazonaws.com): API calls with curl, read only.
  **Edge refuses to open the deployed address here (`net::ERR_BLOCKED_BY_CLIENT`, probably a browser policy),
  so the deployed page could not be driven.** Instead I downloaded all 34 frontend files from the deployed app and
  compared them with the local ones: all 34 are identical (ignoring line endings). So the page code that runs
  there is the same code I tested locally; this is evidence, not a browser run on the deployed site.
- Headless Edge cannot show a real clipboard permission prompt, so the Copy button could not be fully checked.

## Summary
| Feature | Pass | Fail | Not checked |
|---|---|---|---|
| 1 Select several countries | 7 | 1 | 0 |
| 2 Zoom to an MPA or seascape from chat | 6 | 0 | 1 |
| 3 Overlap view, important-area types | 8 | 0 | 0 |
| 4 Overlap view, categories | 5 | 0 | 0 |
| 5 Shareable link | 8 | 1 | 1 |
| 6 Glossary | 6 | 0 | 0 |

Two bugs found (one blocks, one annoying), plus small notes.

## Bugs found

### BUG 1 (blocks feature 1 on the map): Ctrl-click / Cmd-click on a country does nothing
- Owner: Frontend, `frontend/js/regions.js`, function `installClickThrough` (about lines 246 to 257).
- Steps: open the page (default filters). Ctrl-click Brazil, then Ctrl-click Argentina (or click Brazil, then Ctrl-click Argentina).
- Expected: both countries are selected (`countries` = BRA, ARG), the Compare card shows combined figures.
- Actual: only the last country is selected as a plain selection (`country` = ARG, `countries` = []).
- Cause (seen, not guessed): a click on the map first hits the regions `<canvas>` (Ctrl pressed: `ctrlKey: true`).
  `installClickThrough` then re-sends a new `MouseEvent("click", ...)` to the country path underneath, but copies only
  coordinates and button, **not `ctrlKey`, `metaKey`, `shiftKey`, `altKey`**. A capture listener on `document` recorded
  for every click: `{ctrl:true, target CANVAS}` then `{ctrl:false, target path.leaflet-interactive}`. `boundaries.js`
  reads `ctrlKey || metaKey` from that second event, so it always takes the plain-click branch.
  Same result with all datasets unticked (the canvas is still there), so it is not about drawn regions.
- Same bug on the deployed app: its `regions.js` is byte-identical to local, and has no `ctrlKey` in it.
- Workaround for users today: the "Add a country to compare" box in the Compare card works (tested).
- Suggested fix for the owner: pass `ctrlKey`, `metaKey`, `shiftKey`, `altKey` from the original event into the new `MouseEvent`.
  Add a test that the re-sent click keeps the modifiers.

### BUG 2 (annoying, feature 5): a link with a country (`c=`) loses its own map position (`v=`)
- Owner: Frontend, `frontend/js/shareLink.js` (`applyLinkState`) with `frontend/js/nationalView.js`.
- Steps: open `/#v=-17.8,178,6&c=FJI` (also with ds, cat, q, gaps in any mix).
- Expected (stated in the code comment and the task): the sender's view opens, here centre -17.8, 178 at zoom 6.
- Actual: the map opens on the national fit for Fiji: centre -17.59, 176.38, zoom 5, and the address bar is rewritten to
  `#v=-17.5939,176.3824,5&c=FJI`. The link's own `v` is lost every time `c` is present (7 of 7 variants tried). Without `c`
  (`v` with `q`, `gaps`, `ds`) the view is correct: -17.8, 178, 6.
- Likely cause (a guess, not confirmed): `finish()` sets the view after the `nationalview` event, but the animated
  `fitBounds` from the national view is still running or runs again, so it wins.
- Effect: a link to a zoomed-in area of a country (for example one island) opens on the whole country.

### Small notes (not bugs against the criteria)
- A multi-country selection is not in the share link: only `c=` (the last country) is written, so a shared link reopens with one country.
  The card text says "selected country", so this is as written, but a user may expect all of them.
- Glossary search: clearing the search box leaves the groups that the search had opened still open (4 open after clearing). Cosmetic.
- "Zoom to Vatu-i-Ra in Fiji": the zoom is capped at 8 (`FIT_OPTIONS.maxZoom` in `commands.js`), the KBA is about 200 m wide, so it shows as a tiny dot in a 4 degree wide view. The command is correct; the view is less useful for tiny places.
- `frontend/js/upload.js` line 29 still uses `innerHTML`, with a fixed string and a number (not user text). Not a new card, not a finding for this report.

## Feature 1: select several countries at once
| Acceptance point | Result | Evidence |
|---|---|---|
| Ctrl/Cmd-click on the map adds and removes countries | **FAIL** | Bug 1. Real Ctrl-click (modifier 2) on Brazil then Argentina and then Bolivia gave `country` = last one, `countries` = [] each time. |
| Compare card `#compare-panel` adds by name, Remove buttons, Clear selection | PASS | Added Samoa to [ARG,FJI,TON] (status "Added Samoa", 4 selected); Remove Peru then another worked; "Clear selection" gave `countries` [] and `country` null. |
| `toggleCountry` / `setSelection` build the selection (state level) | PASS | `setSelection(['BRA','ARG','PER'])` gave `countries` [BRA,ARG,PER], `country` PER. `toggleCountry('fji')`, `('TON')` appended to the list; `'xx'` and `'<b>'` were ignored. 30 codes were cut to 25. |
| Combined figures come from `GET /api/report?format=json&gaps=false` | PASS | The page requested `/api/report?countries=BRA,ARG,PER&format=json&gaps=false`. Card showed Protected 20.85%, Highly or fully 2.21%, Important protected 16.36%, Unprotected important 2,665,641 km2, EEZ 5,619,962 km2. Same numbers by curl; the country EEZs add up to the total (3,677,581.1 + 1,071,607.2 + 870,773.6 = 5,619,961.9). Table has one row per country. Banner, IMMA note and "Week 4 data." appear. |
| National view highlights all selected countries and frames them | PASS | Highlight (orange styles) on land and EEZ of BRA 3 layers, ARG 2, PER 3, none on COL. Map moved to centre -31, -55 at zoom 3. After a plain click on Bolivia: 0 leftover highlights. |
| Reports panel "Use selected country" takes the whole selection | PASS | With BRA,ARG,PER selected the Reports list showed Brazil, Argentina, Peru; status "Added Peru. 3 chosen." (With nothing selected: "No country is selected on the map.") |
| A plain click ends the selection | PASS | With 3 countries selected, a real plain click on Bolivia gave `country` BOL, `countries` [], highlights cleared, card text "Add one more country to compare." |
| A search (country search box) ends the selection | PASS | Typed "Fiji" in `#country-search-input`: `countries` [], `country` FJI. |
| Odd or empty input in the Compare box | PASS | `<b>x</b>`: message "No country matches "<b>x</b>"." and 0 `<b>` elements in the panel (shown as text). "Zzzz": no match message. Empty: "Type a country name first." |

## Feature 2: zoom to a specific MPA or seascape from the chat
Checked by typing into the real chat box (`#chat-input`, form submit) on a freshly loaded page, so the commands ran through `window.executeMapCommand`. Local rule-based chat. The deployed chat (POST `/api/chat`) returned the same replies and commands (engine "rules").
| Acceptance point | Result | Evidence |
|---|---|---|
| "Zoom to the Great Barrier Reef" | PASS | Reply "Zoomed to Great Barrier Reef (MPA) and showing only that region". Filters: datasets [MPA], nameQuery "Great Barrier Reef". Bounds [142.53,-24.50,153.53,-10.68]; the map view (136.4 to 159.6 E, -25.3 to -9.8 N, zoom 6) contains it. |
| "go to the Sargasso Sea" | PASS | EBSA, nameQuery "Sargasso Sea"; bounds [-76.31,22.12,-43.61,38.54]; view -83.1 to -36.7 E, 15.8 to 43.6 N, zoom 5 contains it. |
| "zoom to Vatu-i-Ra in Fiji" | PASS | KBA "Vatu-i-Ra", bounds around 178.466, -17.317; view centred 178.466, -17.316 at zoom 8 (capped, see notes). |
| "show me the Phoenix Islands Protected Area" | PASS | MPA, bounds [-175.83,-6.48,-169.71,-0.98]; view -178.6 to -167.0 E, -7.8 to 0.3 N, zoom 7 contains it. |
| "zoom to Fiji" still zooms to the country | PASS | Command `{"action":"zoomTo","country":"FJI"}`; filters unchanged; view centred -17.8, 178.0, zoom 8; reply "Zoomed to Fiji." |
| Unknown name gives a clear message | PASS | "zoom to Atlantis Nowhere Reef": reply "I could not find a country or a region named 'atlantis nowhere reef'. Try the full name, for example "Zoom to the Great Barrier Reef" or "Zoom to Fiji"."; no commands; map stayed at world view (20, 0, zoom 2). |
| The chat panel runs the commands through `window.executeMapCommand` | PASS | Seen in `chatPanel.js` `runCommands` and by the map moving after each message. |
| Real Bedrock/agent replies (not rules) | NOT CHECKED | Local run had the agent off; the deployed chat answered with engine "rules" for all six messages. |

## Feature 3: overlap view "Where the ticked important-area types overlap"
| Acceptance point | Result | Evidence |
|---|---|---|
| Card `#overlap-panel` has three radio choices with labels, keyboard reachable | PASS | Radios `overlap-off` (checked), `overlap-types`, `overlap-categories`, each with a `<label for>`, inside a `<fieldset>` with legend "Show"; none disabled, no tabindex. A real `.click()` on the types radio set `overlap` = types; "Off" set it back. |
| Only from zoom 4; below that the card says to zoom in | PASS | Zoom 2: "Zoom in to see overlaps (zoom 4 or closer; now 2)." and no `/overlaps` request. Zoom 3: same text. Zoom 4 (Europe): "1 overlap in this view." API: zoom 2 gives 422 "Zoom in to see overlaps (zoom 4 or closer)". |
| `GET /overlaps` used with the right groups | PASS | `/overlaps?groups=EBSA;IMMA&bbox=...&zoom=4&min=2`; with EBSA+IMMA+KBA ticked: `groups=EBSA;IMMA;KBA&min=2`, result "4 overlaps in this view (largest areas only)". With a country selected the request adds `&iso3=AUS`. |
| Fewer than two important datasets ticked gives a message | PASS | EBSA only: "Tick at least two important-area datasets (EBSA, IMMA, KBA, ISRA)." and 0 overlap shapes. |
| Other layers hidden while on | PASS | While on: 0 region shapes in the overlay pane, no regions requests, legend lost the MPA, OECM, EBSA and IMMA rows (kept Country borders and EEZ). Back to Off: the four dataset rows returned and 0 overlap shapes. |
| Legend shows "Overlap of N groups" | PASS | EBSA+IMMA: "Overlap of 2 groups". EBSA+IMMA+KBA: "Overlap of 2 groups" and "Overlap of 3 groups". |
| IMMA and KBA citations shown when those datasets are used | PASS | IMMA used: IUCN-IMMA citation in the legend. KBA used: BirdLife International (2026) KBA citation added. EBSA only: neither. |
| Tooltip text and no HTML injection | PASS | Tooltip read "EBSA and IMMA overlap: about 2,773,637.4 km2"; built from DOM nodes (code read, `textContent`). |
| Status text is in an aria-live region | PASS | `<p role="status" aria-live="polite">` in the card. |

## Feature 4: overlap view "Only where the ticked categories overlap"
| Acceptance point | Result | Evidence |
|---|---|---|
| Protected (MPA, OECM, MPATLAS) vs important (EBSA, IMMA, KBA, ISRA) | PASS | Great Barrier Reef zoom 5 with default datasets: request `groups=MPA,OECM;EBSA,IMMA` gave "1 overlap in this view." and 1 drawn shape. With MPA, KBA, IMMA ticked: `groups=MPA;IMMA,KBA`. API by curl returned a feature `groups ["MPA+OECM+MPATLAS","EBSA+IMMA+KBA"]`. |
| Needs both categories ticked | PASS | Only "Already protected" or only "Should be protected" ticked: "Tick both "Already protected" and "Should be protected" (pressure has no data yet)." and nothing drawn. |
| Needs at least one dataset in each category | PASS | Only EBSA and IMMA ticked, or only MPA and OECM ticked: "Tick at least one protected and one important-area dataset." |
| Zoom 4 rule | PASS | Zoom 3: "Zoom in to see overlaps (zoom 4 or closer; now 3)." |
| Legend | PASS | "Overlap of 2 groups" plus IMMA and KBA citations when those datasets were ticked. |

(One group alone gives 422 "groups must be 2 to 4 groups separated by ';'" from the API; the page never sends that.)

## Feature 5: shareable link
Local page, fresh load per link, state read from `window.__filterState` and the map.
| Acceptance point | Result | Evidence |
|---|---|---|
| `#v=lat,lng,zoom` restores the map position | PASS | `#v=-17.8,178,6&q=reef`: map at -17.8, 178, zoom 6. `#v=0,0,3&ds=WDPA`: 0, 0, zoom 3. |
| `ds`, `cat`, `q`, `gaps`, `gt` restore the filters | PASS | `ds=EBSA,IMMA&cat=important_area&q=reef&gaps=1&gt=EBSA` gave exactly those filter values. `ds=all` gave `datasets` []. Case-insensitive ids (`ds=wdpa,ebsa,mpa` gave MPA, OECM, EBSA). |
| `c=ISO3` restores the country | PASS (country) / **FAIL (view)** | `c=fji` gave `country` FJI (upper-cased). But the position in the same link is lost, see Bug 2. |
| Opening the link reproduces the view | **FAIL** | Works for every link without `c`; with `c` the map opens on the national fit (zoom 5) not the shared view (zoom 6). Bug 2. |
| Malformed values ignored | PASS | Ignored, defaults kept (view 20, 0, zoom 2): `v=abc`, `v=95,0,3`, `v=10,20,99`, `v=10,20,3.5`, `v=10,20`, `v=%E0%A4%A`, `ds=foo,bar`, `c=FJ1`, `gaps=2&gt=XXX`, a 150-character `q`, `#%%%%&&&===&`, `<script>` in ds/cat/c. Valid parts next to a bad part still applied (`v=abc&ds=EBSA` gave ds EBSA). Longitude 540 wrapped to -180. |
| Old `ds=WDPA` becomes MPA and OECM | PASS | `ds=WDPA` gave `datasets` [MPA, OECM]; the address bar was rewritten to `ds=MPA,OECM`. |
| `<b>x</b>` in `q` is kept as text | PASS | State `nameQuery` "<b>x</b>"; address bar shows it percent-encoded; no markup created (card code uses `textContent`). |
| Address bar follows the view without extra history entries | PASS | After two map moves `history.length` stayed the same and the hash became `#v=14.0000,14.0000,6&q=reef&gaps=1`. |
| Card `#share-panel`: labelled read-only link box showing the current address | PASS | Label "Link to this view", `readOnly` true, value equals the page address. |
| Copy button confirms with a status message | NOT CHECKED | Headless Edge has no clipboard: status read "Could not copy. Select the link and copy it yourself." (the fallback message, in an aria-live region). The success message "Link copied." was not seen. |

## Feature 6: glossary
| Acceptance point | Result | Evidence |
|---|---|---|
| `GET /glossary` serves groups of terms | PASS | 200, 12,420 bytes, 9 groups (Datasets 7, Region types 3, Filter categories 3, Statistics 11, MPAtlas protection levels 6, MPAtlas establishment stages 5, WDPA site types 2, WDPA status 5, IUCN management categories 10), 52 terms. Same on the deployed app (200, 12,420 bytes). |
| `#glossary-panel` shows the terms in collapsible groups, closed at first | PASS | 9 `<details>` with "Name (count)" summaries; summary is focusable. |
| Search box filters; labelled | PASS | Label "Search the glossary" linked to `#glossary-search` (type search). "kba": "4 terms match." and 4 groups kept, others hidden, matching groups opened; "highly protected": 7 matches; "ISRA": 4. Typed text sent with real key input also worked ("protected": 35 terms). |
| No match, empty and odd text | PASS | `zzzzqq` and `<b>x</b>`: "No terms match." and 0 `<b>` elements. 600 characters: "No terms match.". Blank spaces: everything shown. Clearing restores all terms (see note about groups left open). |
| Status in an aria-live region | PASS | `<p role="status" aria-live="polite">`. |

## Other API checks (local and deployed)
| Check | Result |
|---|---|
| `/api/report?countries=FJI,TON&format=json&gaps=false` | 200 on both |
| `/api/report` with an unknown code or an empty list | 422 (local) |
| `/overlaps` zoom 4, small view | 200 on both; zoom 2 gives 422 on both |
| `/glossary` | 200 on both |

## Accessibility basics (new cards: compare, overlaps, share, glossary)
Checked by script on the rendered page: every input has a label (`for` or `aria-label`); every button has text or `aria-label` (the Remove buttons are named "Remove <country>"); no positive `tabindex`; each card has a heading and is named with `aria-labelledby` or `aria-label`; each has one `role="status"` / `aria-live` region; no `onclick` attributes; the new modules insert text with `textContent` only (grep: no `innerHTML` in the four modules; the only `innerHTML` in `frontend/js` is the fixed string in `upload.js`). Focus styles exist in `styles.css` for the new controls.
**Not checked** (needs a person with assistive technology): screen reader output order, actual spoken announcements, contrast ratios of the new text, keyboard-only walk through the page in a real browser (I checked that controls are focusable and not disabled, not the full Tab order), 360 px layout, reduced motion. The Ctrl-click path is mouse only; the card box offers the keyboard way to do the same thing, which works.

## Not checked
- The deployed page in a browser (Edge blocks it here). Evidence instead: the deployed frontend files are identical to local, the deployed API answers as local.
- Copy-to-clipboard success message (headless Edge).
- Cmd-click on a Mac (only Ctrl was sent; the code path is the same `ctrlKey || metaKey`, and Bug 1 strips both).
- Chat with the AI agent switched on.
- Kiribati and Russia date-line shapes in the overlap view and in a multi-country selection (not tried). The known Russia zoom-out issue in `docs/status.md` was not retested.

## Cleanup
Server on port 8012 stopped (no listener). Headless Edge test processes stopped. `frontend/zz_tester_a.html` and the temp folder `%TEMP%\zt` deleted; `git status` shows only `docs/status.md` modified (it was already modified before I started and I did not touch it). This report is the only file I added.

## Handoff
Back to the Frontend developer: Bug 1 (modifier keys lost in the click-through, blocks the Ctrl-click on the map) and Bug 2 (a link with `c=` loses its `v=`). Then QA should add tests for both. No status file (`frontend/requirements-status.json`) change was made by this run.

## Retest after fixes (26 Nov)

Local server only (`CHAT_AGENT_ENABLED=false`, port 8012), headless Edge through the DevTools protocol, real mouse events
(`Input.dispatchMouseEvent`, `modifiers=2` for Ctrl), a temporary page `frontend/zz_tester_a.html` (deleted). Each link test
used a fresh page load. No production code was changed.

| # | Check | Result |
|---|---|---|
| 1 | Bug 1: Ctrl-click country selection | **PASS** |
| 2 | Bug 2: link with `c=` keeps its own `v=` view | **FAIL (not fixed)** |
| 3 | Glossary: clearing the search closes groups the search opened | **PASS** for the main case; **FAIL (small)** for one edge case |
| 4 | Regression: overlap view at zoom 5, chat "Zoom to the Great Barrier Reef" | **PASS** |

### 1. Bug 1 (Ctrl-click): PASS
- Real Ctrl-click on Brazil, then Argentina, then Peru: after each click `countries` was [] (country BRA), then [BRA, ARG], then [BRA, ARG, PER] (country PER).
- Compare card ("Figures for 3 countries loaded."): Countries 3, Protected 20.85%, Highly or fully protected 2.21%, Important areas protected 16.36%, Unprotected important area 2,665,641 km2, Total EEZ area 5,619,962 km2. Same numbers as the first run.
- National view: 3 country outlines and 5 EEZ outlines in the highlight style (`#e67e22` weight 3 on land, `#d35400` weight 3 on EEZ; the other 174 and 277 shapes kept the normal style). The map moved to centre -31.0, -55.4 at zoom 3. (5 EEZ shapes for 3 countries: some countries have more than one EEZ piece; I did not check which five.)
- Ctrl-click on Argentina again: `countries` [BRA, PER], Argentina gone.
- Plain click on Bolivia: `country` BOL, `countries` [].
- Plain click on Brazil on a fresh page: `country` BRA, `countries` [] (plain click still selects).
- Click-through for regions: with only EBSA ticked, a plain click inside "Equatorial Productivity Zone" filled `#selected-region` with its details (Dataset EBSA, Category important_area, Area 2,714,276.439 km2). So normal clicks still reach the region, and country clicks still pass through the canvas.
- Not checked: Cmd-click (Mac), Shift/Alt keys alone (the fix copies them; I only sent Ctrl).

### 2. Bug 2 (link with a country loses its view): FAIL, the fix does not work
Final map state, 8 s or more after load, per link (expected = the link's own `v`):
| Link | Expected centre, zoom | Got centre, zoom | Country | Address bar |
|---|---|---|---|---|
| `#v=-17.8,178,6&c=FJI` | -17.8, 178, 6 | -17.59, 176.38, 6 | FJI | `#v=-17.5939,176.3824,6&c=FJI` |
| `#v=-17.8,178,6&c=FJI&ds=EBSA,IMMA` | -17.8, 178, 6 | -17.59, 176.38, 6 | FJI | view overwritten |
| `#v=-17.8,178,7&c=FJI&q=reef` | -17.8, 178, 7 | -17.59, 176.38, **6** | FJI | view overwritten |
| `#v=-8.5,-175,5&c=KIR&gaps=1&ds=MPA` | -8.5, -175, 5 | -3.03, -154.94, 5 | KIR | view overwritten |
| `#v=-25,134,4&c=AUS&q=barrier&gaps=1` | -25, 134, 4 | -29.84, 136.21, 4 | AUS | view overwritten |
| `#v=-17.8,178,6&q=reef` (no `c`) | -17.8, 178, 6 | -17.8, 178, 6 | none | `#v=-17.8000,178.0000,6&q=reef` (PASS) |

The country, `ds`, `q` and `gaps` parts of every link were applied; only the position is wrong when `c=` is present. Links without `c=` still work.

Timeline I recorded for `#v=-17.8,178,6&c=FJI` (ms after load, from a script injected before the page started):
- 1301: `nationalview` event fires; at that moment `map._animatingZoom` is **false**, so the new code takes the "apply now" branch.
- 1301 to 1351: the link's view is applied (centre -17.8, 178, zoom 6). So the fix does apply it.
- 1396: `_animatingZoom` becomes true again: the national view's animated fit to Fiji starts **after** the event and ends at 1670 on -17.59, 176.38, zoom 6. Nothing applies the link's view again, so the national fit wins.
- Cause (read from this timeline, not confirmed in code): the animated fit begins after `nationalview` is dispatched, so checking `_animatingZoom` inside `finish()` is too early. Suggestion for the Frontend owner: apply the link's view on the first `moveend` or `zoomend` after the event (or after a short delay), or have the national view skip its fit when a link view is waiting.

### 3. Glossary: PASS (main case), small FAIL (edge case)
- Start: 9 groups, 0 open. Typed "kba": 4 groups open (Datasets 1 of 7, Region types 1 of 3, Filter categories 1 of 3, Statistics 1 of 11). Cleared: 0 open. PASS.
- Group opened by hand that also matches the search (Datasets, "kba", then clear): Datasets stays open. PASS.
- Group opened by hand that does **not** match the search (IUCN management categories, "kba", then clear): it is closed while searching and stays closed after clearing (open groups after clear: none). Cause: `glossary.js` line 84 sets `open = groupShown > 0` for every group while searching. The fix text says groups opened by hand stay open, so this case is not met. Severity: small (cosmetic); the group is hidden during the search anyway and the user has to reopen it.

### 4. Regression: PASS
- Overlap view, types mode, EBSA and IMMA ticked, view at [-18, 147] zoom 5: `overlap` = types, 1 shape drawn in the overlap pane (earlier the status text read "1 overlap in this view."). One of my own checks used the wrong pane class name first (`leaflet-overlap-pane`, not `...overlapPane-pane`); that was a tester mistake, not an app fault.
- Typed "Zoom to the Great Barrier Reef" into the chat: datasets [MPA], `nameQuery` "Great Barrier Reef", map view 136.2 to 159.9 E, -26.5 to -8.5 N at zoom 6, which contains the bounds [142.53, -24.50, 153.53, -10.68]. PASS.

### Full test suite
`python -m pytest -q -p no:cacheprovider` (WindowsApps python, PYTHONPATH to the venv): **715 passed, 5 failed, 8 skipped** in 116.55 s.
The 5 failures are exactly the known route-registration ones: `test_chat_api::test_route_is_post_only_and_registered`, `test_glossary::test_route_is_registered`, `test_regions_coverage_route::test_the_endpoint_sends_the_same_bytes_fastapi_would_and_is_the_registered_route`, `test_reports_route::test_route_is_get_only_and_registered_once`, `test_sources_route::test_graded_routes_still_registered` (the last one shows the app's routes as only docs and openapi, so it looks like a test-environment issue, not caused by the fixes). No new failures.

### Retest cleanup
`frontend/zz_tester_a.html`, all `%TEMP%\zt*` files and the `ztq*` Edge profile folders deleted (0 left, checked). No Edge test processes left. Server on port 8012 stopped (no listener). `git status` shows only the developer's changes (`glossary.js`, `regions.js`, `shareLink.js`, `test_compare_frontend_contract.py`, `docs/status.md`) plus this report.

### Handoff (retest)
Back to the Frontend developer: Bug 2 is still open (fix timing, see check 2); the glossary edge case is optional. Bug 1 can be closed. QA should add a test for the `c=` + `v=` link once the fix works. No status file change was made.

## Second retest (26 Nov)

Local server only (`CHAT_AGENT_ENABLED=false`, port 8012), headless Edge driven through the DevTools protocol (real mouse
events, `modifiers=2` for Ctrl), a fresh `--user-data-dir` under `%TEMP%` for every run. This time no temporary page was
needed: the driver imported `/js/map.js` and read `window.__filterState` from the page. No production code was changed.

| # | Check | Result |
|---|---|---|
| 1 | Bug 2: link with `c=` keeps its own `v=` view | **PASS** (all 7 links) |
| 1b | A user pan/zoom after the link view is not undone | **PASS** (8 of 8 runs) |
| 2a | Glossary: search "kba", clear: search-opened groups close | **PASS** |
| 2b | Glossary: hand-opened group that does not match is open again after clearing | **PASS** |
| 2c | Glossary: hand-opened matching group stays open | **PASS** |
| 3 | Regression: Ctrl-click Brazil then Argentina; overlap view at zoom 5 | **PASS** |

### 1. Bug 2: PASS
Each link loaded fresh; the map was sampled every 100 ms for 9 s. "Stable from" is the time (ms since navigation start, from
`performance.now()`) of the first sample after which the view never changed again. The polling itself adds some delay, so these
are upper-end values, within about 0.1 to 0.3 s.

| Link | Link's `v` | Final centre, zoom | Country | Other filters | Stable from |
|---|---|---|---|---|---|
| `#v=-17.8,178,6&c=FJI` | -17.8, 178, 6 | -17.78, 178.0, 6 | FJI | none | 3431 ms |
| `#v=-17.8,178,6&c=FJI&ds=EBSA,IMMA` | -17.8, 178, 6 | -17.78, 178.0, 6 | FJI | ds EBSA, IMMA | 2245 ms |
| `#v=-17.8,178,7&c=FJI&q=reef` | -17.8, 178, 7 | -17.8, 178.0, 7 | FJI | q "reef" | 2732 ms and 2426 ms (two runs) |
| `#v=-8.5,-175,5&c=KIR&gaps=1&ds=MPA` | -8.5, -175, 5 | -8.47, -174.99, 5 | KIR | ds MPA, gaps on | 2457 ms |
| `#v=-25,134,4&c=AUS&q=barrier&gaps=1` | -25, 134, 4 | -25.05, 134.03, 4 | AUS | q "barrier", gaps on | 4175 ms |
| `#v=-17.8,178,6&q=reef` (no `c`) | -17.8, 178, 6 | -17.8, 178.0, 6 | none | q "reef" | 1027 ms |
| `#v=-17.8,178,6&c=ZZZ` (unknown country) | -17.8, 178, 6 | -17.8, 178.0, 6 | "ZZZ" kept in state | none | 3460 ms |

- Differences up to 0.05 degrees in the centre are Leaflet snapping to a whole screen pixel at that zoom (one pixel is about 0.02 degrees at zoom 6); I treat them as rounding. Zoom always equals the link's.
- The address bar keeps the link's view, rewritten with 4 decimals (for example `#v=-17.7801,178.0005,6&c=FJI`, `#v=-8.4724,-174.9902,5&ds=MPA&c=KIR&gaps=1`). The first run's Fiji view was -17.59, 176.38, so Bug 2 is fixed.
- Timing: with `c=` the final view is set about 2.2 to 4.2 s after load on this machine (it waits for the country outlines to load, then for the national fit to end). Without `c=` it is about 1 s. The country selection and the view are both right once it settles; before that, a user can see the map frame the country first and then jump to the link's view (not looked at in a screenshot; I only sampled the numbers).
- User pan/zoom after the link view: I dragged the map with real mouse events about 10 s after load, waited 0.8 s, then 3 s more. In all 8 runs (the 7 links above, FJI+q twice) the view after the drag was identical 3 s later (for example Fiji: -15.676, 173.606, zoom 6 both times; KIR: -4.105, -183.779 both times, hash wrapped to 176.2207). Not undone.
- Not checked: a user who pans or zooms during the first 2 to 4 s, before the link's view is applied (the code would then override it; this is by design but I did not test it). The `FIT_WAIT_MS` 1500 ms fallback path (no `moveend`) was not forced.
- Small observation (not a bug against the criteria): `c=ZZZ` is accepted as a country in the filter state (the code only checks three letters), the address bar keeps it, and the map still applies the link's view.

### 2. Glossary: PASS
Real page, `#glossary-search` set by script with an `input` event (plus one run with `Input.insertText`, which also worked).
- Start: 9 groups, 0 open.
- (a) "kba": status "4 terms match.", open groups: dataset, region_type, category, metric. Cleared: 0 open.
- (b) Opened "IUCN management categories" by hand (it has no "kba" match): while searching it closes and the four matching groups open (so only matching groups are open); after clearing: `iucn_category` is open again and nothing else. Matches what the developer described.
- (c) Opened "Datasets" by hand (it matches), searched "kba", cleared: only `dataset` is open.
- Typing "kba" with `Input.insertText` then clearing gave the same result as (a): 4 open during, then only the hand-opened group (`dataset`) after.

### 3. Regression: PASS
- Page at zoom 4 over South America, real Ctrl-click (modifiers 2) on Brazil: `country` BRA, `countries` []. Real Ctrl-click on Argentina: `country` ARG, `countries` [BRA, ARG]. (A single Ctrl-click leaves `countries` empty until the second one; same as the first retest.)
- Overlap view: EBSA and IMMA ticked, view [-18, 147] at zoom 5, "Where the ticked important-area types overlap" selected: status "1 overlap in this view.", zoom 5, the `leaflet-overlap-pane` held 1 shape. (My first attempt read zoom 2 because I set filters and the view at the same moment and the national view reset the map; my test mistake, I waited and repeated.)

### Full test suite
`python -m pytest -q -p no:cacheprovider` (WindowsApps python, PYTHONPATH to the venv): **715 passed, 5 failed, 8 skipped** in 95.29 s.
The 5 failures are the same known route-registration ones: `test_chat_api::test_route_is_post_only_and_registered`, `test_glossary::test_route_is_registered`, `test_regions_coverage_route::test_the_endpoint_sends_the_same_bytes_fastapi_would_and_is_the_registered_route`, `test_reports_route::test_route_is_get_only_and_registered_once`, `test_sources_route::test_graded_routes_still_registered`. Nothing new.

### Second retest cleanup
Driver script `%TEMP%\zt_drv.py` and the `ztq*` Edge profile folders deleted (0 `zt*` items left in `%TEMP%`); no `frontend/zz_tester_*` files exist (0). The server on port 8012 was stopped (only TIME_WAIT entries remain, no listener). `git status` shows only the developer's changes (`test_compare_frontend_contract.py`, `docs/status.md`, `glossary.js`, `regions.js`, `shareLink.js`) and this report.

### Handoff (second retest)
Bug 1, Bug 2 and the glossary edge case are fixed in what I saw. No blocking bugs open. On to the Code Reviewer. No status file (`frontend/requirements-status.json`) change was made by this run. QA may add a test for the `c=` + `v=` link order.
