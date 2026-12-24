# AI Log

One-page summary of how I used AI to design, verify, build, and ship **DealLens** (Track 1).

## Tools I used

- **Google Antigravity (Gemini Neon XHigh & Gemini Helium XHigh):** Multi-agent `/swarm` debate to design the underwriting framework, initial Python engine implementation (`bayesgate-v2`), 2026 Census ZCTA audit, 3-layer formal verification (`Z3` + `SymPy` + `Hypothesis`), 52-week oracle simulation, and the FastAPI + Vite/React + Neon Postgres web app and live Vercel deployment.
- **Claude (read-only cross-model comparison):** I compared my initial v1 rankings against a separate Claude ranking prototype on the exact same `properties.csv` to diagnose disagreement and surface blind spots before building **BayesGate v2** (*Bayesian Gated Multi-Track Underwriting Engine*).

## Three prompts that mattered

1. **Multi-agent underwriting debate (`/swarm`):** Framed Maya's exact problem (40 weekly listings, 10 minutes, Flip vs. Buy-and-Hold, parking-lot phone UX) and spawned separate specialists (`flip-underwriter`, `rental-analyst`, `quant-ranker`, `ux-trust`, `math-verifier`) to challenge each other's formulas before writing app code. *Outcome:* Produced the 4-stage pipeline, non-compensatory gates, and separate Flip/BH/BRRRR tracks.
2. **Cross-model comparison + BayesGate v2 upgrade (`/swarm`):** *"Check the claude-ranking algorithm in maya-ranking and analyse why that algorithm has different ranking than yours."* → *"replacing our unscaled dollar Flip anchors with margin-over-hurdle / Bayesian P(NFP >= Hurdle) and raising the EAR_+30d saturation cap would fix the P007 thin-margin bias..."* *Outcome:* Replaced dollar anchors with scale-invariant `Margin_ARV [10%, 26%]`, raised `EAR_+30d` cap from `60%` to `250%`, added one-sided Bayesian spread shrinkage, and benchmarked **BayesGate v2** in a 52-week oracle simulator (`2,080` unseen listings).
3. **Formal verification & full-stack shipping:** *"Now, do formal verification of our algorithm."* followed by shipping Track 1 end-to-end with Neon Postgres persistence and zero login wall. *Outcome:* Caught real input-domain bugs before building the UI and proved `23/23` obligations over the exact Python engine running in production.

## Where the AI was wrong

Multiple real mistakes were caught during debate, formal verification, and cross-model comparison:

- **Tax & cash-cost errors in Phase 2 debate (`math-verifier` caught):** Georgia millage was cited as `40.64` instead of `40.909` (`1.63636%`), Georgia's `0.10%` transfer tax was double-charged on both buy and sell instead of sell-only, and `P001`'s BRRRR **Peak Cash** was understated (`$42,783` vs. `$44,836.85`, `$2,053.85` short; `C_pre` was `$47,938.46`). All fixed before production code.
- **Unvalidated input holes in `engine.py` (formal audit caught):** Negative `repair_estimate` values subtracted from total project cost and fabricated phantom profit; negative `beds`/`baths` bypassed Stage 0; and `--all-cash` Monte Carlo still applied levered bridge/perm debt shocks. Fixed with `INVALID_REPAIR_ESTIMATE`, `INVALID_BEDS_BATHS`, `max(0.0, ...)` clamps, and a `levered` flag in `mc_simulate_property`.
- **Unscaled Flip dollar anchors in v1 (Claude comparison caught):** Anchoring Flip utility on raw `$20k–$75k` profit and capping `EAR_+30d` at `60%` rewarded expensive thin-margin house `P007` (`#3`) over higher-margin `P004` (`#5`) and `P011` (`#6`). BayesGate v2 flipped that cleanly: `P004` moved to `#2`, `P011` to `#5`, and `P007` dropped to `#7`.
- **Path & SSL assumptions during packaging:** Copied test scripts assumed `ROOT = Path(__file__).parent` after moving into `apps/api/tests/` (updated to `.parent.parent`), and macOS Python `urllib` lacked root CAs during smoke testing (switched live checks to `curl` using macOS Keychain).

## How I verified the work

- **Formal proofs (`23/23 PASS`):** `Z3 5.5.0` universal `unsat` proofs (13 theorems including **T13** on Bayesian shrinkage monotonicity and proportional Flip scale invariance + `sat` counterexample refuting min-max normalization), `SymPy 1.14.0` exact symbolic identities (5 proofs), and `Hypothesis 6.177.3` fuzzing over 990 adversarial/random inputs executing real `engine.py`.
- **52-week oracle simulation (`2,080` unseen listings):** Strictly zero-leakage benchmark across 10 unseen metros and 4 macro regimes (deterministic SHA-256 `a4b716fe6233ac26017513ff3901587b3e8b8b10d0afcaca0b6610df69cf4f1a`). BayesGate v2 beat Naive 70%-Rule, Naive 1%-Rule, and Min-Max Weighted Sum with paired Wilcoxon `p <= 0.0005` on weekly value and `0/52` IIA reversals vs. `48/52` for min-max.
- **Automated backend/engine tests:** `pytest tests/test_api.py` (`6/6 PASS`) and `tests/test_ranker.py` (`8/8 PASS`).
- **Live deployed browser & DB verification:** Checked `https://maya-deal-ranker.vercel.app` end-to-end on desktop (`1280×800`) and mobile (`390×844`) after the minimal mobile-first redesign — `0` console errors, `0` failed requests, `0` horizontal overflow on doc/header/52-week trust table, shortlist star + investor notes survived hard reload in real **Neon Postgres**, `+20% Repairs` shock updated `Base vs Stressed` live, PO-Box ZIP toggle (`Review anyway` → `Restore filter`) switched `8 → 9 → 8` viable deals, and `export.csv` returned clean zero-`NaN` output.

## What I did without AI

- Chose **Track 1**, selected the standalone repo + Vercel Services + Neon Postgres Free architecture, and decided to keep the workspace open (no login wall) with a Soft ZIP toggle for evaluators.
- Directed the cross-model comparison against the Claude prototype and pushed for upgrading v1 into **BayesGate v2** rather than stopping at the first passing spreadsheet/CSV script.
- Rejected blindly trusting AI outputs by requiring formal proofs, unseen-data simulation, and live end-to-end persistence testing. I would not trust AI on a team to invent tax rules, silently change ranking anchors, or deploy database persistence without deterministic tests and independent verification.

## Full history

Sanitized session transcript (all user prompts, assistant milestones, and tool calls, secret-scanned):  
[`ai-history/antigravity_transcript.md`](ai-history/antigravity_transcript.md)
