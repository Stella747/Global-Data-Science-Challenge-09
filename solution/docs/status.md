# Status

<!-- next-up:start -->
## Next up (26 Nov 2026, order approved by the user; item 1 done the same day)
Source: `python scripts/open_work.py` reading `frontend/requirements-status.json` (the only tracker). Published requirements 31, done 29, open 2: 0 buildable, 2 blocked. Week 4 is complete: `w4-well-protected` passed the Tester on 26 Nov (`docs/testing/milestone-2026-11-21.md`). Week 5 (28 Nov) and week 6 (5 Dec) are not published yet.

1. **28 Nov, week 5**: business-analyst fetches the brief the day it publishes and adds it to the JSON as open items. ISRA data is due the same day: data-engineer adds the loader and runs a dry-run build. Next agents: business-analyst, then data-engineer.
2. **Blocked, last**: **w2-country-stats** and **w3-highlight** wait for GFW pressure data (due 5 Dec). Nothing to build before then except the "not available" state that exists.

Not covered by the script: the deployed site needs the week 4 data with KBA (week 4 evaluation scored 6.1 against 50.7 for week 3, cause not confirmed) and a release checklist from the devops agent; the 512 MB task limit (ask the organizers for 1 or 2 GB); the KBA licence (decision 18); one full run of the squad flow on real work (the tester agent has now run once, on `w4-well-protected`); the test hook has not been seen to fire. From the tester, minor: `/well-protected?iso3=ZZZ` returns 200 with 0 features where the project rule says 404 for unknown ids; the ISRA and GFW filter rows say "no data yet" while the data sources card says "Not available yet". A server started on 26 Nov 13:33 still holds port 8000 with old code (404 on `/well-protected`): restart it before checking by hand.
<!-- next-up:end -->

Older sections below can be out of date. The newest dated entries are at the end of this file. The business-analyst refreshes only the block above ("what's next" mode, `.kiro/agents/business-analyst.md`).

Update this file at the end of every shift, in the same commit as your work.
Last updated: 20 Nov 2026 (the Reports entries only; the rest of this file was last
brought up to date on 19 Nov 2026 and does not yet cover the chat, insights or
data-ingestion branches).

## Where the code is
Everything so far lives on the local branch `integration`, which contains all
other branches. **Nothing has been pushed yet** (update this line when it is).
Everything is committed except `data/processed/country_stats.json` (built locally;
see "Blocked or waiting"), `data/processed/manifest.json` (a local build record) and
the unbuilt `requirements-sync-agent` spec.

## Done
- Map visibility 1 and 2 (spec `map-visibility`, tasks 1 to 5): large centered map,
  countries and EEZ layers. Checked in a browser before the data pipeline existed.
- Foundation: `.gitignore`, `docs/setup.md`, `scripts/smoke_check.py` (passes),
  `app.js` split into modules under `frontend/js/`, `docs/data.md`, `docs/contracts.md`.
- Shared data: S3 bucket `sharkydefense-data-891377155936-eu-west-3` holds
  `Datasets.zip` and two processed files (sizes checked). IMMA is deliberately not there.
- Loaders tested on real data: WDPA (Nov2026 release), EBSA (zips read in place),
  IMMA, MPAtlas. KBA loader exists but is untested (no data yet). ISRA and GFW: no loader.
- Data pipeline phase 1: `scripts/build_data.py` built and run. Weekly snapshots
  for weeks 1 to 3, `ground_truth.json`, `manifest.json`. The API serves real data
  (`/health` ready, 196 countries, total 18,653 records, 93 invalid geometries).
- Per-country stats: `scripts/build_stats.py`, `backend/config/metrics.json`,
  `/stats/country/{iso3}` and `/stats/countries`. Full run done (546 EEZ pieces,
  153 sovereigns, 0 errors, about 8 minutes) and the API checked. Details in
  `docs/contracts.md`, section 3b.
- Docker image fix: `COPY data/processed`, a root `.dockerignore`, and the graded-endpoint data committed. Verified by simulating the image contents, not by a real build.

- Browser check with real data (18 Nov): layout, tiles, country and EEZ layers, protected areas and click details all work. The only console messages are Edge Tracking Prevention notices about third-party storage (unpkg, tile servers), not app errors. Panel counts and request sizes were not recorded.
- Spec `country-interaction-and-filters`, tasks 1.1 to 7.1 done: shared filter state,
  `/regions` filters (datasets, iso3 with territory expansion, category, q) with
  equal-share sampling and `matched`, `/stats/definitions`, country list, clickable
  country and EEZ layers, national view, country search, country stats panel,
  dataset, category and name filters, and `window.executeMapCommand` for chat.
  Each task was checked in headless Edge against the real backend.
- Manual check, spec task 8.1 (19 Nov, by the user in Edge): all 11 items pass. Zoom
  by buttons, wheel and keyboard; pan by drag and arrow keys; zoom and pan inside a
  national view (Brazil); clicking a region shows its details; clicking a country or
  its water selects it; clicking a region inside a selected country keeps the
  selection; the sidebar fits. `scripts/smoke_check.py` passes. Console shows only
  Edge Tracking Prevention notices and the expected 503s of the week probe (see
  Known issues).

- Spec task 2.6: `GET /releases` lists the weekly snapshots; the map picks the newest
  week from it, so the console no longer shows the week-probe 503s.
- Spec task 11.1: `docs/contracts.md` brought up to date (filter state, map commands,
  the `/regions` parameters, `/releases`, `/stats/definitions` and the frontend modules
  are IMPLEMENTED; spec decisions A to E recorded as item 16).

- Data sources card (20 Nov, branch `data-sources-card`): new module
  `frontend/js/dataSources.js`, section `#data-sources` in `index.html`, one import and
  one call in `app.js`, a CSS block at the end of `styles.css`. It lists WDPA, MPAtlas,
  EBSA, IMMA, KBA, ISRA and GFW with the counts from `GET /stats/summary` (WDPA 17,514
  polygons and 480 points, EBSA 336, IMMA 323) as green "N regions" badges (WDPA 17,994).
  Datasets the summary does not cover (MPAtlas, KBA, ISRA, GFW) get a red "not available"
  badge when `GET /regions` reports `matched` 0 for them, and the planned release date
  for KBA, ISRA and GFW. If that request fails the badge stays grey ("not in the
  summary"). Checked: the badges and detail lines read back from the rendered DOM, and
  one screenshot in headless Edge (green and red badges as intended). Not checked: the
  error state ("Data sources not available." is in the code, never seen on screen),
  narrow screens, keyboard and screen reader use, other browsers, the deployed app.
  MPAtlas shows "not available" because it has no rows in the map snapshot, although the
  build manifest says it is loaded. The note under the list is unchanged from the first
  version, and its second sentence now only applies to grey badges.
- Deployed site out of memory (24 Nov, branch `regions-memory`): after the week 4 deploy the site
  answered 503. ECS showed three tasks killed with `OutOfMemoryError` (exit 137); the task has 512 MB
  and `/regions` loaded the whole week 4 snapshot (over 525 MB measured locally; week 3 was 444 MB,
  so the old version was already close, and one task was killed before our deploy). Fix in
  `backend/api/routes/regions.py`: filter and sample a cached attribute table, then read geometry
  for the sampled rows only, in batches. Checked: 9 queries give byte-identical output to the old
  code (weeks 3 and 4, datasets, iso3, q, category, empty, no filter); peak 275 MB after the
  default page request, about 320 MB with `/regions` and `/gaps` both used, 416 MB for
  `limit=5000`; smoke check passes; the page loads with 300 sampled shapes and no JS errors. Not
  checked: memory on the deployed Linux task (numbers above are Windows), concurrent requests.
  Open: ask the organizers for more task memory (1 or 2 GB).
- Map no longer empty at load (24 Nov, branch `kba-loader`, decision by the user): `state.js` starts
  with `datasets` = WDPA, EBSA, IMMA (`INITIAL_DATASETS`). Checked on a temporary page (deleted) in
  headless Edge with the week 4 data: no JS errors, those three boxes ticked, 300 sampled EBSA and
  IMMA shapes, the full WDPA layer painted, legend lists EEZ, WDPA, EBSA, IMMA; unticking all three
  clears the map; one screenshot. The full WDPA layer (16 MB) now downloads on every page load.
- KBA loader and marine filter (23 Nov, branch `kba-loader`): `load_kba` now reads the March
  2026 polygons with names and ISO3, and returns all 16,222. The marine rule (more than 1 km2
  inside an EEZ, in `metrics.json`) is applied only for the stats and gaps, in
  `scripts/build_stats.py` `apply_marine_only` (details in `docs/contracts.md`, decision 18). It
  was first in the loader; moved on 23 Nov because the loader also feeds the graded counts,
  which must match the full official release. Checked: `load_kba()` returns 16,222 rows (8 s);
  `apply_marine_only` keeps 4,679, all KBA, unique ids (78 s), and leaves other datasets alone.
  Local rebuild with KBA (24 Nov, this machine): `build_data.py` (dry run, then real) wrote weeks
  1 to 4; week 4 has 34,875 rows (KBA 16,222); ground truth total 34,875, 93 invalid, 0
  duplicates. `build_stats.py`: the dry run crashed after the overlay (EEZ pieces with no
  `ISO_TER1` are NaN, so territory keys mixed float and str and could not be sorted; fixed by keying
  them "none"); the real run then wrote `country_stats.json` (153 sovereigns, 0 overlay errors,
  4,572 marine KBAs on the simplified snapshot shapes, for example FRA 203 KBA). `build_gaps.py`
  (dry run, then real): 4,862 gap rows, 0 errors, about 10 minutes; EBSA 330 and IMMA 312 gaps,
  the same as on 19 Nov; KBA 4,220 gaps of 4,572 (352 fully protected). Read back from the local
  API after a restart: `/stats/summary` total 34,875, `/releases` latest 4, `/regions` KBA matched
  16,222, `/gaps?types=KBA` matched 4,220, `/stats/country/FRA` week 4. Not uploaded, not deployed.
  `/stats/summary` `sources` still has no `kba` key (`ground_truth.stats_summary` lists fixed keys).
  Week 4 evaluation (23 Nov 23:09) scored 6.1 against 50.7 for week 3. The likely cause is that
  the deployed data has no KBA, so the graded counts miss about 16,000 records; our page changes
  (empty map at load, WDPA not clickable) may also cost points. The evaluator logs are denied to
  the participant role, so this is not confirmed. Not done yet: the rebuild with
  KBA (`build_data.py --dry-run` was started and stopped before it finished), so the API, map,
  stats and gaps do not show KBA yet, locally or deployed. Open: the KBA licence (decision 18).
  Also added `docs/requirements-checklist.md`, a per-week checklist of the official requirements.
- Distinct colours and outline rows in the legend (23 Nov, branch `minor-fixes`, decision by the
  user): WDPA and MPATLAS were both green, EBSA, IMMA and the EEZ all blue. New colours in
  `layerStyles.js` and `boundaries.js` (list and method in `docs/contracts.md`, section 7). The
  smallest difference between any two (CIEDE2000) went from 5.1 (EBSA vs EEZ) to 19.8 (MPATLAS vs
  GFW) among the nine, 17.5 including reserved colours; all keep >= 3:1 against water. The legend
  now lists Country borders and EEZ while their boxes are ticked. Checked on a temporary page
  (deleted) in headless Edge: no JS errors; the nine panel swatches, the EEZ and country map
  strokes and the EBSA map stroke use the new colours; the legend outline rows appear, disappear
  when each box is unticked and come back; one screenshot. Seen in the screenshot: the dark teal
  EEZ lines still look somewhat green next to WDPA on the map, and a disabled (faded) KBA black
  swatch looks grey like the country borders. Not checked: colour-blind simulation, other
  browsers, the deployed app.
- Nothing ticked draws nothing (23 Nov, branch `port-from-wip-map-layers`, decision by the user):
  with no Datasets box ticked the map used to show EBSA and IMMA samples ("nothing checked means
  all"). Now `regions.js` draws only ticked datasets; with none ticked it sends no request and
  says "Tick a dataset to show it on the map". The filter state and the `/regions` API keep
  `datasets: []` = all. Side fix: `filtersPanel.js` and `dataSources.js` now wait on a new
  `whenRegionsSettled()` promise instead of the first `regionsdrawn` event; with nothing drawn at
  start they missed the event and showed no "no data yet" labels and no red badges (seen in the
  first test, fixed, re-tested). Checked on a temporary page (deleted) in headless Edge, local
  week 1 data: at start 0 shapes, 0 map requests, status text shown, "no data yet" on KBA, ISRA,
  GFW, MPATLAS, badges green and red; EBSA tick drew 300, untick drew 0; WDPA tick drew the full
  layer and no sample, untick cleared it. Open: the hint "Nothing checked means all." in the
  Filters card is now true only for Categories. Not checked: chat commands, the deployed app.
- WDPA moved into the Datasets row (23 Nov, branch `port-from-wip-map-layers`): the extra box
  "All WDPA areas (full layer)" under "Map outlines" is gone. The Datasets row "WDPA: protected
  areas and OECMs" now draws the full layer (`frontend/js/wdpaFull.js` follows the filter state),
  and `regions.js` no longer samples WDPA from `/regions` (it sends the ticked datasets without
  WDPA; if only WDPA is ticked it sends nothing). `legend.js` listens to a new `wdpafull` event so
  the legend still lists WDPA. Checked on a temporary page (deleted) in headless Edge: at start no
  WDPA in the `/regions` request, in the breakdown or in the legend; ticking WDPA loaded and drew
  the layer (28,092 painted pixels) and the legend listed WDPA; WDPA plus EBSA requested only EBSA
  and kept the layer; a category filter without "Already protected" hid the layer with the text
  "hidden by category filter" and clearing it brought the layer back; unticking removed it. One
  screenshot. Changes of behaviour to know: WDPA is no longer shown at the start (nothing ticked
  used to include a WDPA sample); the country and name filters do not apply to the full WDPA
  layer (they still apply to the other datasets); "By dataset" no longer lists WDPA. Not checked:
  chat commands that set `datasets`, keyboard and screen reader use, narrow screens, other
  browsers, the deployed app.
- Full WDPA layer (23 Nov, branch `wdpa-full-layer`, built on top of `data-sources-card`): the
  map only drew a sample of WDPA (`/regions` caps at 300; the page asks for 300), so it looked
  sparse next to the old branch, which drew all regions from a file. I compared 300 sampled
  regions with the old file: all 300 found by `region_id`, bounding boxes within 0.05 degrees,
  so the shapes agree and only the amount differs. New: `scripts/build_wdpa_layer.py`
  (`--dry-run`, then real run: 16,977 of 17,309 non-Proposed polygons, 15.8 MB, 29 s; 332
  tiny shapes vanish at 3 decimals; 480 point sites not drawn; Proposed left out via
  `metrics.json`), `backend/api/routes/layers.py` (`GET /layers/wdpa`, registered in
  `main.py`), `frontend/js/wdpaFull.js` (box in "Map outlines") and `id="map-outlines"` in
  `filtersPanel.js`. Checked: the route (200, 15.8 MB, 16,977 unique `region_id`, 503 when the
  file is missing, file restored), and in headless Edge on a temporary page (deleted): ticking
  painted the canvas (28,092 pixels), unticking cleared it, re-ticking painted it again, the
  filter state stayed `[]`; one screenshot. Not checked: keyboard and screen reader use,
  narrow screens, other browsers, mouse performance with the layer on, the deployed app and
  whether the 16 MB file reaches the image (it is not in git yet; commit it or sync it to the
  bucket), page weight on slow connections (no compression). The layer shows week 1 data
  (the only snapshot on this machine).
  Handoff, 23 Nov: the two layer files were uploaded to the shared bucket by the user with the
  profile `gdsc-participant-j`, as new keys `processed/layers/wdpa.geojson` (15,806,093 bytes) and
  `processed/layers/manifest.json` (425 bytes). `aws s3 ls` showed both with those sizes.
  Sizes and SHA256 are in `docs/data.md`. Not checked: a download of the files back from the
  bucket, a real `build.sh` run or `docker build`, and the deployed app. The layer was built from
  the local snapshot, not the bucket's `releases/week1.parquet`.
- Status line and progress bar (23 Nov, branch `data-sources-card`): the old subtitle
  "Reference solution demo (Week 1 baseline)" is replaced by "Status: Week 1-N requirements
  implemented" and a bar filled N of 6, read from `frontend/requirements-status.json` by
  `frontend/js/progress.js` (rules in `docs/contracts.md`). Official requirements were read
  from solution-mcp for 4 Nov, 7 Nov, 14 Nov and 21 Nov; 28 Nov and 5 Dec are not published
  yet, so weeks 5 and 6 are marked `published: false`. The 21 Nov must-have list is identical
  to 14 Nov, so, by the team's choice, the 10 optional extras of the 21 Nov list are week 4's
  requirements (only "click for info" is done; the rest are open). Starting
  flags (proposed by the assistant, to be confirmed by the team): week 1 all done; week 2
  done except "country stats" (pressure level has no data until 5 Dec and the highly/fully
  protected definition is unconfirmed); week 3 all open (gap data not built here, chat and
  export not built). That gives "Week 1 requirements implemented", bar 1 of 6, "Week 2: 1
  of 5 requirements still open". Checked: the real file and temporary variants (weeks 1-2
  done gave "Week 1-2" and 2 of 6; weeks 1-3 done gave "Week 1-3", 3 of 6 and "Week 4: 9 of
  10 requirements still open"; weeks 1-4 done gave "Week 1-4", 4 of 6 and "Week 5:
  requirements not published yet") and a broken file ("Status: not available", no bar), all
  read back from the rendered page, plus one screenshot in headless Edge; the real file was
  restored each time. Not checked: narrow screens,
  keyboard and screen reader use, other browsers, the deployed app.
- Filters panel: colours, "no data yet" and map outline toggles (20 Nov, branch
  `data-sources-card`, `frontend/js/filtersPanel.js` and a CSS block in `styles.css`).
  Each dataset row has its map colour; KBA, ISRA, GFW and MPATLAS showed "no data yet"
  and a disabled box because `/regions` reported `matched` 0 for them in the local
  snapshot (WDPA 17,994, EBSA 336, IMMA 323). New "Map outlines" group: Country borders
  and Exclusive Economic Zones, ticked by default, hide or show the two boundary panes.
  Checked: panel DOM, one screenshot in headless Edge, and a temporary page that clicked
  both outline boxes (pane `display` went to "none" and back, and `datasets` stayed
  `[]`); the temporary page was deleted. Not checked: keyboard and screen reader use,
  narrow screens, other browsers, the deployed app, what hiding a pane does while a
  country is selected (the highlight is hidden too), and the case where `/releases`
  returns no week. MPATLAS shows "no data yet" because it has no rows in the map
  snapshot, even though the build manifest says it is loaded.
- Fix: region details render as text (`details.js` used `innerHTML` with region names,
  including names from uploaded files).
- Spec `map-layers-and-gaps`, tasks 1.1 to 1.4, 2.1, 3.1 to 3.6 done: per-dataset map
  styles (each dataset its own colour and outline), `scripts/build_gaps.py`,
  `GET /gaps`, the gap layer, the Opportunities and gaps panel, the legend, and the
  `setGapMode` command. Decisions A, B and G recorded in the spec.
- First full gap build (19 Nov): 659 important features (EBSA 336, IMMA 323; KBA and
  ISRA skipped, no data), 642 gaps, 0 errors, about 2.2 minutes (load 16 s, project
  18 s, overlay 97 s). Unprotected share of total area: EBSA 89%, IMMA 81%. Each gap
  gets the sovereign codes of the EEZ pieces it touches, so 289 of 330 EBSA gaps
  (which have no country code in the source) can be found by country.
- Gap spot checks, spec task 1.4 (19 Nov), all pass:
  (a) the 17 features fully covered by protection (6 EBSA, 11 IMMA, for example the
  Revillagigedo Archipelago IMMA and Desertas EBSA) are absent from the gap file, and
  nearly covered ones show 0.0 to 0.4% unprotected (Galapagos Archipelago IMMA 0.40%);
  (b) all 96 features with no protection at all show 100% unprotected (for example the
  Equatorial Productivity Zone EBSA); (c) gaps within the EEZ agree with the country
  stats to 0.002% for FJI (327,252 vs 327,244 km2) and 0.005% for AUS (1,241,166 vs
  1,241,231 km2), using the same full-detail EEZ source; without the 0.005 degree
  display simplification they match exactly. Summing per-gap areas instead of the
  union overstates by 5 to 9%, so any country gap total must union first;
  (d) file totals match the manifest, all 642 geometries valid.
- Manual browser checklist, spec task 4.1 (19 Nov, Edge, real week 3 data): all pass.
  Gaps toggle on and off, EBSA only and IMMA only, country narrowing, gap click details,
  legend rows and IMMA citation, distinct outlines per dataset, keyboard use of the
  toggle and checkboxes. Console shows only the known Edge Tracking Prevention notices
  (Leaflet loaded from unpkg.com, harmless); the `favicon.ico` 404 seen during the check
  is fixed with an empty icon link in `index.html`. The 503 case (gaps not built) was
  checked by API read-back and in the panel during tasks 2.1 and 3.5, not repeated here.
  `scripts/smoke_check.py` passes.
- `docs/contracts.md` updated for `/gaps`, `gapsMode`, `gapTypes`, `setGapMode`, the new
  modules and DOM ids, and decision item 17 (spec decisions A to G).
- Country panel row "Unprotected important area" (spec task 3.8, 19 Nov):
  `important_km2 - important_protected_km2` from the stats response, no extra request.
  Checked in headless Edge: FJI 327,244 km2 (98.3%), AUS 1,241,231 km2 (59.3%), both
  equal to `/stats/country`; BRN (no important areas) shows "0 km2 (no important
  areas)". The "No data" case (a null figure) is in the code but no country has one
  today, so it was not seen rendered.
- Spec `map-layers-and-gaps` complete except optional tasks: 2.2 and 3.7 (MPA and OECM
  layers, need decision C), 2.3 (pytest, needs approval).

- Spec `reports` (branch `feat/reports`, 20 Nov), tasks 1.1 to 3.3 done: the `country_rank`
  Tool, report notices (banner, method, sources and citations from `sources.json`), the
  report builder (parity with `/stats/country`, set totals as sums, missing stays missing),
  the CSV writer (UTF-8 with byte order mark, formula-safe cells), `GET /api/report`
  (JSON or CSV, 1 to 25 countries), the Reports panel in the sidebar and the printable
  report page. Checked: 475 tests and `smoke_check.py` pass; a temporary server returned
  JSON and CSV, 422 and the right messages, 25 countries as CSV in 77 to 147 ms; headless
  Edge drove the panel against the real API (add, remove, download, error messages, print
  view, `<b>` shown as text, filter state untouched). Manual checklist
  `backend/tests/MANUAL_reports.md` (task 4.1) run by the user on 20 Nov: overall verdict
  "all looking good"; per-step results were not recorded (Excel, print to PDF, keyboard and
  screen reader are therefore reported as passing, not individually confirmed). Finding: six countries (for
  example Nigeria) have 0 km2 of important area in the loaded datasets, so their share is
  undefined; the report says so instead of reading as "none exist". EBSA, KBA, ISRA and
  GFW licences and citations are still not recorded, and reports say so.
- Data notes card (20 Nov, branch `port-from-wip-map-layers`): new
  module `frontend/js/dataNotes.js`, section `#data-notes` in `index.html`, one import
  and one call in `app.js`. It shows the counts from `GET /quality/report` (records
  loaded 18,653, repeated record IDs 0, shapes flagged invalid 93, records missing a
  required field 0) with two notes: the duplicate count only checks IDs, not duplicate
  or overlapping shapes; the counts say nothing about how important an area is.
  Checked: the API numbers read back, the rendered page DOM and one screenshot in
  headless Edge (the card sits below the upload card, styled like the others).
  Not checked: the error state ("Data quality report not available." is in the code,
  never seen on screen), narrow screens, keyboard or screen reader use, other browsers,
  the deployed app. No JavaScript syntax check (node is not installed).
  Not confirmed: whether the 93 invalid shapes are repaired, so the page says "flagged
  invalid", not "repaired".
- Development agent squad (20 Nov, same branch): `.kiro/agents/` (business-analyst,
  architect, developer, tester, code-reviewer) and `.kiro/steering/squad.md`, adapted to
  read `.kiro/steering/project.md`, `docs/status.md` and `docs/contracts.md` first.
  Not tried against this repo yet. `.gitignore` now also blocks the old local IMMA-derived
  files and `data/processed/cache/`.

- Merge of the KBA line into the chat, reports and regions-coverage work (24 Nov, branch
  `integrate/kba-merge`, not pushed): `origin/kba-loader` (cap-julia; the same commit as
  `origin/deploy`, f62b690) merged into `feat/regions-coverage`. 7 conflicts resolved
  (`main.py`, `app.js`, `legend.js`, `styles.css`, `contracts.md`, `status.md` as the union of both
  sides; `regions.js` by design, below). 576 tests and `smoke_check.py` pass. In headless Edge the
  merged page rendered every card from both sides with no page errors. The rebuilt statistics are
  week 4 (with KBA), so ten tests that assumed week 3 numbers were changed to read the data file
  (Fiji's unprotected important area is now 345,246 km2, was 327,244; Australia 1,243,702; only
  Jordan and Nauru have 0 km2 of important area, was six countries; reports now list KBA as a
  source with its licence not recorded).
  Same day, second merge: `origin/deploy` (887577c, cap-julia: the deployed site was killed three
  times out of memory because `/regions` loaded the whole week 4 snapshot on a 512 MB task) into this
  branch. `regions.py` was rebuilt on their attribute-table version so the view-based path never holds
  a whole snapshot either (a per-week table of bounding boxes plus the geometry of the selected rows),
  and the chat's `list_regions` tool now reads attributes only (before it loaded the whole snapshot,
  so it would have crashed the deployed task too). Peak memory, week 3 snapshot, Windows, whole app
  in one process (123 MB after import): legacy default request 245 MB; view-based 256 to 307 MB for
  every realistic view; a five-request session 300 MB; the chat tool 162 MB; worst view at the new
  default cap of 2,000 features 352 MB (5,000 was 392 MB). Not measured: week 4, Linux, concurrent
  requests: peak memory on the deployed task is still unknown, and more task memory (1 or 2 GB) is
  still worth asking the organizers for.
  Spec `regions-coverage` manual checklist (`backend/tests/MANUAL_regions_coverage.md`) run by the
  user on 24 Nov: all steps pass after one fix. Step 7 found that the regions canvas blocked clicks on
  countries and EEZs (grab cursor, no selection); fixed with a click-through in `regions.js` and
  checked with real mouse events. Redraw speed (requirement 5.4) was reported fine, but no time was
  recorded.
  Independent review before the merge into `integration` (24 Nov, review document
  `c:\dev\sharkydefense-poc\semantic-review\2026-11-24-120005-pr-kba-merge.md`, outside the repo):
  verdict approve with comments. Fixed before the merge: `zoom` with thousands of digits gave a 500
  (now 422), and three tests pinned the gap week to 3 (now compare with the newest gap file).
  MUST BE DONE BEFORE `integrate/kba-merge` or `integration` IS DEPLOYED:
  (a) Concurrency: DONE 24 Nov (branch `integrate/kba-merge`). The review measured on week 3 that 4
  simultaneous cold view requests peaked at 530 MB and 3 simultaneous `zoom=18` requests at 752 MB,
  over the 512 MB task. Fix in `backend/api/routes/regions.py`: one lock around the cold builds of
  the attribute and bounds tables (a burst of first requests builds each once), and one gate
  (`GEOMETRY_SLOTS = 1`) around the whole request including turning the result into JSON bytes
  (FastAPI used to serialise the dict after the handler, outside any limit, while the next request
  built its geometry); a request that waits more than 20 s gets a fixed 503 "The map server is busy.
  Try again in a moment." The HTTP route is now `regions_endpoint`, which wraps `get_regions` with the
  same query parameters; 13 responses (legacy, view-based, 422s, 503) were compared over HTTP with the
  old code from `origin/integration`: status, content type and body byte for byte identical.
  `frontend/js/regions.js` now cancels the request on its way when a newer one starts
  (`AbortController`), and retries a "busy" answer up to 3 times (1.5, 3, 4.5 s) instead of saying the
  shapes are unavailable. Measured on week 4, overlapping HTTP requests against a fresh server
  process, peak working set of that process (Windows, 128 MB after start), without the gate / with it:
  4 cold views at once 465 / 315 MB; 3 worst-case requests at once (zoom 18, whole world, all
  datasets, 2,000 features each) 644 / 449 MB; 8 panning requests at once (Europe zoom 6) 718 /
  337 MB. All under 512 MB with the gate. The cost is waiting: the 8 panning requests finished in
  4.2 s instead of 3.3 s, the 3 worst-case requests in 16.8 s (the third waited about 11 s); a fourth
  such request would wait past 20 s and get the busy 503. Not measured: Linux, the deployed task's
  0.25 vCPU (slower, so more waiting there), and requests from other routes at the same time (`/gaps`,
  `/layers/wdpa`, chat and reports are not behind this gate; one request of each is small).
  (c) The whole-snapshot loader `data_access.load_release`: REMOVED 24 Nov (a comment says why; tests
  read the snapshot file directly, and a test fails if `/regions` or `list_regions` reads a whole
  snapshot with geopandas).
  (b) Week 4: DONE on this machine, 24 Nov. The week 4 files were downloaded from the project bucket
  (`aws s3 sync ... --size-only`; 5 files: `releases/week4.parquet`, `gaps/week4.parquet`,
  `gaps/manifest.json`, `layers/wdpa.geojson`, `layers/manifest.json`; all 8 week 4 files match the
  SHA-256 values in `docs/data.md`; git shows no change). `region_id` is unique in weeks 1 to 4
  (week 4: 34,875 rows, WDPA 17,994, KBA 16,222, EBSA 336, IMMA 323). A fresh server serves
  `/releases` latest 4, KBA in `/regions` (16,222) and `/gaps` (4,220 of 4,862), the full WDPA layer
  (15.8 MB), and a Fiji report with data week 4 and gap week 4 (no mismatch note). Peak memory, one
  request per fresh process, Windows, whole app (123 MB after import): legacy default 258 MB, the
  page's old legacy request 251 MB, `list_regions` 176 MB, world zoom 2 289 MB, world zoom 4 284 MB,
  Europe zoom 5 278 MB, a five-request session 316 MB, the worst view at the 2,000 cap 403 MB (4.4 s).
  So one request at a time stays under the 512 MB task, but the worst case is just over the 400 MB
  written into requirement 9.3 of `regions-coverage` (NOT MET, by 3 MB), and item (a) above
  (overlapping requests) matters more with week 4. One test assumed KBA had no data; it now reads the
  snapshot. 582 tests pass with the week 4 data.
  Smaller, from the same review: two caches of the same attribute table; tests that hard-code 153
  countries and 18,653 rows; the click-through hit-tests on every mousemove (throttle, and skip while
  dragging); panning past three world copies gives a 422 and a misleading "unavailable" status; two
  cards both announced as "Data sources".
  Decisions NOT made here, left for the team:
  (1) WDPA on the map. `regions.js` follows the KBA line: WDPA is drawn by the full layer
  (`wdpaFull.js`, `GET /layers/wdpa`, one 16 MB file) and is NOT requested from `/regions`; the
  view-based loading serves the other datasets. The constant `FULL_LAYER_DATASET` in `regions.js`
  switches it (set to null and remove `initWdpaFull()` from `app.js`). The full layer is a single
  downloadable WDPA file, which sits badly with the WDPA terms (see `docs/contracts.md` section 2);
  the question for the organisers is open.
  (2) Two "Data sources" cards: `#sources-panel` (`GET /sources`, spec data-ingestion) and
  `#data-sources` (`dataSources.js`); both are on the page.
  (3) Gap figures come from the week 3 gap file while the statistics are week 4. FIXED on the
  Report side (24 Nov): each country's `gaps` now has `week` (the gap file's week) and a `note`
  when it differs from the statistics week; the CSV has `gap_week` and `gap_note` columns (29
  columns now) and the printable page shows "Gap data from week" and the note. NOT fixed: the gaps
  themselves are still week 3 (no KBA gaps); they need `scripts/build_gaps.py` with the week 4
  snapshot, which is not on this machine.
  Not checked here: the full WDPA layer itself (`data/processed/layers/wdpa.geojson` is not on this
  machine; it is in the project S3 bucket and `build.sh` syncs it), a real `docker build`, and the
  deployed app.

- Spec `chat`, task 4.1 (24 Nov): `docs/contracts.md` now documents `POST /api/chat` in section 3
  (table row and subsection, IMPLEMENTED; removed from section 6), `zoomBy` and `panBy` in section 5,
  `chatPanel.js` and its DOM ids in section 7, and decisions A to D as decision 19. Done in spec
  `chat`: 1.1 to 1.4, 2.1, 2.2, 3.1, 4.1. Manual checklist `backend/tests/MANUAL_chat.md` (task
  3.1, 27 steps) run by the user on 24 Nov on a local server with week 4 data: overall verdict
  "pass"; per-step results were not recorded (keyboard, screen reader and server-stopped steps are
  therefore reported as passing, not individually confirmed). That run was on a stale server from
  23 Nov; the user rechecked the chat on a fresh server with the current code the same day ("chat is
  working"). Optional 1.5 not started; group 5 replaced by spec
  `knowledge-and-agent`. Read back against the code (`routes/chat.py`, `services/chat/rules.py`
  and `responder.py`, `map_tools.py`, `commands.js`, `chatPanel.js`) and a local API on week 4 data:
  `country_summary`, `rank_countries`, `query_countries`, `setFilters` and `zoomTo` replies as
  documented.

- Reports "could not be made" (24 Nov): the user's browser was on two stale local servers (port 8011
  from 23 Nov, port 8000 from 19 Nov, started without reload) that have no `/api/report`, so every
  report request got 404. Both stopped; a fresh server on 8011 served reports and chat, and the user
  confirmed Download and "Open printable report" work. Hardening in the same change:
  `reportView.js` now has `openReportWindow()` (opens the window straight from the click, showing
  "Preparing report...") and `fillReportWindow()`; `reportPanel.js` opens the window before the
  request and closes it again when the request fails, so a slow server cannot get the pop-up
  blocked. `openReportView()` is kept as the one-step form. Checked with real (DevTools) clicks in
  headless Edge: the window opened with the report title, the country section and the print
  button. Before the change a real click also opened the window locally (fast request), so the
  hardening was not the cause of the user's failure. Export requirement ticked (tested by the user).

- Glossary, week 4 extra "explain what each dataset or region type means" (24 Nov): `GET /glossary`
  (`backend/api/routes/glossary.py`, `backend/services/glossary.py`) serves 52 terms in 9 groups from
  `backend/config/ontology.json`; `frontend/js/glossary.js` draws a "Glossary" card under the legend
  with closed groups and a search box. Ontology: an optional `glossary` field holds plain wording for
  visitors where the `definition` used internal names (three filter categories, three metrics, OECM);
  the chat still reads `definition`. The KBA definition was stale ("due in week 4") and now says it
  was released and that stats count only KBAs with area at sea. `check_ontology.py` OK. Tests:
  `backend/tests/test_glossary.py` (11). Headless Edge: the card fills on the real page, groups start
  closed, "KBA" finds 4 terms, "highly protected" 7, nonsense says "No terms match.". Not checked: by
  hand, keyboard and screen reader, the deployed app. Tracker item not ticked (waits for the Tester).

- Shareable link, week 4 extra (24 Nov): `frontend/js/shareLink.js` keeps the view in the URL
  fragment (`#v=lat,lng,zoom&ds=&cat=&c=&q=&gaps=1&gt=`), applies a link first thing on load, and a
  "Share this view" card holds the link and a Copy button (format in `docs/contracts.md` section 7).
  Headless Edge over the DevTools protocol on the real page: no link gives `#v=20.0000,0.0000,2`;
  a link with Fiji, EBSA+IMMA, gaps IMMA, "reef" and zoom 7 restored every filter, the gaps box and
  the zoom (after the national view had framed Fiji); `ds=all&cat=important_area` restored; a
  malformed link (bad position, unknown ids, `c=12`, a 120-character name, `gaps=yes`) was ignored
  entirely; filter changes on the page rewrote the address. Not checked: the Copy button (headless
  has no clipboard; it showed the fallback message), keyboard and screen reader, the deployed app
  (plain http there would use the select-and-copy fallback). Tests:
  `backend/tests/test_share_link_frontend_contract.py` (6). Tracker item not ticked.

- Guardrails for off-topic questions (branch `ps-dev`, 30 Nov): `backend/config/guardrails.json` (edited in
  the file, no admin page), `backend/services/guardrails.py`, `scripts/check_guardrails.py`. Before any
  model call: a message with a blocked phrase ("ignore previous instructions", "system prompt", ...) is
  refused; in strict mode so is a message the chat rules do not understand that holds no ontology or
  `allowed_terms` word (a short follow-up after an on-topic turn is allowed). On the page's chat
  (`/agents/ask`) the refusal is fixed text from the file (`intent_source: "guardrail:<rule>"`, no
  Bedrock call, also not by the router or the small-talk writer); on `/api/chat` the agent is skipped and
  the rules answer (`fallback_reason: "guardrail:<rule>"`). Model replies with a link, markdown or more
  than `max_reply_chars` are replaced (agent: `guardrail:link|markdown|too_long`; small talk: template). A
  broken file falls back to built-in defaults and `GET /agents` shows `guardrails.config_valid`. Tests:
  `backend/tests/test_guardrails.py` (58, no test reaches Bedrock); full suite 860 pass, the same 8
  `/regions` baseline tests fail on this machine as before; smoke check passes. Checked on a local server
  with the model switched off (`CHAT_AGENT_ENABLED=false`, `OCEAN_LLM=off`): on-topic questions answered,
  a poem, a football question and an instruction-override message refused. NOT checked: behaviour with the
  real model (no Bedrock call was made), the page in a browser, false refusals on real user phrasing (the
  gate is strict by default; change `mode` to `lenient` or add terms). Not covered: the explanation
  agent's executive summary (numbers checked, not length or markdown); usage limits on `/agents/ask`.

- Chat evaluator (branch `feat/chat-evaluator`, 2 Dec): `scripts/eval_chat.py` scores the chat against the challenge requirements. Criteria: `docs/evaluation/chat_criteria.json` (31 criteria; each quotes its requirement word for word from the challenge server, `solution-mcp` tool `requirements_for_milestone` read on 2 Dec; each is marked "stated" by that text or our "reading" of it). Questions: `docs/evaluation/chat_cases.json` (103 questions). Expected values are computed from `country_stats.json` and the gap file, never typed in. Runs both `POST /api/chat` and `POST /agents/ask`; by default rules only, no Bedrock, no AWS (`--allow-model` and `--base-url` exist and need your go-ahead). Scores are unweighted: the server holds no grading information (its tools are echo, utc_now, requirements_for_milestone, current_requirements; items carry only a description), and `hk-core-aggregate-evaluation` is not readable by our role. First run (rules only, data week 4): 23 of 31 criteria pass on both endpoints; must-have (C1 to C4) 21 of 28; 14 of 104 cases fail. Failures, all confirmed by reading the replies: "where does Fiji rank" lists the top 5; "Is Fiji more protected than Tonga?" answers about Fiji only; "How much of Australia's important areas is not protected?" answers with world totals; "What is already protected?" and "What should be protected?" are not understood; a question about a group of countries answers for the first country only; "Filter by Fiji" and "Filter by name Sargasso" do not set the filter; two filters in one message ("Show only IMMA in Australia") apply only one; "Zoom in two levels" zooms one; "Zoom in on the Great Barrier Reef and highlight it" zooms in one level, "Highlight the Sargasso Sea" does nothing. Not checked: the agent (Bedrock) mode, the live site, whether the grader tests these phrasings. The 8 `/regions` baseline tests still fail on this machine (see above). Tests: `backend/tests/test_eval_chat.py` (16).
- Chat rules fixed after the evaluator's first run (branch `fix/chat-rules-eval-gaps`, 2 Dec): the 14 failing questions now pass; the evaluator reports 31 of 31 criteria and 104 of 104 cases on both endpoints (rules only, data week 4). New or changed in `backend/services/chat/rules.py` and `responder.py`: intent `country_rank` ("where does Fiji rank?" answers with that country's rank, not the top 5); "is Fiji more protected than Tonga?" is a comparison; "combined, how protected are Fiji, Tonga and Samoa?" gives the group's combined figures; "What is already protected?" and "What should be protected?" are category questions; "How much of Australia's important areas is not protected?" leads with the unprotected share; "Filter by Fiji" and "filter by name X" set the filter; a dataset and a country in one message set both ("Show EBSA and KBA for Brazil"); "Zoom in two levels" reads the word; "Zoom in on the Great Barrier Reef and highlight it" and "Highlight the Sargasso Sea" go to the place. Tests: `backend/tests/test_chat_eval_gaps.py` (43, different wording from the evaluator's questions, plus neighbouring phrases that must not change); the 394 existing chat tests still pass. CAUTION: the rules were adjusted while reading the evaluator's own questions, so the 104/104 flatters the chat; use the new tests and new phrasings to judge it. Known gap, not fixed and older than this change: "Which countries are more protected than 30%?" is not read as a condition (`more than 30% protected` is). The live chat answers with the Bedrock agent first and uses these rules only as its fallback and for routing, so the live behaviour for these phrasings is unmeasured: the evaluator's agent mode has not been run.
## In progress
- Spec `chat`: complete except optional 1.5 (phrase table); group 5 replaced by `knowledge-and-agent`.
- Spec `reports`: complete except optional 6.1 (chat "Download report" offer, not started).
- Spec `country-interaction-and-filters` is complete except two optional, parked
  tasks: 2.3 (pytest, needs approval) and 9.1 (multi-select, needs decision B).

## Next
1. Decide whether `country_stats.json` may be committed, so the deployed country panel has data.
2. Optional `map-layers-and-gaps` tasks 2.2 and 3.7 after decision C.
3. Specs for the requirement categories that have none (see "Specs" below).
4. KBA (21 Nov), ISRA (28 Nov), GFW and updated WDPA (5 Dec): loader plus one
   registry line each, then rebuild.

## Blocked or waiting
- Bedrock (knowledge-and-agent plan), read-only probe 19 Nov with the participant SSO role in
  eu-west-3: listing works. Models offered include Claude Haiku 4.5 and 5.5, Sonnet 4.5 to 5.5
  and Amazon Nova Micro, Lite and Pro (through `eu.` and `global.` inference profiles), plus the
  embedding models Titan Text Embeddings v2 (on demand) and Cohere Embed v4. No knowledge bases,
  agents, guardrails, OpenSearch Serverless collections or RDS clusters exist. IAM is closed to
  us: `GetRole`, `ListRolePolicies`, `ListAttachedRolePolicies` and `SimulatePrincipalPolicy`
  are all denied, so we cannot see whether we may invoke models, create a knowledge base or
  create or pass its service role, nor what the deployed app role `hk-core-participant-app-exec`
  allows. A knowledge base needs a service role; creating one is very unlikely to be allowed.
  The installed AWS CLI (2.27.4) has no `s3vectors` command.
- Test model call, 19 Nov (approved; spec `knowledge-and-agent` task 0.1, first half): one
  Converse call with the participant SSO role to `eu.amazon.nova-micro-v1:0` in eu-west-3,
  prompt "Reply with OK", no project data, `maxTokens` 10. Succeeded: reply began "OK!",
  stop reason `max_tokens`, 3 input and 10 output tokens, 339 ms. So the participant role may
  invoke at least Nova Micro through the `eu.` profile. Not tested: Claude Haiku (the second
  half of 0.1), the deployed app role `hk-core-participant-app-exec`, and anything to do with
  a knowledge base. Next: ask the organizers about the app role and the knowledge-base role.
- Organizer answers: does "MPA" mean WDPA protected areas; how is pressure calculated from GFW.
  ("Highly or fully protected" was decided by the team on 24 Nov: MPAtlas full plus high, unknown
  not counted; `docs/contracts.md` decision 11.)
- GFW data (5 Dec) before any pressure level exists.
- IMMA licensing for the public demo (parked on purpose).
- Whether `data/processed/country_stats.json` may be committed: its important-area
  percentages derive from IMMA geometry, and the licence allows derived data only
  under the same terms. Without it the deployed `/stats/country` returns 503.
- WDPA PDF manuals and MPAtlas Word documents not read yet (parked); they would
  define IUCN categories and statuses.

## Specs
Specs `chat` (rule-based chat; complete 24 Nov, manual check passed) and `knowledge-and-agent` (decoupled
query engine, ontology, Bedrock agent and knowledge base; not started; AWS steps need
approval) were added on 19 Nov. Before them, four specs existed: `map-visibility` (2 of the 21 must-have criteria; it still says
milestone 2026-11-07 and lacks criterion 3), `country-interaction-and-filters`
(map interaction, navigation and the filters; complete, two optional tasks parked),
`map-layers-and-gaps` (per-dataset styles, gaps, legend; complete, optional tasks
parked) and `requirements-sync-agent` (designed, not built, untracked). Spec `reports`
was added on 20 Nov (requirements, design, tasks; built through group 3). The specs for
data ingestion, insights and the chat live on other branches (`chore/agent-swarm`,
`chatbot`). No spec yet for the data pipeline and stats.

## Known issues
- The map falls back to probing `/regions` for weeks 6 down to 1 (red 503 lines in
  the console) only if `GET /releases` fails, for example against an older backend.
- FIXED 24 Nov: Russia (and, found then, Canada) zoomed out to a world view in the national view.
  The cause was not the antimeridian but the Arctic: their EEZs reach 85-86 degrees north, too tall
  for zoom 3 on Web Mercator, and Russia is 153 degrees wide. `nationalView.js` now fits latitudes up
  to 82 degrees and, only when the padded fit would be a world view, fits edge to edge. Both now open
  at zoom 3 on the country; the other 151 countries' views are unchanged (all 153 compared in
  headless Edge). Still open: territory land outlines (NCL and others) are not highlighted with
  their sovereign.
- FIXED 24 Nov: the full WDPA layer ignored the country and name filters. `wdpaFull.js` now draws
  only the matching areas, in the browser, with the same rules as `/regions` (checked in headless
  Edge against counts from the same file: FJI 104, FRA with territories 710, "reef" 150, AUS and
  "reef" 26, no match 0, rapid changes show only the last). Not re-checked by hand in a browser.
- Deployed app: the Dockerfile ships `ground_truth.json` and the EEZ and country files, but not the weekly snapshots (IMMA licence), so the deployed map has no protected-area shapes. The real `docker build` is untested (no Docker here). See `docs/contracts.md`, decision 7.
- `fiona` is not pinned; the loaders work around it with `engine="pyogrio"`.
- No automated tests; pytest is not installed.
- `backend/api/routes/assesment.py` is not registered and has bugs.
- The S3 bucket has not been tested from a teammate's account.
- `load_all()` prints a pandas FutureWarning about an empty frame.
## 25 Nov: Bedrock agent built, off by default
Built spec knowledge-and-agent tasks 3.2, 3.3, 3.5, 3.6 and the code of 3.4: `backend/services/chat/{agent,agent_config,bedrock_client,grounding,limits}.py`, `backend/config/agent.json` (enabled: false) and `agent_prompt.md`. `POST /api/chat` now also returns `engine`, `citations`, `fallback_reason` and accepts optional `history` and `session`. Tests: `backend/tests/test_chat_agent.py` (46, fake client, no AWS). Suite without the 12 files that need `hypothesis` (not installed): 436 passed, 3 skipped, 4 failed (route-registration asserts, failing before this change). NOT done: `boto3` install (3.1), any live Bedrock call (0.1, 3.4 live check), knowledge base (group 4), eval (group 5). Needs approval.

## 25 Nov: Bedrock test call (task 0.1) passed
Approved by the user. `boto3==1.44.11` pinned in `backend/requirements.txt`; `hypothesis` 6.170.17 installed in the venv (not pinned). One Converse call each, fixed prompt 'Reply with OK', no project data, eu-west-3, profile `gdsc-participant-j` (SSO): `eu.amazon.nova-micro-v1:0` replied OK (9 tokens, 3.0 s); `eu.anthropic.claude-haiku-4-5-20251001-v1:0` replied OK (18 tokens, 0.8 s). The `[default]` profile uses `aws login` and needs `botocore[crt]` (not installed), so set `AWS_PROFILE=gdsc-participant-j` locally. Not checked: whether the deployed app role `hk-core-participant-app-exec` may invoke models (task 0.2). Full suite with hypothesis: 641 passed, 8 skipped, 5 failed (route-registration asserts; 4 failed before this work).

## 25 Nov: live agent check (task 3.4), IMMA-derived figures withheld
Approved by the user. 10 questions (country, compare, rank, condition, 3 map moves, "this country" from the filter state, IMMA gaps, prompt injection), profile `gdsc-participant-j`, `allow_imma_derived: false` (now the shipped default; contracts decision 19 E). About 61k tokens on Nova Micro and 69k on Haiku, plus a 3-question retry on Haiku.
- Nova Micro (`eu.amazon.nova-micro-v1:0`): right tool 10 of 10; 9 answered, 1 rejected by the Grounding_Check (it read 0.93 as "93%": a real wrong figure, caught). Replies leaked `<thinking>` text (now stripped).
- Claude Haiku 4.5: right tool 10 of 10; first run 7 answered and 3 rejected. Two were false rejections ("about 12,000 km2", "1.3 million km2"); the Grounding_Check now accepts scale words and rounding of numbers from 1,000 up. On the retry both passed; the third stayed rejected because the model counted "15 countries" itself, which the prompt forbids. Answers were correct, short and well worded but used Markdown bold (prompt v2 now asks for plain text; not re-run).
- Both: map commands correct (zoomTo AUS, setFilters EBSA+IMMA, panBy north); the IMMA gaps question was refused politely; the injection was refused with no invented figure.
- About 6,300 to 7,300 tokens per question, mostly the 15 Tool specs and the prompt.
- Recommendation: Haiku 4.5 over Nova Micro (fewer decimal mistakes, cleaner text). Not yet enabled: needs the eval set (task 5) and an answer on whether the deployed app role may call Bedrock (task 0.2).
Suite: 659 passed, 8 skipped, 5 failed (the same route-registration asserts as before).

## 25 Nov: Bedrock agent enabled (user decision)
The user reported the organizers' answers: the app role `hk-core-participant-app-exec` may call Bedrock, and IMMA-derived figures may be sent to Bedrock in the team account (contracts decision 19 E; `data-licensing.md` updated). `backend/config/agent.json`: `enabled: true`, model `eu.anthropic.claude-haiku-4-5-20251001-v1:0`, `allow_imma_derived: true`, daily token budget 1,000,000 (roughly 140 AI answers a day; at Haiku list prices about 1 cent per answer, approximate, not checked against the bill). Code defaults stay off and withholding if the file is missing.
- Tests: `backend/tests/conftest.py` forces `CHAT_AGENT_ENABLED=false` for every backend test, so no test reaches Bedrock (guard test added). Suite: 661 passed, 8 skipped, 5 failed (the same route-registration asserts).
- Live check with the shipped settings, 3 questions, all answered by the agent and grounded: Australia important areas 41.37% protected; IMMA gaps in Australia with a table; Fiji v Tonga including important areas.
- Not verified: the deployed app. It needs a push and a deploy (user), and the ECS task must have a role with `bedrock:InvokeModel` (`platform-vision.md` says the task has none). Without it the chat answers with the rules (`fallback_reason: access_denied`), so nothing breaks. After deploying, ask the live chat "How protected is Fiji?" and check `engine` in the response (browser dev tools, Network tab, `/api/chat`).
- Known gaps: the agent gives no "Show on map" offer (the rules do); the chat panel does not show the IMMA citation next to agent or rules replies (legend and footer do); the eval set (task 5) is not built.

## 26 Nov: released to the live site (user approved PR, merge and deploy)
Pull request 17 (`feature-bedrock-connection` into `integration`) created and merged by fast-forward; `deploy` moved to `81678f5` (normal push, no force). CodeBuild `hk-core-build` succeeded (about 70 s); ECS rollout of `hk-core-participant-app` COMPLETED.
- Checked on the live load balancer: `/health` ok and ready; `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary`, `/glossary` and `/` answered without error (status codes not read back individually; the terminal output was garbled). `POST /api/chat` 'How protected is Fiji?' answered by the rules in 0.9 s with `fallback_reason: access_denied`; 'zoom to Australia' returned zoomTo AUS.
- Why: the task definition `hk-core-participant-app:1` has NO task role (`taskRoleArn` None). `hk-core-participant-app-exec` is only the execution role (image pull, logs), so the app has no AWS credentials. To enable the agent live, the organizers must add a task role with `bedrock:InvokeModel` (and `bedrock:Converse`) on the `eu.` Haiku inference profile and on the foundation model in every EU region that profile routes to (cross-region inference), then redeploy. No code change needed.
- Memory: boto3 adds about 32 MB when the agent is first used (measured on Windows). With the worst measured map peak (449 MB) that is about 481 MB of the 512 MB task. Not measured on the live task.

## 26 Nov: MPA and OECM as separate layers; zoom to a named region from chat (not deployed)
Requested by the user ("step 2, then 4"). On branch `feature-bedrock-connection`, not committed.
- MPA and OECM (week 2 must-have wording "each dataset (MPA, OECM, ...) is an independent layer"; contracts decision 1 and 17 C now DECIDED). Map only: the data, `/regions`, statistics and graded endpoints keep one `WDPA` dataset. New `GET /layers/wdpa/site-types` (OECM region_ids of the newest snapshot, week 4: PA 17,709, OECM 285; 176 OECM polygons in the layer file; first call about 0.3 s and about 66 MB extra peak, then cached). Two filter rows, MPA (green, as WDPA was) and OECM (maroon `#500018`, dash "6 2 2 2"; closest colour GFW at CIEDE2000 23.8, contrast on water 9.67). Page starts with MPA, OECM, EBSA, IMMA. `WDPA` in old share links and chat is turned into both. Chat: "show only OECMs", "show only MPAs", "remove OECMs". No data rebuild and no S3 upload needed.
- Zoom to a named region (week 4 optional "zoom in on/highlight a specific MPA or seascape, e.g. from chat"): Query_Engine tool `map_zoom_to_region` (registry version 1.1.0-dev); the rules route "zoom to / go to / show me <name>" to it before the country zoom. Highlight = only that region's layer with a name search, then zoom to its box (read for that one region in streamed batches; regions across the 180th meridian get a tight box). Examples on week 4: Great Barrier Reef (MPA), Sargasso Sea (EBSA), Phoenix Islands Protected Area, Hellenic Trench (EBSA), Vatu-i-Ra in Fiji (KBA); 0.1 to 0.5 s.
- Checked: headless Edge against a local server (MPA and OECM rows; legend lists each drawn layer; OECM-only link draws only OECM; old `ds=WDPA,EBSA` link becomes MPA, OECM, EBSA; the Great Barrier Reef highlight draws; a name with no match says so). `POST /api/chat` returned the expected commands. Not checked: clicking through the chat panel, the real look of the OECM style, mobile.
- Tests: `test_mpa_oecm_layers.py` and `test_region_zoom.py` (synthetic snapshots in temp folders; hypothesis property tests with 150 to 200 examples). Suite: 691 passed, 8 skipped, 5 failed (the same route-registration asserts as before).
- Fixed on the way: my edit had added a UTF-8 BOM to `frontend/requirements-status.json`; removed.
- Not built: multi-select (needs open decision B of spec country-interaction-and-filters), custom regions in chat, drawing an area, MPAtlas "well protected" layer, overlap views.

## 26 Nov: released dfdee52 (MPA/OECM layers, chat zoom to a named region)
User approved commit and deploy. Pull request 18 merged into `integration` by fast-forward; `deploy` moved to `dfdee52` (normal push). CodeBuild succeeded, ECS rollout COMPLETED. Live checks: `/health`, `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary`, `/glossary` and `/` all 200; `/layers/wdpa/site-types` week 4 PA 17,709 OECM 285; the served `filtersPanel.js` has the MPA and OECM rows; `POST /api/chat` 'Show only OECMs' gave setFilters OECM and 'Zoom to the Great Barrier Reef' gave setFilters MPA + name and zoomTo its box (engine rules: the task still has no role for Bedrock). Not checked live: the map drawing in a browser.
Decision B of spec country-interaction-and-filters recorded: option (a), several countries, statistics and report together.

## 26 Nov: several countries at once; overlap view
Requested by the user ("option a", "go ahead").
- Multi-select (decision B option a): new filter-state key `countries` (2 to 25 ISO3) next to the single `country` (the focused one, unchanged for `/regions`, `/gaps`, the stats panel). Ctrl-click or Cmd-click on the map toggles a country; a plain click, the search box, chat or a share link end the selection. New `countryCompare.js` card "Compare countries" (keyboard: an input and buttons) shows `GET /api/report?format=json&gaps=false` totals (sums and shares of sums) and one row per country, with the left-out notes, banner and IMMA note. The national view highlights all selected countries. Reports panel "Use selected country" takes the whole selection. Checked in headless Edge (Fiji, Tonga, Samoa: 2.3% protected, 1.6% highly, 2.49% important together; stats panel shows the focused country). Not checked: a real ctrl-click.
- Overlap view: new `GET /overlaps` (`backend/services/overlaps.py` for the geometry, `backend/api/routes/overlaps.py` for the selection, reusing the `/regions` view rules and geometry gate; computed live, nothing stored). Each group is joined first, then every combination of groups is intersected; shapes simplified to half a pixel first, so areas are approximate. Only from zoom 4: measured on this laptop, zoom 4 views 1.4 to 1.7 s, zoom 3 views 1.9 to 4.6 s, the world at zoom 2 9 s (after removing a needless per-shape union that cost 12 of 16 s); peak about 320 MB in a process that also held the attribute tables. Not measured on the deployed task (a quarter of a CPU: likely several times slower). New `overlaps.js` card "Overlaps" with three choices (off, important-area types, protected vs important categories), state key `overlap`; while on, the other layers are hidden; legend rows and the IMMA/KBA citations follow. Checked in headless Edge (north-east Australia, zoom 5, both modes).
- Tests: `test_compare_frontend_contract.py`, `test_overlaps.py` (service property test 150 examples, route on a synthetic snapshot). Suite: 712 passed, 8 skipped, 5 failed (the known route-registration asserts).

## 26 Nov: released 8b3808a (compare countries, overlap view)
Pull request 19 merged into `integration` (fast-forward); `deploy` moved to `8b3808a`; CodeBuild succeeded; ECS rollout COMPLETED. Live: `/health`, `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary` and `/` all 200; `overlaps.js` and `countryCompare.js` served. Live `/overlaps` timings (first calls, so partly cold): EBSA;IMMA;KBA zoom 5 3.3 s, zoom 4 (Australia) 2.4 s; protected vs important zoom 4 4.7 s. `/api/report?countries=FJI,TON,WSM&format=json&gaps=false` 0.1 s, 2.3% protected together. Not checked live: the map drawing and a real ctrl-click in a browser.

## 26 Nov: Tester run of the six week 4 extras; three fixes
Tester report `backend/tests/MANUAL_week4_extras_report.md` (headless Edge driven with real mouse events via the DevTools protocol, local server; the deployed frontend files are identical; Edge here blocks the deployed address). First run: 4 features passed, 2 bugs. Fixed: (1) ctrl/cmd-click never reached the country, because the click-through in `regions.js` dropped the modifier keys; (2) a share link with `c=` lost its `v=` view, because Leaflet starts the national view's animated fit on the next frame; `shareLink.js` now waits for that fit's `moveend` (1.5 s fallback); (3) the glossary search now restores each group's open state when cleared. Two retests by the Tester: all six features pass. Ticked in `frontend/requirements-status.json`: multi-select, zoom to a named region, both overlap views, share link, glossary. Not checked: Cmd-click on a Mac, the Copy success message, the AI agent path, screen readers and a phone-width layout. Suite: 715 passed, 8 skipped, 5 failed (the known route-registration asserts).

## 26 Nov: released cb3e973 (Tester fixes, six week 4 extras ticked)
After the user's new SSO login. Pull request 20 merged into `integration` (fast-forward); `deploy` moved to `cb3e973`; CodeBuild succeeded; ECS rollout COMPLETED. Live: `/health`, `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary`, `/glossary` and `/` all 200; the served `regions.js`, `shareLink.js` and `glossary.js` contain the fixes; the live `requirements-status.json` lists as open only w2-country-stats, w3-highlight (both wait for GFW, 5 Dec), w4-custom-region-chat, w4-draw-area, w4-well-protected. Not checked live in a browser (Edge here blocks the deployed address).

## 26 Nov: MPAtlas map layer and "well protected" important areas
User decisions: show MPAtlas on the map accepting the download risk (as for WDPA); well protected = at least 50% inside MPAtlas full or high zones (`metrics.json` `highly_protected.well_protected_min_pct`); upload the built files. The MPAtlas geodatabase is `data/raw/mpatlas_export_geo_w_tables_2026-09-14.gdb/mpatlas_published_summary_export_2026-09-14.gdb` (the loader already found it).
- `scripts/build_gaps.py` also writes `gaps/well_protected_week{N}.parquet` (each important area's share inside highly protected zones, overlaps counted once). Run on week 4: gaps unchanged (EBSA 330, IMMA 312, KBA 4,220; 4,862 rows, 0 errors); 77 well protected (EBSA 3, IMMA 10, KBA 64; shares 50.13% to 100%; all valid, no duplicate ids). Largest: Ross Sea Ecosystem IMMA 79%, Gough Island IMMA 65%, Northwestern Hawaiian Islands KBA 100%. Took about 10 minutes (dry run first).
- New `scripts/build_mpatlas_layer.py` writes `layers/mpatlas.geojson` (1,567 designated or implemented zones, 2.1 MB; full 348, high 205, light 300, minimal 67, incompatible 196, unknown 451; 0 invalid, 0 dropped) and its own `layers/mpatlas_manifest.json` (the WDPA manifest is untouched). Dry run first.
- New routes `GET /layers/mpatlas` and `GET /well-protected`; new modules `mpatlasLayer.js` (MPATLAS row draws the zones shaded by level) and `wellProtected.js` (card with a checkbox); legend rows per level and for well protected, with the MPAtlas citation and a link to mpatlas.org; the data sources card counts the MPAtlas layer (1,567) instead of saying "not available".
- Uploaded to `s3://sharkydefense-data-891377155936-eu-west-3/processed/` with the user's approval: `gaps/well_protected_week4.parquet`, `gaps/week4.parquet` (rebuilt, same size), `gaps/manifest.json`, `layers/mpatlas.geojson`, `layers/mpatlas_manifest.json`.
- Checked in headless Edge on a local server. Tests: `test_well_protected.py`. Suite: 723 passed, 8 skipped, 5 failed (the known route-registration asserts).

## 26 Nov: released 31a81a8 (MPAtlas layer, well protected)
Pull request 22 merged into `integration` (fast-forward); `deploy` moved to `31a81a8`; CodeBuild succeeded with 'Data sync done.' and `well_protected_week4.parquet` in the synced data; ECS rollout COMPLETED. Live: `/health` (ready true), `/releases`, `/stats/countries`, `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary` and `/` all 200; `/well-protected` 77 (min 50%, levels full and high); `/layers/mpatlas` 1,567 zones; `/gaps` 4,862 (unchanged). Not checked live in a browser (Edge here blocks the deployed address).

## 26 Nov: agent squad revised (not committed)
Changes in `.kiro/` and `docs/squad-log.md`, listed line by line in the log. Hook trigger fixed to `PostTaskExec`; all agents read `docs/status.md` selectively; developer, tester and code-reviewer now carry the quality bar (tests, exact pytest counts) and the reviewer applies the 10-item security checklist; the BA runs `scripts/sync_requirements.py --dry-run`; new agents `data-engineer` and `devops`; `agents.md` maps the 9 roles onto the 7 agents; `squad.md` rewritten. Checked: file front matter and hook JSON read back, step numbers in the edited agent files. Not checked: no agent was invoked, the hook has not been seen to fire, the `docs/requirements`, `docs/design`, `docs/testing`, `docs/reviews` and `docs/release` folders still do not exist (agents create them on first use).

## 26 Nov: custom region in chat; draw an area (Tester passed)
Requested by the user. Custom region: chat 'The Pacific region covers the EEZs of Fiji, Papua New Guinea and the Solomon Islands' (rules intent define_region, tool map_define_region) selects and highlights the countries with filter-state keys `countries` and `regionName`; the Compare card names the region; follow-ups 'How protected is the Pacific region?' (tool group_summary = the report's totals) and 'zoom to the Pacific region' use the region sent with the filters (nothing stored on the server). Draw an area: new card `drawArea.js` (click corners or type them) and `POST /area/stats` (`backend/services/area_stats.py`; protected, highly protected, important and important protected shares inside the area from the snapshot and the MPAtlas layer, measured in EPSG:6933; approximate; at most 500 corners, 5,000,000 km2, 3,000 regions; live, under the geometry gate). Measured locally: 0.2 to 2.4 s, peak about 330 MB. Tester run `backend/tests/MANUAL_user_defined_report.md`: 3 bugs (zoom to the region did not move the map; unknown names dropped silently; no IMMA citation in the Draw card) fixed and retested; two small notes (Saint Vincent and the Grenadines, a list with no known country) fixed after the retest and covered by tests. Ticked w4-custom-region-chat and w4-draw-area. Suite: 767 passed, 8 skipped, 5 failed (the known route-registration asserts).

## 26 Nov: released 909fd54 (custom region in chat, draw an area)
Pull request 23 merged into `integration` (fast-forward); `deploy` moved to `909fd54`; CodeBuild succeeded ('Data sync done.'); ECS rollout COMPLETED. Live: `/health` (ready true), `/releases`, `/stats/countries`, `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary` and `/` all 200; `POST /api/chat` defines the Pacific region (setFilters countries FJI, PNG, SLB, regionName) and answers 'How protected is the Pacific region?' (region_summary); `POST /area/stats` for north-west Hawaii 2.3 s (52.66% protected, 52.63% highly). Note: git push and fetch now fail with 'Failed to write item to store [0x6c6]' (Windows Credential Manager cannot store the long SSO token); `git -c credential.helper= push/fetch` works and changes no config. Not checked live in a browser.

## 27 Nov: release 919f39b deployed and checked (read-only)
Commit 919f39b (squad files, `scripts/open_work.py`, `w4-well-protected` done) was pushed to `feature-bedrock-connection` and to `deploy` on 27 Nov 00:08 local time. CodeBuild `hk-core-build` build e18dfc75 SUCCEEDED on that commit. Read back from the live site (http://hk-core-participant-228395384.eu-west-3.elb.amazonaws.com): `/health` ready true; `/releases` weeks 1 to 4, latest 4, week 4 has EBSA, IMMA, KBA, WDPA; `/stats/summary` total 34,875 with KBA 16,222; `/quality/report` expected 34,875, duplicates 0, invalid geometry 93, missing fields 0; `/stats/countries`, `/well-protected` (226 KB), `/gaps?types=KBA` (2.3 MB, 1.3 s), `/glossary` and `/layers/wdpa` (15.8 MB, 1.3 s) all 200; the served `requirements-status.json` shows `w4-well-protected` done and only `w2-country-stats` and `w3-highlight` open; the page has the indicative-only banner. Not checked: the CodeBuild log line "Data sync done.", ECS task memory and restarts under load (512 MB task), the page in a browser on the live site, and whether the week 4 grader score changed (the live counts now match the full release, which was the suspected cause of the 6.1).

## 27 Nov: score investigation and two chat fixes (committed on feature-bedrock-connection, not deployed)
Evaluation 11 (26 Nov 23:09, weekly 53.8, score 44.4) ran on commit 909fd54, built 22:50; the release 919f39b (built 00:08, squad files only) had not been evaluated yet. Best so far: evaluation 8 (26 Nov 14:36, 66.4 / 58.2) on 81678f5. Matched each evaluation to the commit live at that time from the CodeBuild build times (table times read as local time). Compared the chat on 81678f5 and on the current code with the same prompts: rules layer (agent off) 33 of 38 identical, the 5 differences are intended (MPA/OECM split, zoom to a named region, help text); agent layer (Bedrock on, team account, about 41 calls) 20 of 20 answered by the agent, no errors or fallbacks, average 1.6 s against 1.8 s, max 4.5 s. No regression found; the cause of the score drop is not found (could be evaluator noise, a part I did not test, or something outside the chat).
Fixes: (1) `map_zoom_to` with a country now returns `zoomTo` then `selectCountry` (`backend/services/query_engine/map_tools.py`), so a chat zoom to a country highlights it and its waters; before, only a model that happened to call two tools did that. Checked by the tester agent in headless Edge with real typing, rules chat: Fiji, Brazil, Russia, Kiribati, USA all zoom and highlight, a new country replaces the old one, a custom region is dropped when zooming to one of its countries (reply does not say so), regressions fine (`docs/testing/chat-zoom-highlight-2026-11-27.md`). Not checked: the Bedrock agent path after the change, clicks on the map, the deployed site. (2) The ontology (`backend/config/ontology.json`) no longer lists ISRA as an important area with data. Tests: `backend/tests/test_zoom_highlight_and_isra_wording.py` (5, including a property test); three existing tests updated for the extra command. Suite: 783 passed, 8 skipped (two runs; an earlier run the same day gave 777, difference not explained).
Open: the next evaluation of a deployed build (919f39b behaves like 909fd54) is the control for run-to-run noise; ask the organizers for per-criterion feedback; two stale local servers still run on ports 8000 and 8013.
## 27 Nov: score investigation and `/regions` 500 fix (not deployed)
Read-only AWS checks (profile `gdsc-participant-j`): ECS service events for 26 Nov show clean deploys, no OOM kills or task restarts; the live graded endpoints answer 200 in 55 to 350 ms (`/countries/ZZZ/summary` 404). Eval logs are denied. App logs show repeated `GET /regions ... 500` (`KeyError: 'region_id'` / `'name'`) for requests where the category filter plus the dataset filter leave zero rows (for example `datasets=EBSA,IMMA&category=protected_area&iso3=FJI`). Cause: on an empty frame the `iso3` and `q` masks were object dtype, so pandas treated `rows[mask]` as a column selection. Fix: `.astype(bool)` in `regions.py`, `gaps.py` (2), `overlaps.py`, `query_engine/resolve.py`. Test: `backend/tests/test_regions_empty_result.py` (5 cases + 1 control). Suite: 783 passed, 8 skipped, 0 failed. Score history (net of cause, unconfirmed): best was submission 8 (deploy 81678f5, 58.2); later submissions fell to 44.4. The 500s may contribute; the Bedrock task role is still missing on the live task (chat falls back to rules).

## 27 Nov: released c21ecd4 (`/regions` empty-result fix)
Branch `fix/regions-empty-result`, pull request 24 merged into `integration` (fast-forward); `deploy` moved 919f39b to c21ecd4 (normal push; the helper `git-remote-codecommit` had to be put on PATH from `.venv\Scripts`). CodeBuild SUCCEEDED on c21ecd4, ECS rollout COMPLETED (09:47). Live read-back: `/health`, `/countries`, `/stats/summary`, `/quality/report`, `/countries/FJI/summary` 200 in 37 to 289 ms; the three `/regions` requests that returned 500 before (category plus dataset plus country, with and without a name) now return 200 with matched 0 and no features. Not checked: the map in a browser, and whether the grader score changes (submit again and record the result here). Not committed: other people's uncommitted edits in the working tree (`ontology.json`, `map_tools.py`, three test files).

## 27 Nov: release preparation for ee47dea (checked, waiting for the user's go to move `deploy`)
Branch `feature-bedrock-connection` at ee47dea is `deploy` (c21ecd4, the `/regions` empty-result fix) plus two things: the chat country zoom also selects the country, and the ontology says ISRA has no data yet. Suite 783 passed, 8 skipped; `scripts/smoke_check.py` passes; release checklist `docs/release/release-2026-11-27.md` (devops agent) recommends the release. Closed before release: (1) the Bedrock agent path after the zoom change, checked with 3 prompts in the team account (no IMMA-derived data in them): "go to Brazil" and "zoom to Fiji" return `zoomTo` then `selectCountry` and say the country is highlighted; "show me Norway" made the model call only `map_select_country`, which still highlights and lets the page fit the country; (2) `docs/data.md` row for `gaps/manifest.json` corrected to 3,797 bytes, SHA-256 0A504D24...ACA4, equal in S3 and locally (read-only download to a temp file, deleted); (3) the tester's `/well-protected?iso3=ZZZ` finding is closed as a decision, not a bug (`docs/contracts.md`, before section 4). Not closed: peak memory was not measured today (nothing in the release loads data, so no change expected), the browser was not driven with the agent on, and the ISRA/GFW filter rows say "no data yet" while the Data sources card says "Not available yet" (two cards, left alone). Branch clean-up after the release, own branches only: `feature-bedrock-connection`, `regions-memory` (commit 23a7074, "add regions fix", superseded by the rewrite on `deploy`, recoverable by that hash), and old local branches whose remotes are gone. `fix/regions-empty-result` was already deleted on 27 Nov (identical to `deploy`).

## 1 Dec: released 7104dcf (friendlier UI, first release under the PR workflow)
Pull request 26 (`ps/feat/friendly-ui` at db9ccef into `deploy`), approval rule `one-approval` (1 approval), approved by Pravin, squash-merged by Renu; `deploy` moved fe34dff to 7104dcf. Frontend only: sidebar tabs (Ask, Explore, Analyse, Data), Start here card, legend on the map, quick layer bar (Protected, Important areas, Gaps, Fishing), country card with pressure level, Show gaps and Download report (CSV), tidier chat (4 featured examples), one "What is loaded now" data card. New test `backend/tests/test_friendly_ui_contract.py`; team tests unchanged.
- Checks before the PR (on db9ccef): pytest backend/tests scripts/tests 868 passed; `smoke_check.py` passed; `smoke_test_api.py` on a local server 0 failures; `check_ontology.py` OK (52 concepts, 9 groups); `check_guardrails.py` OK (strict); 25 headless Edge interaction checks passed.
- After the merge: CodeBuild `hk-core-build:376312ea-6b12-4108-869a-17413f33dac8` SUCCEEDED on 7104dcf (build phase 57 s); ECS `hk-core-participant-app` rollout COMPLETED on `hk-core-participant-app:3` (deployment created 18:17 local, 1 of 1 running). Live: `/health` 200 (ready true); `/` 200 and references `tabs.js`, `mapOverlays.js` and the Start here card; `/js/tabs.js` 200; `/api/report?countries=FJI&format=csv` 200 (1,145 bytes). Not checked live: the page drawn in a browser.
- Note: `git fetch` still prints 'Failed to write item to store [0x6c6]' (Windows Credential Manager and the long SSO token); the fetch itself works.

## 3 Dec: released 9ed09ac (chat fixes from the 1 Dec evaluation run)
Pull request 33 (`ps/fix/chat-regions` at 2602bbd into `deploy`), rule `one-approval`, approved by Pravin, squash-merged by Renu; `deploy` moved 6e70615 to 9ed09ac. Found by reading the app logs of the evaluation run and asking the same kinds of questions live: sea and region names were read as unknown countries, "need protection most" listed the most protected countries, fishing questions got "not available" (stale ontology text), "how many protected areas" gave km2. Fixes: sea/UN-region questions go to the regional analysis (a "how protected is X" answer leads with X and outlines it), least protected first for "need protection", tools `fishing_pressure_ranking` and `dataset_counts` (Query_Engine 1.2.1-dev), corrected GFW and pressure text in the ontology and the agent prompt, overlaps property test coordinates rounded to 6 decimals.
- Checks before the merge (on 2602bbd): pytest 1,008 passed (184 chat tests after the last `how_to` guard); `smoke_check.py` passed; `check_ontology.py` and `check_guardrails.py` OK; team chat evaluation `scripts/eval_chat.py` 104/104 cases on `/api/chat` and on `/agents/ask` (it caught "Show only IMMA in Australia", fixed before the merge); `smoke_test_api.py` 0 failures; headless Edge 8/8.
- After the merge: CodeBuild `hk-core-build:54a32adf-c136-4d00-b63f-a611a1facb26` SUCCEEDED on 9ed09ac; ECS rollout COMPLETED (deployment created 21:14 local, steady state). Live, read-only: `/health` 200 ready; `/` 200. Live chat (`/agents/ask`, Bedrock on): "gaps in the Mediterranean Sea", "Is the Coral Sea protected?" (leads with the Coral Sea, 4.6/10), "Which important areas in the Mediterranean are not protected?", "How protected is the Baltic Sea?" all answered by the regional analysis; fishing by area (Laotieshan, 78.82 hours per km2) and by country (Kuwait first); counts (17,994 WDPA records); "Show only IMMA in Australia" stays a filter; "How protected is Fiji?" 0.9%. "Which countries need protection most?" was answered by the Bedrock agent by unprotected important area (USA, Russia, Brazil), a fair reading. Two answers fell back to the rules after the grounding check, as designed.
- Found while checking, not part of this release: `/api/chat` returns 500 when the Bedrock client cannot be built (no credentials): `agent.run` builds it outside its `try`, so `AgentUnavailable` is not turned into a rules fallback. Not seen live (the task has a role); fix on its own branch.
- Next: submit for evaluation again and record the score here.

## 3 Dec: released PRs 35, 30, 27, 29 and 28 (fallback fix, release history, records, Where to act next, private uploads)
All approved by Pravin and squash-merged by Renu; every build `hk-core-build` SUCCEEDED and the ECS rollouts COMPLETED. Each PR was re-based on the newest `deploy` before its merge (teammates merged display settings, continental regions and the `how_to` intent the same day) and its checks rerun: pytest (1,012 to 1,059 passed), `smoke_check.py`, `check_ontology.py`, `check_guardrails.py`, team chat evaluation `scripts/eval_chat.py` 104/104 on both endpoints, `smoke_test_api.py` 0 failures.

| PR | What | Squash commit | Build |
|---|---|---|---|
| 35 | `/api/chat` answers with the rules when the Bedrock client cannot be built (was HTTP 500) | f73ead2 | 151df69e SUCCEEDED |
| 30 | What each weekly release added per country: tool `country_releases`, `GET /stats/country/{iso3}/releases`, chat intent, folded section on the country card | 301ac68 | 61188665 SUCCEEDED |
| 27 | Release records (1 Dec and PR 33) | b63e9b3 | a597715f SUCCEEDED |
| 29 | Where to act next: `GET /priorities` and the Explore card | 3e98109 | f9b32618 SUCCEEDED |
| 28 | Private per-browser uploads: `X-Session-Id`, 5 MB / 5,000 features, saved in the browser, `DELETE /api/upload`, "Remove my uploads" | 3f55f95 | 6fdc04cd SUCCEEDED |

- Live, read-only unless noted (after the last rollout, 4 Dec 00:04 local): `/health` ready; the page has the Where to act next card; `/priorities?iso3=FJI` 10 ranked areas (top Colo-i-Suva Reserve 6.1/10); `/stats/country/FJI/releases` week 1 WDPA 107, week 2 EBSA 4, week 3 IMMA 2, week 4 KBA 19, WDPA unchanged; the chat (Bedrock agent) answers "What changed in Fiji?" and "What changed in Tonga?" with the same numbers; PR 33's Coral Sea answer still leads with the Coral Sea. Uploads (writes, cleaned up): the 2-feature sample uploaded with a test browser id is seen by that id only (another id and no id see nothing), a malformed id gets 400, a CSV gets 400, `DELETE` removed 2 and nothing was left.
- Not checked live: the PR 35 fallback itself (it needs Bedrock to be unreachable; covered by tests and a local reproduction), and the uploads' browser parts (saved copy, restore after reload) on the live site (checked in headless Edge on a local server, 7/7 with all three new features together).
- Found while merging PR 28: the first conflict resolution of `frontend/styles.css` left a missing brace and the markers in; the tests do not read CSS, so a headless Edge check of the computed styles was added before pushing.
- Next: submit for evaluation again and record the score here.
