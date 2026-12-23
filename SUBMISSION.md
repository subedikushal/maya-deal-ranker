# Submission Checklist — Track 1: Investor Marketplace

- [x] **Name:** Kushal Subedi
- [x] **Email:** subedikushal@proton.me
- [x] **Affiliation:** PhD Student in Computer Science, Kennesaw State University (Georgia, US)
- [x] **Website:** https://ksubedi.com.np/
- [x] **Resume URL:** https://ksubedi.com.np/resume/ (Direct PDF: https://ksubedi.com.np/resume.pdf)
- [x] **LinkedIn profile URL:** https://www.linkedin.com/in/subedikushal/
- [x] **GitHub profile URL:** https://github.com/subedikushal
- [x] **Track number and name:** Track 1 — Investor Marketplace
- [x] **Deployed URL (no login wall):** https://maya-deal-ranker.vercel.app
- [x] **Demo login:** None required (open workspace; use **Assumptions → Reset Workspace** anytime to restore the 30 clean seed listings)
- [x] **Repo URL (public):** https://github.com/subedikushal/maya-deal-ranker
- [ ] **Video walkthrough URL (3 to 5 minutes):** `[FILL IN: Unlisted YouTube / Loom URL]`
- [x] **AI interaction history:** [`ai-history/antigravity_transcript.md`](ai-history/antigravity_transcript.md) (sanitized full Antigravity transcript)
- [x] **AI log in the repo:** [`AI_LOG.md`](AI_LOG.md)
- [x] **Decision log in the repo:** [`DECISION_LOG.md`](DECISION_LOG.md)
- [x] **Start and end time of the 24 hours (with timezone):** `2026-12-23 12:41 CST – 2026-12-23 16:50 CST` (1 hour before session start through final frontend/UX commit `94a241e`)
- [x] **Roughly how many hours actually worked:** `~4 hours`

---

## 4-Minute Video Walkthrough Script

Record your screen live on **https://maya-deal-ranker.vercel.app** (resize to mobile briefly at the end).

### 1. The user & problem (0:00 – 0:30)
> "I picked Track 1, Investor Marketplace. Maya gets around 40 property listings a week and only has 10 minutes between meetings — often on her phone — to pick the 3 worth walking. Spreadsheets bury the math, mix up flips with rentals, and let bad vendor data sneak traps to the top. I built **DealLens** so she opens the URL and knows where to look in 30 seconds, with every number traceable to an assumption."

### 2. Core flow live on the deployed URL (0:30 – 2:15)
- **Show Top 3 above the fold:** Point out the **3-pick shortlist bar** (`Your 3-Pick Shortlist (N / 3)`) and `#1 P021` (Buy & Hold, 86.9), `#2 P004` (Buy & Hold, 69.6), and `#3 P023` (Flip, CONDITIONAL, 55.0) — mention the plain-English **verdict** & 1-line investor takeaway, the **Data Trust** badge (e.g., `Good` / `Strong` instead of raw `γ`), and the collapsible **"Show score math"** toggle showing each `0–100` sub-score.
- **Click the amber PO-Box banner:** Explain that 11 seed listings trigger `NON_ZCTA_ZIP` quarantine via the real **2026 U.S. Census ZCTA master (`33,791` ZCTAs)** (13 total non-ZCTA rows including 2 already Pending). Toggle **Switch to Soft ZIP Warning** → watch Pass jump from `8 → 9` → restore **Strict 2026 ZCTA Gate**. Point out the **Sort By** dropdown and funnel collapse summary in the deal list.
- **Click Inspect Deal on `#1 P021`:** Show the plain-English verdict & ranking explanation, Stage-1 gates across **Buy & Hold / Flip / BRRRR**, switch to **Flip**, point out Dallas county tax (`2.15%`), raw ARV (`$360k`) → **Bayesian shrunk ARV** (`$284k`), and Monte Carlo `P10 / P50 / P90`.
- **Tap quick `+20% Repairs` live:** Use the 1-tap **`+20% Repairs`** stress-test button near the top of the drawer — watch Flip NFP drop from `$93,739 → $86,829` (`−$6,910`) in ~20 ms. Explain you can also save **Verified ARV / Rent** overrides straight to Postgres to re-rank the inbox.
- **Show persistence & Compare:** Star `#2 P004`, save a quick note, **hit browser refresh**, and show both survived in **Neon Postgres**. Open **Compare** to show emerald-highlighted side-by-side metrics. Briefly toggle mobile width to show single-column phone layout.

### 3. One decision I'm proud of & one thing I cut (2:15 – 3:00)
> "The decision I'm proudest of is powering DealLens with **BayesGate v2** (*Bayesian Gated Multi-Track Underwriting Engine*) — keeping **separate strategy tracks with Stage-1 non-compensatory gates and fixed IIA-safe anchors**, plus running the exact `23/23` formally verified Python engine (`Z3`, `SymPy`, `Hypothesis`) in production on FastAPI via Vercel Services instead of rewriting it in TypeScript. In our 52-week oracle simulation on 2,080 unseen listings, adding a single junk decoy reversed min-max rankings 92% of the time vs. **0%** for BayesGate v2, and BayesGate v2 cut blowups in half versus the 70%-Rule (11.0% vs 22.4%)."
> "What I cut deliberately: **auth/login walls, live MLS scraping, and LLM prose summaries** — evaluators should click in with zero friction, and deterministic math explanations never hallucinate a dollar amount."

### 4. One place the AI was wrong & how I caught it (3:00 – 3:45)
> "Three great catches: during our multi-agent debate, the math verifier caught Georgia millage at `40.64` instead of `40.909` and a double-charged transfer tax. Later, formal verification caught that a negative `repair_estimate` could actually fabricate phantom profit. And when I cross-compared against a Claude prototype, we noticed our v1 unscaled dollar Flip anchors biased expensive thin-margin `P007` (`#3`) over stronger-margin `P004` (`#5`) and `P011` (`#6`). Upgrading to **BayesGate v2**'s scale-invariant `Margin_ARV`, raised `EAR_+30d` cap, and Bayesian `P(NFP >= Hurdle)` fixed that completely."

### 5. What I would build next (3:45 – 4:15)
> "With one more week: first, **auth and per-user Postgres workspaces** so multiple investors don't share one board; second, **async CSV ingestion and scheduled tax/FMR/ZCTA refreshes**; and third, **post-close feedback tracking** so the Bayesian spread prior calibrates itself to Maya's actual realized rehabs and ARVs."
