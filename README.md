# DealLens — Maya's Investor Deal Ranker

A mobile-first real estate underwriting and ranking app powered by **BayesGate v2** (*Bayesian Gated Multi-Track Underwriting Engine*) that helps Maya narrow ~40 weekly property listings down to the **top 3 worth inspecting first** in under 30 seconds — with transparent Flip, Buy-and-Hold, and BRRRR math, live stress testing, and persistent Postgres shortlists.

**Author:** Kushal Subedi — PhD Student in Computer Science, Kennesaw State University (Georgia, US)  
**Contact & Profile:** [subedikushal@proton.me](mailto:subedikushal@proton.me) · [Website](https://ksubedi.com.np/) · [Resume](https://ksubedi.com.np/resume/) ([PDF](https://ksubedi.com.np/resume.pdf)) · [LinkedIn](https://www.linkedin.com/in/subedikushal/) · [GitHub](https://github.com/subedikushal)  
**Live URL:** https://maya-deal-ranker.vercel.app  
**Track:** Track 1 — Investor Marketplace  
**Repo URL:** https://github.com/subedikushal/maya-deal-ranker  
**Video walkthrough:** `[FILL IN: 3-5 min Loom / Unlisted YouTube URL]`

---

## The problem

Maya receives ~40 listings a week and has 10 minutes between meetings to pick the 3 worth a closer look. Evaluating Flip vs. Buy-and-Hold vs. BRRRR deals inside a spreadsheet is slow, hides bad data (PO-Box ZIPs, missing HOAs, understated repairs, inflated AVM comps), and buries the assumptions driving each number.

## What I built

Open https://maya-deal-ranker.vercel.app (no login required):

1. **Top 3 Above the Fold (30-second triage):** Immediately highlights the Top 3 `PASS` deals (`#1 P021 Buy & Hold`, `#2 P004 Buy & Hold`, `#3 P023 Flip [CONDITIONAL]`) with strategy pills, confidence meter (`C` and multiplier `γ`), 3 key metrics, and a 1-line formula breakdown showing exactly how each score was built.
2. **Actionable Data-Integrity Banner:** Automatically flags synthetic non-residential USPS PO-Box ZIPs via the **2026 U.S. Census ZCTA master (`33,791` ZCTAs)** — in Strict mode, 11 of the 13 non-ZCTA seed rows trigger `NON_ZCTA_ZIP` quarantine (the other 2 are already quarantined as Pending). Tap **Switch to Soft ZIP Warning** to score them with a confidence penalty instead.
3. **Fast Funnel Narrowing & Search:** Filter across `Pass`, `Shortlist`, `Watchlist`, `Rejected`, `Quarantined`, or `All`, plus strategy chips and search. Designed as a clean table on desktop and single-column touch cards on mobile.
4. **Under-1-Minute Deal Audit Drawer:** Click **Inspect Deal** on any listing to see plain-English ranking explanation, Stage-1 non-compensatory pass/fail gates, itemized **Flip**, **Buy & Hold**, and **BRRRR** waterfalls (county non-homestead tax rates, HOA imputation, bridge/perm debt), raw vs. **Bayesian shrunk ARV**, Monte Carlo `P10 / P50 / P90` + `CVaR95`, and break-even cushions.
5. **Live Sensitivity & Verified Comp Lab:** One-tap presets (`+20% Repairs`, `−10% ARV`, `+1.5% Rates`, `+30d Hold`, `All-Cash`) plus sliders and `Verified ARV` / `Verified Rent` / `HOA` overrides that hit the real Python engine (`POST /api/listings/{id}/simulate`) in ~25 ms. Save verified comps to Neon Postgres to tighten uncertainty and re-rank the whole inbox.
6. **Persistent Shortlist, Notes, Compare & CSV Import/Export:** Star deals, write investor notes, compare 2–4 properties side by side, toggle global Levered vs. All-Cash or Strict vs. Soft ZCTA, add single listings or upload/paste CSVs, export the 94-column ranked CSV, or reset to the 30 seed listings.

## Key decisions

Full details in [DECISION_LOG.md](DECISION_LOG.md). Top three:

1. **Three separate strategy tracks + Stage-1 non-compensatory gates:** A Flip, Buy-and-Hold, and BRRRR cannot share one blended score. Bad debt coverage or missing margin cannot be offset by high points elsewhere.
2. **Scale-invariant Bayesian Flip scoring + fixed anchors (strict IIA):** Unscaled dollar Flip anchors biased thin-margin big houses. BayesGate v2 uses `Margin_ARV [10%, 26%]`, raised-cap `EAR_+30d [25%, 250%]`, and one-sided Bayesian Winner's-Curse `P(NFP >= max($30k, 10% ARV))`, keeping fixed anchors so junk listings never reshuffle the Top 3 (`0/52` IIA rank reversals vs. `48/52` for min-max weighted sum).
3. **Keep the verified Python engine on FastAPI (Vercel Services) + Neon Postgres:** Avoids rewriting 1,500+ lines of audited math in TypeScript so the exact `23/23` formally verified code runs in production at **`$0/mo`**.

## Architecture

```
Browser (Desktop / Mobile, Vite + React 19 + TypeScript + Tailwind v4)
   │  /api/*                                      /*
   ▼                                              ▼
Vercel Services (single deployment, hobby plan, $0/mo)
   ├─ backend: FastAPI (Python 3.12) + BayesGate v2 engine (`engine.py`, `market_data.py`, `zcta_2026.txt`)
   │     └─ psycopg v3 (per-request autocommit) ──► Neon Postgres Free (`free_v3`, iad1, $0/mo)
   │           Tables: `listings`, `app_settings`, `ranking_cache`
   └─ frontend: Vite static SPA (`dist/`)
```

- **Monthly hosting cost at this scale:** **`$0/mo`** (Vercel Hobby + Neon Postgres `free_v3`).
- **Auto-seed:** Empty `listings` table automatically seeds from the 30 challenge listings in `apps/api/data/properties.csv`.
- **No login wall:** Open evaluator workspace; all shortlist stars, notes, verified comps, custom listings, and assumption toggles persist in Neon Postgres across refreshes and redeploys.

## Running locally

Prerequisites: Python 3.12+, `uv` (or `pip`), Node.js 20+.

```bash
git clone https://github.com/subedikushal/maya-deal-ranker.git
cd maya-deal-ranker

# 1. Backend setup & tests (uses isolated SQLite via TEST_SQLITE_PATH for dev/tests)
cd apps/api
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt -r requirements-dev.txt

# 2. Run API locally (set DATABASE_URL for Neon Postgres, or TEST_SQLITE_PATH for local SQLite)
TEST_SQLITE_PATH=./local_dev.sqlite3 PYTHONPATH=. .venv/bin/uvicorn main:app --reload --port 8000

# 3. Frontend (in a second terminal)
cd apps/web
npm install
npm run dev
# Open http://localhost:5173 (proxies /api -> http://127.0.0.1:8000)
```

Environment variables (names only — never commit values):
- `DATABASE_URL` — Neon Postgres connection string (required in production; auto-injected by the Vercel Neon Marketplace integration).
- `POSTGRES_URL` / `DATABASE_URL_POOLED` — optional fallback Postgres URL names checked by `db.py`.
- `TEST_SQLITE_PATH` — optional local SQLite file path used strictly for local development and `pytest`.

## Tests & Verification

```bash
cd apps/api

# Generate sample ranked CSV outputs used by test_ranker.py
PYTHONPATH=. .venv/bin/python rank_properties.py data/sample_input_3.csv output/ranked_sample_3.csv --quiet
PYTHONPATH=. .venv/bin/python rank_properties.py data/sample_input_40.csv output/ranked_sample_40.csv --quiet
PYTHONPATH=. .venv/bin/python rank_properties.py data/properties.csv output/properties_ranked.csv --quiet

# 1. FastAPI + Persistence + Sensitivity integration tests (6/6 PASS)
PYTHONPATH=. .venv/bin/pytest tests/test_api.py -v

# 2. Engine regression, ZCTA, parity, IIA & v2 tests (8/8 PASS)
PYTHONPATH=. .venv/bin/python tests/test_ranker.py

# 3. 3-Layer Formal Verification: 13 Z3 SMT + 5 SymPy + 5 Hypothesis (23/23 PASS)
PYTHONPATH=. .venv/bin/python tests/formal_verify.py --json output/formal_verification.json

# 4. 52-Week Latent Ground-Truth Oracle Simulation (2,080 unseen listings)
PYTHONPATH=. .venv/bin/python tests/simulate_unseen.py
```

Detailed reports:
- [docs/FORMAL_VERIFICATION.md](docs/FORMAL_VERIFICATION.md) — 23/23 Z3, SymPy & Hypothesis proofs.
- [docs/SIMULATION_REPORT.md](docs/SIMULATION_REPORT.md) — 52-week oracle benchmark (`62.6%` win / `11.0%` blowup vs. `56.4%` / `22.4%` for 70%-Rule, `p <= 0.0005`).
- [docs/SOLUTION_REPORT.md](docs/SOLUTION_REPORT.md) — original multi-agent debate & research document.

## AI usage

- [AI_LOG.md](AI_LOG.md) — one-page log of tools, prompts that mattered, concrete AI mistakes caught, and verification.
- [ai-history/antigravity_transcript.md](ai-history/antigravity_transcript.md) — sanitized exported transcript from the full Antigravity session.

## Known limitations

- **Shared single workspace (no auth):** Anyone with the URL shares the same Neon Postgres shortlist, notes, and listings (deliberate choice to avoid a login wall for evaluators; resettable via **Assumptions → Reset Workspace**).
- **Synthetic market lookups:** Exact county tax/insurance/FMR profiles exist for 10 major metros; unseen cities fall back to state non-homestead defaults (`STATE_DEFAULT`, `pi = 0.05`).
- **Static ZCTA vintage:** `zcta_2026.txt` reflects the 2026 U.S. Census Gazetteer (`ALAND > 0`); brand-new postal splits can lag up to 12 months.
- **No live MLS / paid AVM feed:** Estimates come from CSV/user input, though verified comp overrides tighten Monte Carlo variance immediately.
- **Rate/hold shift approximation in Sensitivity Lab:** In `/api/listings/{id}/simulate`, `repair_shock_pct` and `arv_shock_pct` re-run full Monte Carlo; `rate_shock_bps` and `hold_delay_days` shift the MC distribution analytically via deterministic delta for fast interactive response (~25 ms).
- **Vercel Services Beta:** Configured via `services` in `vercel.json` (Beta on Vercel). If Services config changes, the FastAPI app can also deploy standalone behind `/api/index.py`.
