# Decision Log

One-page log of the product, math, technical, and hosting decisions behind **DealLens** (Track 1: Investor Marketplace).

## The user and the problem, in my own words

Maya buys houses either to renovate and resell (Flip) or to renovate/hold and rent (Buy-and-Hold / BRRRR). She gets ~40 listings a week and has 10 minutes between meetings — often on her phone — to pick the 3 worth walking. Success means opening the app, knowing which 3 to look at first in 30 seconds, tracing every number back to an explicit assumption, and trusting that bad vendor data won't sneak a trap into her Top 3.

## Five decisions I made

1. **Decision (Product): Separate Flip, Buy-and-Hold, and BRRRR tracks with Stage-1 non-compensatory pass/fail gates.**
   - **Options:** Single blended weighted score vs. separate strategy tracks with hard pass/fail gates.
   - **Why:** What makes a great Flip (deep margin, fast turn, resale spread) is different from a great rental (monthly cash flow, DSCR, sustainable CapEx). A single blended score lets strong rent hide negative flip profit or vice versa. Hard gates + a 4-tier funnel (`PASS` / `WATCHLIST` / `REJECTED` / `QUARANTINED`) let Maya skip junk immediately.

2. **Decision (Data / Product): Quarantine non-residential USPS PO-Box ZIPs with the 2026 U.S. Census ZCTA master (`33,791` ZCTAs), PLUS add a 1-click Soft ZIP Warning toggle.**
   - **Options:** Ignore ZIP validity vs. hard-quarantine only vs. hard-quarantine default with a visible Soft ZIP toggle.
   - **Why:** 13 of the 30 synthetic seed listings use PO-Box-only ZIPs: **11 emit `NON_ZCTA_ZIP`** (8 Active/New + 3 Pending: `P012`, `P025`, `P028`) and **2 Active rows (`P002`, `P003`) emit `NON_RESIDENTIAL_ZIP`**. In real life those are data errors that kill due diligence. Adding a slim **11 PO-Box ZIPs held back** banner with **`Review anyway`** / **`Restore filter`** explains why they were blocked and lets evaluators test scoring them with a confidence penalty instead.

3. **Decision (Technical / Math): BayesGate v2 (*Bayesian Gated Multi-Track Underwriting Engine*) scale-invariant Flip scoring + fixed anchors (strict IIA).**
   - **Options:** Batch min-max weighted sum vs. unscaled dollar anchors (v1) vs. fixed scale-invariant anchors with one-sided Bayesian Winner's-Curse ARV shrinkage (v2).
   - **Why:** Batch min-max reshuffles the Top 3 whenever a junk outlier arrives (`48/52` weeks in simulation). v1's dollar Flip anchors over-scored expensive thin-margin house `P007`. v2 anchors on `Margin_ARV [10%, 26%]`, `EAR_+30d [25%, 250%]`, and `P(NFP >= max($30k, 10% ARV)) [10%, 85%]` after shrinking high unverified spreads toward a `17%` prior (`σ = 8%`). Result: `0/52` IIA reversals and `P004`/`P011` correctly outrank `P007`.

4. **Decision (Technical): Keep the verified Python engine on FastAPI instead of rewriting it in TypeScript.**
   - **Options:** Rewrite underwriting/MC in TypeScript for a single Next.js app vs. deploy Vite + React alongside FastAPI via Vercel Services.
   - **Why:** Our `23/23` formal proofs (`Z3`, `SymPy`, `Hypothesis`) and `52-week` simulator target the exact Python `engine.py`. Keeping Python as the single source of truth eliminates translation drift and runs full `numpy`/`scipy` Monte Carlo (`n=2,000`) in ~200–400 ms per full inbox and ~25 ms per live stress test.

5. **Decision (Hosting): Vercel Services (`Vite` + `FastAPI`) + Neon Postgres Free (`free_v3`), zero login wall.**
   - **Options:** Local SQLite / JSON (fails persistence across redeploys), Railway/Render + Supabase, or Vercel Services + Vercel Marketplace Neon Postgres Free.
   - **Why:** Single atomic deployment (`$0/mo`), automatic `DATABASE_URL` provisioning, zero login friction for evaluators, and real Postgres durability (`listings`, `app_settings`, `ranking_cache`) across refreshes and redeploys.

## Assumptions

- **Seed data:** Used the 30 listings in `intern-build-challenge/data/properties.csv` verbatim (no invented rows in default state). Users can upload/append their own CSVs or add listings.
- **Estimates are noisy:** ARV, rehab, and rent are treated as uncertain inputs, not facts. Unverified feeds (`Partner Feed` / `Legacy System`) receive wider Monte Carlo variance and one-sided spread shrinkage.
- **Default financing:** 75% LTV / 7.25% / 30-yr permanent loan; 85% LTC / 75% ARV cap / 10.5% / 2 pts bridge loan; $250/mo imputed HOA on attached units missing HOA. All visible in the Assumptions drawer and toggleable (Levered vs. All-Cash, Verified Comps).
- **If an assumption is wrong:** If Maya buys all-cash or gets a contractor bid / appraisal, she toggles **All-Cash** or saves **Verified ARV / Verified Rent / HOA** in the deal drawer and the inbox re-ranks instantly.

## What I cut

- **User accounts / auth / multi-tenancy:** Evaluators shouldn't hit a login wall on a 10-minute review. One shared Postgres workspace with a **Reset Demo Listings** button hits the brief cleanly.
- **Live MLS / Zillow / RentCast API scraping:** Unreliable, rate-limited, and requires paid keys. CSV upload + verified comp overrides work anywhere.
- **Inline formula dumps & AI prose summaries:** Deterministic explanations traced to visible constants are strictly more trustworthy than LLM prose that might hallucinate a dollar amount, and replacing inline card formula accordions with tap-friendly **`(i)`** plain-English glossary sheets (`InfoTip`) keeps mobile triage minimal while full breakdowns stay one tap away.

## What broke

- **Relative paths after moving tests into `apps/api/tests/`:** `test_ranker.py` and `simulate_unseen.py` resolved `data/` and `reference/` from `parent` instead of `parent.parent`. Fixed immediately and re-verified `8/8` + `23/23`.
- **macOS Python `urllib` SSL certificate check:** Live smoke test initially failed on local Python's missing cert bundle; switched to `curl` (macOS Keychain) and confirmed HTTP 200 across all 8 API checks.
- **Vercel deploy:** Succeeded on the first attempt (`Ready in 34s`) with `db: "postgres"`, 48/48 HTTP 200 browser requests, and zero console errors. Earlier in engine development, static formal audit caught negative `repair_estimate` / `beds` / `baths` holes and levered all-cash MC shocks — all patched before building the web app.

## Hosting and cost

- **Host:** Vercel Hobby (`frontend` Vite SPA + `backend` FastAPI Python 3.12 Function via Vercel Services Beta).
- **Database:** Neon Postgres Free (`free_v3`, region `iad1`) connected via Vercel Marketplace (`psycopg` v3 autocommit connections).
- **Current cost:** **`$0/month`**.
- **What breaks first at 1,000 users tomorrow:** (1) Shared workspace collisions (no user/tenant `workspace_id` isolation or auth); (2) synchronous single-row `ranking_cache` invalidation on every write + Neon free-tier compute CU-hours/connection caps under concurrent bursts; (3) cold starts + CPU budget if users hammer `n_mc=10,000` simultaneously.

## If I had one more week

1. **Auth + per-user workspaces (Clerk or Neon Auth + `workspace_id`):** Fix shared-state collisions first so multiple investors can safely maintain private shortlists, assumptions, and uploaded feeds.
2. **Async job queue + real property/tax API adapters:** Move large CSV imports (`1,000+` rows) and county tax/HUD FMR/ZCTA refreshes onto background Vercel Queues/Schedules with timestamped provenance badges.
3. **Portfolio tracking & post-close calibration:** Record actual closed rehab, ARV, rent, and hold days against initial estimates so the Bayesian prior (`μ=17%`, `σ=8%`) self-calibrates to Maya's own deals.
