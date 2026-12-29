# Squad log

One line per change to the agent squad: what went wrong or was missing, and what was
changed. The method is in `.kiro/steering/squad.md` ("Keep it working"). Add a line
every time an agent gets something wrong, and note whether the fix helped next time.

| Date | Agent | What went wrong or was missing | Change |
|---|---|---|---|
| 20 Nov 2026 | all | Squad created (5 agents) | `.kiro/agents/` and `squad.md` added. Not yet tried on this repo. |
| 26 Nov 2026 | tester (found by the team) | Week 4 extras had bugs only real mouse clicks showed (Ctrl-click multi-select, share link with a country kept the national fit, glossary search state) | Fixed in code; the tester report is `backend/tests/MANUAL_week4_extras_report.md`. Lesson: the tester must use real mouse events, not only API calls (see `tester.md`). |
| 26 Nov 2026 | hook | `tests-after-task.json` used the trigger `PostTaskExecution`, which is not a valid name, so the test gate probably never ran | Changed to `PostTaskExec`. Not yet seen to fire. |
| 26 Nov 2026 | all | Every agent was told to read `docs/status.md` first. It is over 30,000 characters and truncates, so agents would work from stale context | Agents now read the newest dated sections and the part about their area. |
| 26 Nov 2026 | developer, tester, code-reviewer | No agent was told to write tests or run the suite, although `quality.md` requires unit tests, hypothesis property tests (at least 100 examples) and exact pytest counts | Quality bar added to all three. The tester may add tests under `backend/tests/` and `scripts/tests/`. |
| 26 Nov 2026 | code-reviewer | Security checklist (`security-review.md`) was not used by any runnable agent | Reviewer applies the 10 items and needs items 1, 2, 3, 5, 7 and 10 to pass. |
| 26 Nov 2026 | business-analyst | The requirements sync script was not connected to the BA | BA runs `scripts/sync_requirements.py --dry-run` and puts the result in the brief. Added the shell tool. |
| 26 Nov 2026 | squad | Two overlapping definitions: 5 runnable agents and a 9-role "build swarm" in `agents.md`. Data builds, release checks and frontend checks had no owner | Added `data-engineer` and `devops`. `agents.md` now maps the 9 roles onto the 7 agents; `squad.md` has a "which agents for which work" section. Frontend accessibility checklist added to the developer. |
| 26 Nov 2026 | business-analyst, squad | Three trackers disagreed (`requirements-status.json`, `docs/requirements-checklist.md`, the top of `docs/status.md`) and nothing said which open items were blocked | `docs/requirements-checklist.md` removed (in git history); the JSON is the single source (optional `blocked_by` field, `docs/contracts.md`); new read-only `scripts/open_work.py` with tests in `scripts/tests/test_open_work.py`; BA "what's next" mode; "Next up" block at the top of `docs/status.md`. |

## Still to show
- A full run of the flow on one real change (week 5 requirements are due 28 Nov): BA brief,
  design, build, test report, review, with the files in `docs/requirements/`, `docs/design/`,
  `docs/testing/` and `docs/reviews/`. None of these folders exist yet.
- The hook firing after a spec task.
- Time or defects saved, with numbers, for the final presentation.

| 26 Nov 2026 | all, hook | Agents, `quality.md` and the hook hard-coded `.venv\Scripts\python.exe`, which does not exist on this machine (venv is `..\.venv`); the venv also had FastAPI 0.165.0 instead of the pinned 0.104.1, so 5 route-listing tests failed (suite: 767 passed, 5 failed, 8 skipped) | Agents say `<py>`, defined in `quality.md`; the hook tries `.venv` then `..\.venv`; `docs/setup.md` explains the pin. The venv itself was not changed. |

Result, 26 Nov 2026: after `pip install -r backend/requirements.txt` in `sol_gds\.venv` (FastAPI 0.104.1, pytest 9.2.0, hypothesis 6.170.17) the full suite gave 772 passed, 0 failed, 8 skipped in 89 s. The 5 route-listing failures were the FastAPI version, as suspected.

First real run of the tester agent, 26 Nov 2026, on `w4-well-protected`: it ran the suite (772 passed, 0 failed, 8 skipped), drove the page with real mouse and keyboard events on a fresh server, wrote `docs/testing/milestone-2026-11-21.md`, set the flag to done and listed two small findings. Problem seen: it dated the flag note with the milestone date (2026-11-21) instead of the test date; corrected by hand. Worth adding to `tester.md` if it happens again.

Chat comparison, 27 Nov 2026 (not a squad change, found while investigating the score drop to 44.4; details in `docs/status.md`): rules layer 33 of 38 prompts identical between `81678f5` (best, 58.2) and the current code, agent layer 20 of 20 answered by the agent in both with no errors or timeouts. Two defects found and fixed: a country zoom through the chat did not select (highlight) the country unless the model happened to call a second tool, and the ontology told the agent that ISRA was part of the important areas although it has no data. Second run of the tester agent: chat zoom check in a real browser, report `docs/testing/chat-zoom-highlight-2026-11-27.md`. Problem seen: the suite count changed from 777 to 783 passed with no code change in between; not explained.
