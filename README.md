# Global Data Science Challenge 2026

**Author:** Reimeena747 (Lead Developer)  
**Team Contributions:** Business Analyst, Data Engineer, Architect, Tester, Code Reviewer — see `.kiro/steering/squad.md` for role definitions

## Ocean Protection Gap Intelligence

This repository contains all tutorial materials, starter code, and solution artifacts for Capgemini's GDSC 2026 challenge — building an ocean protection gap intelligence backend and portfolio frontend.

## Repository Structure

| Path | Contents |
|------|----------|
| `solution/` | Main backend (FastAPI), frontend (HTML/JS), scripts, tutorials, and sample data |
| `github-portfolio/` | Ocean Protection Gap Intelligence portfolio demo |
| `demo_video/` | Recorded demo videos and reference assets |
| `images/` | Tutorial screenshots and diagrams |
| `sample_data/` | Toy GeoJSON datasets used in tutorials |
| `showcase/` | Project journey write-ups and architecture diagrams |

## Tutorials

- **Tutorial 0:** Before you start
- **Tutorial 1:** Account setup
- **Tutorial 2:** Kiro Installation
- **Tutorial 3:** Understanding the data
- **Tutorial 4:** Starter solution code commit
- **Tutorial 5:** Deploying ECS
- **Tutorial 6:** MCP server Business Agent

## Getting Started

1. Clone this repository
2. Review `solution/README.md` or `solution/docs/setup.md` for backend setup
3. Review `github-portfolio/README.md` for portfolio demo setup
4. Follow the tutorial notebooks in order

## Secrets

- `solution/.env` is **git-ignored** and must be created locally with your own `GFW_API_TOKEN`.
- The sample `.env.example` in `github-portfolio/` is safe to commit.

## License

This project is for educational purposes as part of Capgemini GDSC 2026.

## Reproducible Demo

Raw datasets are deliberately excluded from this repository (size and licensing). Two safe paths:

### Synthetic portfolio demo (no external data)
```powershell
cd github-portfolio\ocean-protection-gap-intelligence
python scripts/run_portfolio_demo.py --port 8000
# Opens http://127.0.0.1:8000 — all shapes/figures are fabricated for demonstration
```
Builds from `tutorials/sample_data/toy_protected_areas.geojson` and `toy_important_areas.geojson` only. Uses the real API and map architecture without claim of real marine evidence.

### What works without raw data (solution app)
- App starts; `/health` returns 200; `/` serves the map page.
- `/api/upload` accepts GeoJSON.
- Data endpoints return 503/500 with clear build hints (designed graceful state).

## AI Evaluation (Model Grounding & Risk)

The chat agent (Amazon Bedrock) is wrapped by deterministic rules, guardrails, and numerical grounding. Representative questions and expected behaviour:

| Question | Expected | Common failure (pre-fix) |
|---|---|---|
| `Where does Fiji rank?` | Fiji's rank among countries by protection | Returns top 5, world totals, or single country |
| `Is Fiji more protected than Tonga?` | Direct comparison with figures | Gives world totals, or group of countries |
| `How much of Australia's important areas is not protected?` | Unprotected share (%) for Australia | Leads with world totals; misses unprotected share |
| `Filter by Fiji` | Sets the country filter | Does nothing, or sets wrong filter |
| `Zoom in two levels` | Increments zoom by 2 | Increments by 1 only |
| `Zoom in on the Great Barrier Reef and highlight it` | Zooms + highlights | Zooms one level, no highlight |

**Grounding checks:** Numeric outputs compared against `country_stats.json` and gap files; scale words accepted (93% ↔ 93); geometry validity counts must match invalid-shapes count (93 flagged).

**Risk controls:** Input guardrails block prompt-injection phrases; model replies with links/markdown/overlong text are replaced; Bedrock call is skipped in `CHAT_AGENT_ENABLED=false` mode (rules fallback used).

**Evaluation run (rules-only, week 4 data):** 31/31 criteria pass, 104/104 cases pass on both `/api/chat` and `/agents/ask`. See `scripts/eval_chat.py` and `docs/evaluation/`.

**Licence note:** This project is for educational purposes as part of Capgemini GDSC 2026. The public edition runs on six fabricated polygons and makes no claim to reproduce genuine marine evidence.