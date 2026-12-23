# Maya's Property Deal-Ranking Solution: Mathematically Grounded, Phone-Ready Triage

**From 40 Weekly Inbox Listings to 3 Defensible Inspections in 10 Minutes — First Focus in 30 Seconds**

| Field | Value |
| :--- | :--- |
| **Artifact** | `docs/maya_property_ranking_solution.md` (Phase 4 Capstone Specification) |
| **Reference Year & Seed** | `2026` · `10,000`-trial correlated Gaussian-copula Monte Carlo (`seed = 42`, per-property CRN) |
| **Default Analytical Basis** | **Pre-Tax, Levered** (`85% P + 100% R₀` bridge capped `75% ARV`, `L_p`-first wire, `10.50%` drawn IO, `2.0 pts`, `$1,500` fee; `75% LTV` 30-yr fixed @ `7.25%`) — global sticky toggle to **All-Cash** |
| **Verified Dataset** | [`data/listings_40.json`](../data/listings_40.json) (`40` listings: `P001`–`P003` verbatim + `P004`–`P040` verified-ZIP testbed) |
| **Verification Code & Output** | [`src/verify_ranking.py`](../src/verify_ranking.py) → [`results/verified_metrics.json`](../results/verified_metrics.json) & [`results/verification_report.md`](../results/verification_report.md) (**`21/21` automated tests PASSED, exit code `0`**) |
| **Reproduce Command** | `python3 src/verify_ranking.py` |

> **Core Capability Boundary:** This system ranks **which 3 listings deserve a closer look this week** — never which houses to buy without walkthroughs, licensed contractor bids, title verification, and local leased/sold comps.

---

## 1. Executive Summary & Maya's 30-Second Answer

Every week, roughly 40 listings land in Maya's inbox while she operates in 10-minute gaps between meetings. Most are overpriced, structurally flawed, or built on noisy automated estimates. Today's spreadsheet fails her because **it treats flips and rentals as the same asset, buries assumptions in cells, and offers no explanation when rankings shift**.

This solution replaces the spreadsheet with a **4-stage, Independence-of-Irrelevant-Alternatives (IIA)-compliant, glass-box triage system** designed for a `~390 px` phone screen in a sunlit parking lot.

### Weekly Batch Funnel (`40` In → `3` To Inspect — Zero Silent Drops)

```text
40 Weekly Listings In
 ├──  8 Quarantined (Stage 0)        → P002, P003, P031, P032, P035, P037, P039, P040
 ├── 15 Rejected (Stage 1 Failed)    → P017–P030, P036 (fail gates & outside Watchlist)
 ├──  3 Negotiation Watchlist        → P014 (62d, -12.9%), P015 (79d, -14.4%), P016 (54d, -19.3%)
 └── 14 Passed Stage 1 (>= 1 track)  → Flip: 10 | Buy-and-Hold: 8 | BRRRR: 1 | Multi-track: 4
      └── TOP 3 TO INSPECT           → #1 P010  ·  #2 P006  ·  #3 P012   (Runner-up #4: P007)
```

*(Exact reconciliation: `8 + 15 + 3 + 14 = 40`. Every excluded property remains 1 tap away in a visible tray with its exact gate failure or data-fix action.)*

### Maya's Top 3 This Week (Natural Diversity — Zero Forced Quotas)

| Rank | ID & Location | Assigned Track *(Also Passes)* | `S_raw` | `C` / `γ(C)` | **`S_adj`** | Headline Decision Metrics *(Levered, Pre-Tax)* | `P10` Tail Floor | Action & `MAO` |
| ---: | :--- | :--- | ---: | :---: | ---: | :--- | :--- | :--- |
| **#1** | **`P010`** · Charlotte, NC `28208` | **`bh`** *(`flip` `74.58`, `brrrr` `85.73`)* | `100.00` | `0.900` / `0.980` | **`98.00`** | **`+$988/mo`** · `16.7%` CoC · `3.10×` NOI DSCR *(BRRRR: `CLID -$2,205` clean `FULL_RECOVERY`, `+$384/mo`)* | **`+$753/mo`** (`0.0%` neg CF) | Call immediately; list `$92k`, Flip MAO `$105.6k` |
| **#2** | **`P006`** · Charlotte, NC `28205` | **`flip`** *(Flip only)* | `94.78` | `1.000` / `1.000` | **`94.78`** | **`+$66,799` NFP** · `14.3%` ARV · `$81.4k` Peak Cash · BE ARV **`-15.3%`** | **`+$43,211`** (`0.9%` loss) | Inspect GC bid; list `$262k`, MAO `$280.6k` (`+7.1%` room) |
| **#3** | **`P012`** · Atlanta, GA `30318` | **`flip`** *(`bh` `58.64`)* | `92.33` | `0.900` / `0.980` | **`90.49`** | **`+$62,953` NFP** · `18.4%` ARV · `$57.0k` Peak Cash · BE ARV **`-19.7%`** | **`+$44,378`** (`0.4%` loss) | Inspect; verify rent `+41.9%` FMR before BH backup; MAO `$208.7k` |
| *#4* | *`P007`* · Indianapolis, IN `46203` | *`bh` (Runner-Up)* | *`87.60`* | *`0.900` / `0.980`* | *`85.85`* | *`+$476/mo` · `11.7%` CoC · `1.80×` NOI DSCR* | *`+$283/mo`* | *Backup call if `#1`–`#3` fall out* |

*(Monte Carlo stability note: all 3 deterministic picks dominate `P(Top-3)` — `P010` `91.9%`, `P006` `72.0%`, `P012` `54.7%` — though `P006` takes `P(Rank #1) = 58.7%` vs `P010` `35.4%` under `R₀`-centered MC; see §7.5 for full explanation.)*

### One-Line Verdicts on Maya's Original Sample Listings (`P001`–`P003`)

- **`P001` (1525 Hickory Ln, Fort Worth, TX `76114` — Valid ZIP, `#12/14`, `CONDITIONAL PICK`, `S_adj = 52.17`):** **High-fragility mirage — do NOT drive blindly.** Raw feed gives `+$402/mo` BH (`+$32,628` Flip; `-$100/mo` unconstrained 75% BRRRR despite `1.39×` lender DSCR), *but* `2bd/3ba` layout, `$12.65/sqft` rehab on a 40-year-old house, and **`+83.4%` rent above `76114` HUD 2BR SAFMR (`$1,450`)** turn realistic stress (`$20/sqft`, `$1,450`) into **`-$426/mo` BH (`99.6%` neg CF)** and **`+$13,425` Flip (`27.1%` loss prob., `P10 -$16,959`)**.
- **`P002` (2716 Willow Ln, Atlanta, GA `30353` — `QUARANTINED`, PO-Box ZIP):** **Data-error quarantine with hidden-upside alert.** `30353` is a **USPS PO-Box-only lockbox ZIP with no Census ZCTA**. At raw `$1,520/mo` (`$0.49/sqft/mo`, **`-40.4%` vs Atlanta 4BR `$2,550`**) and `86.1%` `(list+repair)/ARV`, it loses `-$6,237` Flip and `-$361/mo` BH. **Do NOT silently delete:** fixing the ZIP + confirming realistic `$2,550/mo` rent **flips BH to `+$343/mo` (`7.4%` neg CF)!**
- **`P003` (6302 Maple Ct, Fort Worth, TX `76147` — `QUARANTINED`, PO-Box ZIP):** **Quarantined reject + conditional stale-DOM note.** `76147` is an **institutional PO-Box-only ZIP**. It pairs missing Townhouse HOA (`$250/mo` imputed), `3bd/1ba` severe bath deficit, `9,925 sqft` lot anomaly, TX `2.227%` tax (`$9,999/yr`), and `+71.6%` rent vs FW 3BR FMR (`$2,273`). Loses `-$23,447` Flip and `-$305/mo` BH (`-$1,418/mo` stressed). Only revisit at **`~18.7%` discount (`$276,314` MAO)** *after* parcel/ZIP correction (`DOM = 74d` signals seller fatigue).

> **Key Discovery:** **2 of the 3 sample ZIP codes (`30353` and `76147`) are non-residential PO-Box-only ZIPs.** Checking USPS/ZCTA postal validity at Stage 0 immediately catches vendor feed corruption before Maya wastes a single driving mile.

---

## 2. Multi-Agent Debate Synthesis & Decision Log

Five specialist agents (`flip-underwriter`, `rental-analyst`, `quant-ranker`, `ux-trust`, `math-verifier`) conducted two structured rounds of adversarial cross-examination with Python-verified proofs prior to locking this architecture. Every material clash and resolution is logged below.

### 2.1 Resolved Debate Clashes (Full Decision Lock)

| # | Contested Topic | Competing Positions | Final Locked Decision & Rationale |
| :-: | :--- | :--- | :--- |
| 1 | **Atlanta / Fulton / CoA / APS Tax Millage** | `rental-analyst` (`40.64 mills = 1.6256%`) vs `math-verifier` & `flip-underwriter` (`40.909 mills = 1.63636%`) | **Locked `40.909 mills × 0.40 = 1.63636%`.** Official line items include Fulton bond (`0.169`) + CoA Parks levy (`1.000`) + APS (`20.500`). Corrected `+$27.12/yr` on `P002` ARV. |
| 2 | **GA Transfer & Intangible Recording Taxes** | `flip-underwriter` accidentally charged `0.10%` transfer tax on *both* buy (`b₁`) and sell (`m_xfer`); noted HB 586 | **Locked `0.10%` transfer tax SELL-SIDE ONLY** (`O.C.G.A. § 48-6-1`) + **`0.30%` (`$1.50/$500`) intangible tax ONLY on notes `> 62 mo`** (`GA HB 586`, eff. July 1, 2025 → short-term bridge `$0`!). Fixed `$184` double-charge on `P002`. |
| 3 | **Bridge LTC & Wire Priority** | `flip-underwriter` (`90% P`, `L_p`-first) vs `rental-analyst` (`85% P`, `L_r`-first) | **Locked shared conservative default: `85% P + 100% R₀`, capped `75% ARV`, `L_p`-first wire priority**, `10.50%` drawn IO, `2.0 pts`, `$1,500` fee. Real lenders wire purchase first and reimburse rehab draws second (`$144` diff on `P003`). `90%` remains a Layer-2 toggle. |
| 4 | **Dealer Tax Parity (`43.87%` vs `30%`)** | `rental-analyst` (`43.87%` LLC dealer vs pre-tax BH) vs `flip-underwriter` (`30%` S-Corp memo; challenged asymmetric comparison) | **Locked PRE-TAX primary ranking** across all 3 tracks + **mandatory Layer-2 After-Tax Memo** showing full Flip dealer-tax range (`31.63%`–`43.87%` depending on bracket, §199A QBI, SS cap) vs Rental non-§1031 Yr-5 exit (`§1250` 25% recap + 15% LTCG) vs `§1031` deferral. |
| 5 | **`P001` BRRRR `C_pre` Check & Negative Carry** | `rental-analyst` printed `Peak Cash = $42,783` (bug: `$2,053.85` short) & promoted `36.35%` XIRR while `-$99.84/mo` | **Bug fixed & double-entry asserted:** exact locked `C_pre = $47,938.46` (`CLID $19,800.96 + CashBack $28,137.50 = $47,938.46`, error `< 1e-6`). **Auto-sized LTV rule** caps `L_refi` to solvency (`69.24%` ARV on `P001`, `CLID $34,071`, `$0/mo`). |
| 6 | **`NOI_econ` vs Lender `Rent/PITIA` DSCR Gate** | Lender `Rent/PITIA` (`1.39×` on `P001` BRRRR) hides OpEx vs `NOI_econ/ADS` (`0.92×` insolvent!) | **Locked dual-role split:** Stage-1 **economic solvency gate** uses **`NOI_econ / ADS` (`>= 1.00×` BRRRR & BH, `CF_mo >= $0`)**; Lender `Rent/PITIA` enforces **`>= 1.15×` on BH** and constrains **BRRRR max loan proceeds (`1.20×`)**. |
| 7 | **Thin-Equity `XIRR` (`549%`–`907%`) Distortion** | Raw Flip `XIRR` / `EAR` vs `quant-ranker` bounded velocity pillar | **Purged raw `XIRR`/`EAR` from ranking.** Replaced with **`EAR(+30d)`** (adds 30-day redeployment lag) capped inside `u(EAR_+30d; 15%, 60%)` + hard `NFP >= max($30k, 10% ARV)` floor. |
| 8 | **Step-Tier `$20/sqft` Cliff** | Discrete tiers caused `$22k` jump on `P001` at `$39,520` vs smooth ramps | **Locked continuous piecewise-linear ramps** for contingency `c(r_psf, age)` and duration `d_rehab(r_psf, sqft)` (`ΔNFP = $50.81` across `$19.99→$20.00/sqft`, verified!). |
| 9 | **Rehab Contingency vs MC `P10` Double-Counting** | Shocking `R₀(1+c)` by another `1.40×` would silently compound to `1.61× R₀` | **Locked zero double-counting:** Deterministic base & MAO use `R_base = R₀(1+c)`; **Monte Carlo & `P10` multiply raw `R₀` directly** (shifted lognormal, floor `0.90`). |
| 10 | **PO-Box / Non-ZCTA ZIPs (`30353`, `76147`, `75221`)** | Tier-1 amber warning (`quant-ranker` Ph 1) vs **Stage 0 Hard Quarantine** (`math-verifier`, `ux-trust`) | **Locked Stage 0 Hard Quarantine** with **pre-fix diagnostic economics + 1-tap `Fix ZIP` recovery CTA** (never silently deleted). |
| 11 | **Score Integer Visibility & Metric Sprawl** | `quant-ranker` (keep `0–100` for auditability) vs `ux-trust` (no magic hero score; Cowan 4-chunk cap) | **Locked Pareto compromise:** **Strictly 4 hero numeric chunks** per `~390 px` card (no hero score!), **plus a subordinate `12 px` tappable header sort chip** (`#1 · 98 pts ▾`) expanding in Layer 2 to exact `pillar₁ + pillar₂ + pillar₃ × γ(C)` arithmetic. |
| 12 | **Stage-3 Top-3 Pooling vs Strategy Quotas** | Pure Best-of-Track (IIA) vs Hard Quota (`1F+1R+1`, `-22/-24 pt` regret) vs Soft Diversity | **Locked Option A (Pure Best-of-Track Pooling)** default + non-silent **Diversity Swap Banner** below `#3` **only** if all 3 share one track AND top opposite-track passer has `S_adj >= 55` & `Δ <= 8.0 pts` + **Empty-Inbox Honesty** (`<3` passes → show `<3`). |
| 13 | **Bidirectional Rent-Outlier Guardrail** | `P001` initially `RENT_SOFT_HIGH (π=0.05)` vs `P002` inverted low rent buried silently | **Locked bidirectional `RENT_OUTLIER_HIGH/LOW` (`π = 0.10`)** at `+/-35%` vs FY26 FMR/SAFMR (`P001`: `+83.4%`, `C = 0.633`; `P012`: `+41.9%`, `C = 0.900`; `P002`: `-40.4%`, slate-diamond `[◆ Rent -40% low?]`). |
| 14 | **Erratum: `quant-ranker` CE 2B Swing** | Printed `0.8766σ` swing (Week 2 margin only) | **Corrected by `math-verifier` to `0.9089σ` total swing** (`+0.0323σ` Week 1 → `-0.8766σ` Week 2). |

### 2.2 Explicit Answers to All Four Core Design Decisions (Prompt Deliverable #5)

| Open Question | Explicit Locked Decision | Where Specified |
| :--- | :--- | :--- |
| **1. How to rank & explain?** | **4-Stage IIA-compliant pipeline:** Stage 0 Quarantine → Stage 1 Non-Compensatory Gates → Stage 2 Fixed-Anchor Orthogonal Utility (3 pillars incl. `P10` downside) × `γ(C) = 0.80 + 0.20·C` → Stage 3 Option A Best-of-Track Pooling. Explained deterministically via *How* (Tap-to-Trace lineage), *Why #1 > #4* (selective contrastive card, max 2 drivers), and *What breaks it* (exact Brent kill-switches). | §§5, 7, 8 |
| **2. What to compare side by side?** | Split matrix strictly into **Zone A — Universal Decision Anchors** (Cash Needed, `P10` Downside Floor, Break-Even Cushion, Data Confidence & Flags, List vs MAO/Action Gap, Contrastive Edge vs `#4`) and **Zone B — Strategy-Native KPIs** (max 3 rows per track; dual-eligible deals toggle `[Flip \| Rent \| BRRRR]` instead of averaging). | §8.4 |
| **3. What happens when data is wrong or incomplete?** | **3-tier routing** (never silent deletion, never silent `$0` defaults): Stage 0 Quarantine (`Fix Input` tray for PO-Box ZIPs, non-Active, dupes, `sqft<=0`, `list>1.5×ARV`); Partial-field routing (`null` ARV keeps BH; `null` rent keeps Flip); Tier 2/3 conservative imputation (`$250/mo` TH HOA `[▲ IMPUTED]`, `$15/sqft` repair floor on `$0` old builds) + `C = ∏(1 − π_j)` penalty + bidirectional outlier badges. | §6 |
| **4. What makes Maya trust it enough to act?** | Zero black-box numbers; **editable assumption sliders Day 1** (Dietvorst et al., 2018); exact formula trace + citations; **1-tap override reason logging** (Wk 1–2); **post-walkthrough actuals calibration loop** with human approval (Wk 3–6); **commit-point-only 10s Pre-Call Check** (Buçinca et al., 2021) + weekly 1-deal `"Hidden Miss"` sanity card (Skitka et al., 1999). | §8.5 |

### 2.3 Dataset Extension Decision Log (`P004`–`P040` in `data/listings_40.json`)

The prompt supplied 3 listings (`P001`–`P003`). To stress-test Maya's full 40-listing weekly inbox workflow without cheating, `quant-ranker` built [`data/listings_40.json`](../data/listings_40.json) under strict rules:
- **`P001`, `P002`, and `P003` are preserved byte-for-byte identical** on all 18 original fields (including their PO-Box ZIPs and anomalous ratios).
- **Zero cheat or archetype-label fields** appear in the JSON; every test record runs through the exact same underwriting code.
- **Verified real USPS standard residential ZIP codes** across 6 investor markets (`TX`: `76109, 76110, 76114, 76116, 76133`; `GA`: `30310, 30314, 30315, 30316, 30318`; `OH`: `43207, 43211, 43224`; `IN`: `46201, 46203, 46218`; `NC`: `28205, 28208, 28212`; `FL`: `32209, 32210, 32218`), plus deliberate PO-Box test `75221` (Dallas, TX).

| Archetype Group | IDs | Count | Purpose in Verification Suite |
| :--- | :--- | ---: | :--- |
| Original prompt sample *(verbatim)* | `P001`–`P003` | 3 | `76114` fragile dual, `30353` PO-Box + low rent, `76147` PO-Box + TH HOA/3bd-1ba/`DOM 74` |
| Clear Flip winners | `P004`–`P006` | 3 | TX, GA, NC flips clearing gates while failing BH cash flow |
| Clear Buy-and-Hold winners | `P007`–`P009` | 3 | IN, NC, FL rentals strong on `CF/mo` & `DSCR`, failing Flip |
| BRRRR `CLID <= 0` pair | `P010`, `P011` | 2 | **`P010`** clean `FULL_RECOVERY` (`-$2,205`, `+$384/mo`); **`P011`** `CASH_OUT_TRAP` (`-$5,218`, `-$827/mo`!) |
| Dual-strategy contenders | `P012`, `P013` | 2 | Pass both Flip & BH (tests `[Flip \| BH]` toggle, zero blending) |
| Stale-DOM Watchlist & boundary | `P014`–`P017` | 4 | `P014`–`P016` land in Watchlist (`54–79d`, `12.9%–19.3%` off MAO); `P017` (`96d`) tests boundary reject |
| Townhouse / Condo HOA tests | `P018`–`P021` | 4 | `P018` (`$240`) & `P019` (`$415`) explicit `hoa_monthly`; `P020` & `P021` omitted (`$250` imputed) |
| Mediocre / overpriced passes | `P022`–`P030` | 9 | Realistic weekly inbox noise failing Stage 1 across tracks |
| Quarantine & corrupt edge cases | `P031`–`P040` | 10 | `Pending` (`P031`), `Sold` (`P032`), `null` ARV (`P033`), `null` rent (`P034`), PO-Box `75221` (`P035`), `ARV < list` (`P036`), `sqft = 0` (`P037`), `$0` repair 1962 (`P038`), normalized dup of `P004` (`P039`), `list > 1.5×ARV` + `1bd/5ba` (`P040`) |

---

## 3. Renovate-and-Resell vs. Buy-and-Hold (and BRRRR) Fundamentals

A great flip is **not** a great rental. Optimizing one metric destroys the other.

| Dimension | Fix-and-Flip *(Active Value-Add)* | Buy-and-Hold *(Long-Term Yield)* | BRRRR *(Hybrid Value-Add → Hold)* |
| :--- | :--- | :--- | :--- |
| **Core Profit Engine** | Instant **retail equity spread** (buy distressed, rehab, sell retail) | Long-term **NOI cash flow**, loan paydown, depreciation, appreciation | **Forced equity extraction** at Month 6+ via cash-out refi + ongoing NOI |
| **Dominant Risks** | Exit-price (ARV) miss, GC/rehab overrun, hold-delay carry burn | Vacancy, tenant/eviction, CapEx creep, non-homestead tax/HOA jumps | **Dual risk:** Phase-1 rehab/appraisal miss + **refi DSCR lockup** / maturing bridge |
| **Capital Velocity** | High turnover (`~150–185d` cycle; `~2×/yr` gross if deals exist) | Low turnover (equity locked 5+ yrs) | High if `CLID -> $0` *and* `CF_post >= $0`; trapped if DSCR-gated |
| **Transaction Cost Drag** | **Severe** (`~7%–10%` round-trip buy/sell + points + interest every cycle) | Amortized across 5–10+ yr hold | **Two closings** (`buy + refi`) + bridge carry, but **no sell commission at Yr 0** |
| **Key Financing Risk** | `75% ARV` bridge cap forces surprise extra equity; FHA 90-day flip rule | Negative leverage if `Cap_all-in < k_m` (`8.1861%` loan constant!) | `12-mo` GSE seasoning delay vs DSCR exit; Delayed Financing cost-basis cap |
| **Tax Character** | **Ordinary income** (+ SE tax under IRS dealer status, *Suburban Realty*); **no `§1031`** | **MACRS 27.5-yr depreciation** shield, `15%` LTCG / `25%` `§1250` recap, **`§1031` eligible** | Tax-free refi proceeds at Yr 0 + ongoing MACRS / `§1031` eligibility |
| **Ideal Property Profile** | Strong retail buyer pool, `>= 12%–15%` ARV spread, clear comp ceiling | Low-tax / low-HOA ZIP, durable rent-to-basis, `NOI_econ DSCR >= 1.20×` | Discounted distressed basis (`>= 20–25%` forced equity) *plus* high rent coverage |

### Why Classic Real Estate Rules of Thumb Fail (Verified Math)

1. **The 70% Rule (`MAO = 0.70 × ARV − R₀`) Fails at Both Ends AND Kills Good BRRRRs:**  
   Because closing fees, utilities, insurance floors, and minimum profit dollars are **non-linear** with price (TX SFR, `R₀ = 0.15 × ARV`, levered baseline):
   - At **`$100k` ARV**, the 70% Rule yields just **`$11,508` NFP** — **overpaying by `$17,328`** vs exact MAO requiring a `$30k` profit floor (`52.67%` effective rule!).
   - At **`$450k`–`$1.0M` ARV**, the 70% Rule **underbids by `$17,557` to `$41,298`** (`73.90%`–`74.13%` effective rule), losing deals to institutional buyers.
   - On **`P001`**, `0.70 × $254k − $25k = $152,800` **rejects `$156,000` by `$3,200`** — discarding a property that makes `+$32,628` Flip *and* `+$402/mo` BH (`21.7%` 5-yr IRR at `g = 2%`) under raw feed inputs!
2. **The 1% Rule (`Rent / List >= 1.0%`) Ignores Taxes, Rehab, HOA & Interest Rates:**  
   - **`P001`** crushes the 1% Rule at **`1.71%` rent/list** — yet **loses `-$99.84/mo`** on unconstrained `75% ARV` BRRRR because `2.227%` TX tax + OpEx + `8.19%` mortgage constant crush it!
   - **`P003`** passes at **`1.15%` rent/list** — yet **bleeds `-$305/mo` (BH)** and **`-$863/mo` (uncon. BRRRR)**.
3. **The 50% Rule (`NOI ≈ 0.50 × GSR`) Catastrophically Understates High-Tax / Low-Rent OpEx:**  
   - Actual **`(Vac + OpEx) / GSR`** is **`54.9%`** on `P001` (`$1,564/yr` NOI overstatement), **`61.7%`** on `P002`, and **`63.2%`** on `P003` (`$6,187/yr` error!). Flat `1%` property tax alone understates Fort Worth TX by **`$3,117/yr`** (`P001`) to **`$5,509/yr`** (`P003`)!

---

## 4. Mathematical Specification & Transparent Assumptions

All formulas below match [`src/verify_ranking.py`](../src/verify_ranking.py) verbatim (`Actual/365` day count, `30.4167 days/mo`, reference year `2026`).

### 4.1 Complete State & County Market Assumptions Table (Non-Homestead!)

*Critical investor trap:* Never apply owner-occupied effective tax rates (which embed homestead exemptions such as TX's `$140,000` school exemption or GA's homestead/EHOST exemptions). Every rate below reflects **non-homestead investor ownership** as coded in `results/verified_metrics.json`:

| City, State | County / District | Non-Homestead Tax Rate | Sell Transfer Tax | Mortgage / Intangible Tax | Buy Closing (`fixed + %P`) | Sell Fixed *(+`5.5%` comm + `1.0%` conc)* | DP-3 Ins. SFR *(min)* / TH *(min)* | FY26 FMR 3BR *(SAFMR)* |
| :--- | :--- | ---: | ---: | :--- | :--- | :--- | :--- | :--- |
| **Fort Worth, TX** | Tarrant / FWISD | **`2.227049%`** | **`0.00%`** *(TX Const. Art. VIII §29)* | `$0` | `$1,200 + 0.60%` | `$700` + **TDI title**\* | `0.70%` (`$1.5k`) / `0.40%` (`$900`) | `$2,273` *(`76114`: 2BR `$1,450`, 3BR `$1,910`)* |
| **Dallas, TX** *(pre-fix)* | Dallas / DISD | `2.1500%` | `0.00%` | `$0` | `$1,200 + 0.60%` | `$700` + **TDI title**\* | `0.70%` (`$1.5k`) / `0.40%` (`$900`) | `$2,273` |
| **Atlanta, GA** | Fulton / CoA / APS | **`1.63636%`** *(`40.909 mills × 0.40`)* | **`0.10%`** *(sell-only, `O.C.G.A. §48-6-1`)* | **`0.30%`** (`$1.50/$500`, **notes `> 62 mo` only**, HB 586!) | `$1,600 + 0.65%` | `$800` | `0.55%` (`$1.2k`) / `0.40%` (`$900`) | `$2,150` *(4BR `$2,550`)* |
| **Charlotte, NC** | Mecklenburg / CoC | `0.7857%` | `0.20%` | `$0` | `$1,400 + 0.60%` | `$750` | `0.50%` (`$1.2k`) / `0.40%` (`$900`) | `$2,179` |
| **Columbus, OH** | Franklin / CCS | `1.8500%` | `0.40%` | `$0` | `$1,300 + 0.60%` | `$750` | `0.55%` (`$1.2k`) / `0.40%` (`$900`) | `$1,715` |
| **Indianapolis, IN** | Marion (`2%` cap) | `2.0000%` | `0.00%` | `$0` | `$1,300 + 0.60%` | `$750` | `0.55%` (`$1.2k`) / `0.40%` (`$900`) | `$1,867` |
| **Jacksonville, FL** | Duval (Urban) | `1.7400%` | `0.70%` | **`0.55%`** *(all notes `>= 1 mo`)* | `$1,500 + 0.65%` | `$800` | `0.95%` (`$1.8k`) / `0.55%` (`$1.1k`) | `$2,043` |

*\*TX TDI Owner's Title Policy (Order No. 2025-9697, eff. Mar 1, 2026) for `$100k`–`$1M`: `TDI(A) = $780 + round(0.00494 × (A − $100,000))` — e.g., `$1,521` @ `$250k`, `$1,541` @ `$254k`, `$2,504` @ `$449k`, `$5,226` @ `$1M`.*

### 4.2 Shared Parameters, Smooth Ramps & Bridge Mechanics

- **Rehab Intensity (`$/ft²`):** $r_{\text{psf}} = R_0 / S$.
- **Smooth Continuous Contingency & Duration Ramps** *(eliminates the `$20/sqft` step cliff)*:

$$c(r_{\text{psf}}, Y) = \operatorname{clip}\!\big(0.08 + 0.0024\,r_{\text{psf}},\; 0.10,\; 0.20\big) + 0.05\cdot\mathbb{I}(Y \le 1991)$$

$$d_{\text{rehab}}(r_{\text{psf}}, S) = \operatorname{round}\!\Big(\operatorname{clip}\!\big(30 + 1.5\,r_{\text{psf}},\; 40,\; 130\big) + 15\cdot\mathbb{I}(S > 2500)\Big)$$

$$R_{\text{base}} = R_0\,(1 + c)$$

- **Shared Bridge / Hard-Money Engine (Flip & BRRRR Phase 1):** `α_P = 0.85`, `α_A = 0.75`, rate `i = 10.50%` IO **drawn** (non-Dutch), points `π = 2.00%`, fixed fee `F_L = $1,500`, **`L_p`-first wire priority**:

$$L_{\text{cap}} = \alpha_A A, \quad L_{\text{tot}} = \min(\alpha_P P + R_0,\; L_{\text{cap}}), \quad L_p = \min(\alpha_P P,\; L_{\text{tot}}), \quad L_r = L_{\text{tot}} - L_p$$

$$I_{\text{drawn}} = i \cdot \frac{L_p D_{\text{hold}} + L_r\,(D_{\text{hold}} - 0.5\,d_{\text{rehab}})}{365}$$

*(Dutch-interest worst-case memo replaces `0.5` with `0` on `L_r`. All-cash toggle sets `L_tot = π = F_L = I = 0`.)*

### 4.3 Track 1 — Fix-and-Flip Equations & Exact Closed-Form MAO

- **Dynamic Hold Duration (days):** $D_{\text{hold}} = d_{\text{rehab}} + d_{\text{list}} + 35 + 15$, where `d_list = 45d` (`+15d` if layout obsolete, e.g., `P001` `2bd/3ba` and `P003` `3bd/1ba`). Set $H_{\text{yr}} = D_{\text{hold}}/365$, $H_{\text{mo}} = D_{\text{hold}}/(365/12)$. Check FHA 90-day rule: contract day `d_rehab + d_list >= 91`.
- **Non-Debt Carry:** $C_{\text{nd}} = \tau P H_{\text{yr}} + \max\!\big(\$500,\; 0.009\,(P+R_0)\,H_{\text{yr}}\big) + u\,H_{\text{mo}} + \text{HOA}_{\text{mo}}\,H_{\text{mo}}$, with utilities `u = $250/mo` (TH), `$300/mo` (SFR `<= 2,500 sf`), `$375/mo` (SFR `> 2,500 sf`).
- **Peak Cash (`E`), Net Flip Profit (`NFP`), Margin, CoC, `EAR(+30d)` & Exact `XIRR`:**

$$E = (P + R_{\text{base}} - L_{\text{tot}}) + C_{\text{buy}}(P) + F_L + \pi L_{\text{tot}} + C_{\text{nd}} + I_{\text{drawn}} + T_{\text{mort}}$$

$$\text{NFP} = A - C_{\text{sell}}(A) - L_{\text{tot}} - E \quad \Big(\text{identity: } \text{NFP}_{\text{cash}} - \text{NFP}_{\text{lev}} \equiv I_{\text{drawn}} + \pi L_{\text{tot}} + F_L + T_{\text{mort}}\Big)$$

$$\text{Margin}_{\text{ARV}} = \frac{\text{NFP}}{A}, \qquad \text{CoC} = \frac{\text{NFP}}{E}, \qquad \text{EAR}_{+30\text{d}} = \begin{cases} (1 + \text{CoC})^{365/(D_{\text{hold}}+30)} - 1, & \text{CoC} > -1 \\ -1.0, & \text{CoC} \le -1 \end{cases}$$

*(Exact `XIRR` solves `∑ CF_k / (1 + XIRR)^(d_k / 365) = 0` via Brent's method to `|NPV| < 1e-10`; reported in Layer 2 only so thin-equity leverage never fools Layer 1.)*

- **Piecewise-Linear Closed-Form MAO** for target profit $\Pi_{\min} = \max(\$30{,}000,\; 0.10\,A)$: write total cost as $K_b + K_a P$ across the LTC-bound, ARV-cap-bound (`L_r > 0` or `L_r = 0`), and builder's-risk `$500` floor branches:

$$\text{MAO} = \frac{A - \Pi_{\min} - K_b}{K_a}, \qquad \text{Req. Discount \%} = \frac{P_{\text{list}} - \text{MAO}}{P_{\text{list}}}$$

### 4.4 Track 2 — Buy-and-Hold Equations

- **Income & Itemized OpEx (`v = 7%`, `pm = 8% EGI`, `m = 7% GSR`, *separate* `cx = 6% GSR`, `lease = 1/24 GSR = 4.167%`):**

$$\text{GSR} = 12\,M_{\text{rent}}, \qquad \text{EGI} = \text{GSR}\,(1 - v)$$

$$\text{OpEx}_{\text{incl}} = \tau A + \max(I_{\min},\, r_{\text{ins}} A) + pm\cdot\text{EGI} + (m + cx + l)\cdot\text{GSR} + 12\,\text{HOA}_{\text{mo}}$$

$$\text{NOI}_{\text{econ}} = \text{EGI} - \text{OpEx}_{\text{incl}}$$

*(Why separate CapEx from Maintenance? Maintenance fixes a leaky faucet today; CapEx funds roof/HVAC/water-heater/flooring replacements — e.g., `~$2,478/yr` on `P001`. Taxes reassess to `ARV` post-rehab; missing TH/Condo HOA defaults to `$250/mo [▲ IMPUTED]`.)*

- **Debt Service (`75% LTV` of list, `7.25%` 30-yr fixed, `r_L / 12` monthly compounding, `k_m = 8.1861%`):**

$$\text{PMT} = L \cdot \frac{\frac{r_L}{12}\left(1+\frac{r_L}{12}\right)^{360}}{\left(1+\frac{r_L}{12}\right)^{360}-1}, \qquad \text{ADS} = 12\,\text{PMT}, \qquad \text{CF}_{\text{yr}} = \text{NOI}_{\text{econ}} - \text{ADS}$$

- **Core Ratios & Leverage Identity:**

$$\text{Cap}_{\text{all-in}} = \frac{\text{NOI}_{\text{econ}}}{B_{\text{all}}}, \qquad \text{CoC} = \frac{\text{CF}_{\text{yr}}}{E_0}, \qquad \text{DSCR}_{\text{econ}} = \frac{\text{NOI}_{\text{econ}}}{\text{ADS}}, \qquad \text{DSCR}_{\text{lender}} = \frac{M_{\text{rent}}}{\text{PITIA}_{\text{mo}}}$$

$$\text{BER}_{\text{exact}} = \frac{(\text{OpEx}_{\text{incl}} - \text{PM}) + \text{ADS}}{\text{GSR}\,(1 - pm)} \qquad \Big(\text{CCIM identity: } \text{CoC} > \text{Cap}_{\text{all-in}} \iff \text{Cap}_{\text{all-in}} > k_m = \frac{\text{ADS}}{L}\Big)$$

*(5-Year Total Return & IRR anchor conservatively at **`g = 2.0%/yr`** value/tax/ins growth, `3.0%/yr` rent/other OpEx, `7.0%` Yr-5 exit cost; exact `g = 3.5%` memo retained in JSON alongside MACRS 27.5-yr depreciation on 80% building basis.)*

### 4.5 Track 3 — BRRRR Equations, Auto-Sized LTV & `CLID <= 0` Safety

- **Phase 1 Bridge Hold:** $D_{\text{bridge}} = \max(180,\; d_{\text{rehab}} + 45)$ days (with `12-mo` GSE seasoning extra-CLID memo). Total cash required pre-refi: $C_{\text{pre}} = (P - L_p) + (R_{\text{base}} - L_r) + C_{\text{buy,1}} + \pi L_{\text{tot}} + F_L + I_{\text{drawn}} + \text{Carry}_1$.
- **Auto-Sized Refi Loan (Blocks False Negative-Carry Passes!):**

$$L_{\text{refi}} = \min\!\Big(0.75\,A,\;\; L_{\max}(\text{DSCR}_{\text{lender}} = 1.20),\;\; L_{\max}(\text{DSCR}_{\text{econ}} = 1.00)\Big)$$

- **Exact Double-Entry Cash Conservation:**

$$\text{CashBack} = L_{\text{refi}} - L_{\text{tot}} - C_{\text{refi}}, \qquad \text{CLID} = C_{\text{pre}} - \text{CashBack} \equiv \text{Total All-In}_{\text{BRRRR}} - L_{\text{refi}}$$

- **Zero-Division-Safe `CapRecov%` & 3-State `CLID <= 0` Badge:**

$$\text{CapRecov\%} = \operatorname{clamp}\!\left(\frac{\text{CashBack}}{C_{\text{pre}}},\; 0,\; 1\right), \qquad \text{Surplus} = \max(0,\; -\text{CLID})$$

  - `CLID > $0`: **`STANDARD`** (`Cash Left: $X`).
  - `CLID <= $0` **AND** `CF_mo >= $0`: **`■ FULL_RECOVERY`** (`$0 left (+$X out)` — CoC mathematically `∞`, never print raw `Infinity%`!).
  - `CLID <= $0` **AND** `CF_mo < $0`: **`⊘ CASH_OUT_TRAP`** (`$0 left (+$X out)` — **blocked from Stage 1!** Negative carry is *not* free money!).

### 4.6 After-Tax Memo Formulas (Layer 2 Only — Primary Ranking Is Pre-Tax)

- **Flip Dealer Effective Tax Rates (2026 SS cap `$184,500`, `SE = 0.9235 × 0.153 = 14.13%`):** `31.63%` (`24%` fed + `§199A` QBI, exact verified `fed24_qbi` rate in JSON), `34.25%` (`32%` over SS cap), `35.08%` (`32%` + `0.9%` Add'l Medicare), `37.47%` (`32%` + QBI), `43.87%` (un-elected Schedule C worst case below SS cap, no QBI).
- **Rental Yr-5 Non-`§1031` Exit Memo:** `25%` unrecaptured `§1250` depreciation + `15%` LTCG on appreciation/forced equity + ordinary tax on positive annual CF after depreciation (vs `$0` deferred under `§1031` exchange!).

---

## 5. Why a Single Unexplained Score Fails & Chosen 4-Stage Architecture

### 5.1 Four Mathematical Counterexamples Against Opaque Single Scores

Grounded in Arrow (1951), Keeney & Raiffa (1976), Simon (1956), Belton & Gear (1983), García-Cascales & Lamata (2012), Dawes (1979), Bawa (1975), and Sortino & Price (1994). **Every proof below was Python-verified:**

| # | Failure Mode | Verified Proof (from `position_quant_ranker.md`, audited in `#15` & Test #19) | Structural Lesson |
| :-: | :--- | :--- | :--- |
| **1** | **Compensation Paradox** *(Additive Linear Trade-Off)* | Naive `S = 40·Spread + 35·(Rent/P) + 25·Disc` ranks **`X_trap_neg` `#1` (`99.2` vs `87.8`)** even though it **loses `-$6,100` as a Flip AND runs `0.94×` DSCR (`-$52/mo`) as a Rental**, beating `Y_safe` (`+$38,288` Flip, `1.55×` DSCR, `+$564/mo`). | Lethal constraints (loss, sub-`1.0×` DSCR, PO-Box ZIP) are **non-compensatory**. Screen first, score second. |
| **2** | **IIA Rank Reversal** *(Batch-Relative Scaling)* | **(a) Min-Max:** Adding one junk outlier `Z_profit > $50,857.14` flips `A > B` (`0.8056 > 0.7857`) → **`B > A` (`0.5800 > 0.4456`)**. **(b) Z-Score:** Adding 3 luxury listings flips `A > B` (`+0.0323σ`) → **`B > A` (`-0.8766σ`)**, total swing **`0.9089σ`**. **(c) Belton–Gear AHP clone:** Duplicating `B` flips `B > A` (`0.4697 > 0.4512`) → **`A > B` (`0.3654 > 0.2889`)**. | Batch min-max, z-scores, TOPSIS, and distributive AHP make rankings depend on *irrelevant junk*. Use **fixed exogenous anchors**. |
| **3** | **Strategy Conflation & Collinearity** | **(a) Conflation:** `0.5 U_flip + 0.5 U_rent` crowns mediocre `M_meh = (60, 60)` (`60.0`) over pure stars `F_star = (90, 20)` and `R_star = (20, 90)` (`55.0`). **(b) Collinearity:** `r(GY, 1/GRM) = 1.000`, `r(Cap, CoC) = 0.994` inflate nominal `75/25` weights to **`89.5% vs 10.6%`** of variance (`k²/(k²+1) = 90%`; **`93.7%`** with 5 metrics!). | Never average mutually exclusive exits; purge collinear `GY`, `1/GRM`, `Cap Rate` from additive scoring. |
| **4** | **Point-Estimate Illusion** *(Jensen Asymmetry)* | Across `50k` MC draws (`MAR = $20k`), `U_noisy` leads point NFP (`$36k > $34k`) yet drops to **`P10 = -$10,612` (`17.6%` loss, Sortino `0.47`, `$12,567` certainty-eq.)** vs `V_clean`'s **`P10 = +$23,413` (`0.0%` loss, Sortino `15.52`, `$29,058`)** — `$8,015` Jensen drag from right-skewed rehab error (Houzz: `~37%` over budget vs `~3%` under!). | Point estimates conceal tail risk. Every strategy score must embed a **`P10` downside pillar**. |

### 5.2 Locked 4-Stage IIA-Compliant Pipeline

1. **Stage 0 — Status, Schema & Non-Residential ZIP Quarantine:** Exclude non-`Active` status, duplicate normalized address+ZIP, `sqft <= 0`, `list_price <= 0`, `list_price > 1.5×ARV`, **USPS PO-Box/no-ZCTA ZIPs (`30353`, `76147`, `75221`)**, and records missing *both* `ARV` and `rent`. Partial routing: `null` ARV blocks Flip/BRRRR only (`P033` keeps BH!); `null` rent blocks BH/BRRRR only (`P034` keeps Flip!).
2. **Stage 1 — Non-Compensatory Hard Feasibility Gates:**
   - **Flip:** `NFP >= max($30,000, 0.10 × ARV)` **AND** `Margin_ARV >= 10%` **AND** `ARV > list_price`.
   - **Buy-and-Hold:** `DSCR_econ >= 1.00×` (`CF_mo >= $0`) **AND** `DSCR_lender >= 1.15×` **AND** `CoC >= 4.0%` **AND** `NOI_econ > 0`.
   - **BRRRR:** Auto-sized `L_refi` → `CF_mo >= $0/mo` **AND** `DSCR_econ >= 1.00×` **AND** `CapRecov% >= 50%` (blocks `CASH_OUT_TRAP` like `P011` unconstrained!).
3. **Stage 2 — Independent Strategy-Track Evaluation (Fixed Domain Anchors, Strictly `[0, 100]`):**  
   Define $u(x; L, H) = 100 \cdot \operatorname{clip}\!\big((x - L)/(H - L),\; 0,\; 1\big)$:

$$S_{\text{raw}}^{\text{flip}} = 0.35\,u(\text{NFP};\,\$20\text{k},\,\$75\text{k}) + 0.30\,u(\text{EAR}_{+30\text{d}};\,15\%,\,60\%) + 0.35\,u(\text{NFP}_{P10};\,-\$5\text{k},\,\$40\text{k})$$

$$S_{\text{raw}}^{\text{bh}} = 0.35\,u(\text{CoC};\,4\%,\,14\%) + 0.30\,u(\text{DSCR}_{\text{econ},P10};\,0.90,\,1.35) + 0.35\,u(\text{IRR}_{5,g=2\%};\,8\%,\,22\%)$$

$$S_{\text{raw}}^{\text{brrrr}} = 0.40\,u(\text{CapRecov\%};\,50\%,\,100\%) + 0.30\,u(\text{DSCR}_{\text{post},P10};\,0.90,\,1.30) + 0.30\,u(\text{IRR}_{5,g=2\%};\,10\%,\,26\%)$$

$$\gamma(C) = 0.80 + 0.20\,C \in [0.80,\; 1.00], \qquad S_{\text{adj}}^{(t)}(p) = S_{\text{raw}}^{(t)}(p) \cdot \gamma(C(p))$$

   - **Zero double-penalization:** Market variance lives inside the `P10` pillar; structural data-integrity faults live inside `γ(C)` (bounded `[0.80, 1.00]` so verified listings win ties — `+6.0 pts` at `C = 0.90` vs `0.50` — without burying genuine alpha!).
   - **Tiebreaker:** Higher `P10` downside margin, then `Surplus = max(0, −CLID)` for BRRRR.
   - **Verified IIA Invariance (Test #19):** Across `100` random junk injections, **`max |ΔS_adj| = 0.000000000000`**.
4. **Stage 3 — Unified Top-3 Triage & Negotiation Watchlist:**
   - **Default = Option A (Pure Best-of-Track Pooling):** Each passing property enters once at its highest `S_adj`. If `< 3` pass, display `< 3` (**Empty-Inbox Honesty**).
   - **Non-Silent Diversity Swap Banner:** Shown below `#3` *only* if all 3 picks share one track AND top opposite-track runner-up has `S_adj >= 55` and `Δ <= 8.0 pts` (not triggered this week — Top 3 is naturally `bh + flip + flip`!).
   - **Negotiation Watchlist (separate tray):** Active, non-quarantined listings failing Stage 1 on price alone with `DOM >= 45d` and `list <= 1.25 × MAO`.

---

## 6. Data Quality, Anomaly Detection & Wrong/Incomplete Data Protocol

### 6.1 Forensic Audit of Maya's Sample Data (`P001`, `P002`, `P003`)

| Property | ZIP / USPS Type *(Verified)* | Exact Raw Ratios (`2026`, Age) | HUD / Market Sanity Check | Flagged Anomalies & Synthetic Feed Cues |
| :--- | :--- | :--- | :--- | :--- |
| **`P001`**<br>1525 Hickory Ln<br>Fort Worth, TX | **`76114`** — **Valid** standard geographic ZIP / ZCTA | `2bd/3ba` (`1.50 ba/bd`, `988 sf/bd`) · `1,976 sf` · `1986` (`40 yrs`) · List `$78.95/sf` · ARV `$128.54/sf` · **Repair `$12.65/sf`** · Rent `$1.35/sf` (`1.71%` rule) · `(L+R)/ARV = 71.3%` · `DOM 28` | **`$2,660` rent is `+83.4%` vs `76114` 2BR SAFMR (`$1,450`)** & `+39.3%` even if 3BR (`$1,910`); `$12.65/sf` is `-15.7%` below `$15/sf` cosmetic floor! | `SRC_UNVERIFIED_FEED`, `LAYOUT_OBSOLESCENCE` (`baths > beds` — possible `3/2` swap!), `REPAIR_UNDERSTATED`, `RENT_OUTLIER_HIGH`. **`C = 0.633`**, `γ = 0.927`. |
| **`P002`**<br>2716 Willow Ln<br>Atlanta, GA | **`30353`** — **INVALID PO-Box / lockbox ZIP, NO ZCTA** (inside `30354`) | `4bd/3ba` · `3,082 sf` · `2008` (`18 yrs`) · List **`$59.70/sf`** · ARV **`$81.77/sf`** · **Repair `$10.71/sf`** · Rent **`$0.49/sf`** (`0.83%` rule) · `(L+R)/ARV = 86.1%` · `DOM 28` | **`$1,520` rent is `-40.4%` vs Atlanta 4BR `$2,550`**! ARV `$81.77/sf` is far below Atlanta metro norms. Repair `-28.6%` below cosmetic floor! | **Stage 0 `NON_RESIDENTIAL_ZIP:30353`** + `SRC_UNVERIFIED_FEED`, `ARV_OUTLIER_LOW`, `RENT_OUTLIER_LOW` (`[◆ Rent -40% low?]`). **`C = 0.689`**, `γ = 0.938`. |
| **`P003`**<br>6302 Maple Ct<br>Fort Worth, TX | **`76147`** — **INVALID PO-Box / institutional ZIP, NO ZCTA** (near `76107`) | **Townhouse**, `3bd/1ba` (`0.33 ba/bd`), **`9,925 sf` lot** (`0.23 ac`!), `2,320 sf` · `1999` (`27 yrs`) · List `$146.55/sf` · ARV `$193.53/sf` · Repair `$24.14/sf` · Rent `$1.68/sf` (`1.15%` rule) · `(L+R)/ARV = 88.2%` · **`DOM 74`** | **`$3,900` rent is `+71.6%` vs FW 3BR FMR (`$2,273`)** & `+62.5%` vs FW 3bd TH avg (`$2,400`). Missing `hoa_monthly`! | **Stage 0 `NON_RESIDENTIAL_ZIP:76147`** + `SRC_UNVERIFIED_FEED`, `LAYOUT_OBSOLESCENCE` (`3bd/1ba`), `TH_LOT_ANOMALY`, `HOA_MISSING_ATTACHED`, `RENT_OUTLIER_HIGH`. **`C = 0.570`**, `γ = 0.914`. |

*(Vendor-feed cue: generic street names `Hickory/Willow/Maple`, identical `DOM = 28` on `P001` & `P002`, 2 of 3 ZIPs non-residential, missing `hoa_monthly`/`taxes_annual`/`parcel_id`/`comps`.)*

### 6.2 Three-Tier Provenance & Penalty Protocol (`C = ∏(1 − π_j)`)

| Tier | Visual Badge *(WCAG 1.4.1 Safe)* | Trigger Examples | Handling |
| :--- | :--- | :--- | :--- |
| **Stage 0: Quarantined** | `⊘ QUARANTINED` *(crimson `#8B1E1E` on `#FDECEC`, octagon + thick left rail)* | Non-`Active`, dup address+ZIP, `sqft<=0`, `list<=0`, `list>1.5×ARV`, PO-Box ZIP (`30353`, `76147`, `75221`), both `ARV` & `rent` null | Excluded from Top 3; parked in clickable `Quar: 8` tray w/ **pre-fix economics + `Fix Input` button** |
| **Tier 2/3: Estimated / Imputed** | `▲ ESTIMATED` *(amber `#5C3B00` on `#FEF3C7`, triangle + dashed underline)* · `◆ LOW RENT?` *(slate diamond)* | Missing TH/Condo HOA (`$250/mo` imputed), `$0` repair on `age>=30` (`$15/sf` floor applied, `P038`), `null` ARV/rent (partial routing), outlier ratios | **Stays rankable** with visible confidence haircut `C = ∏(1 − π_j)` & `CONDITIONAL PICK` if `C < 0.75` or stress `< 0` |
| **Tier 1: Verified** | `■ VERIFIED` *(emerald `#0F4C3A` on `#ECFDF5`, solid check)* | Active, valid ZCTA, MLS/contractor-backed, all ratios inside sane bands (`P004, P005, P006, P013`) | Full weight (`C = 1.00`, `γ = 1.000`) |

**Key `π_j` Penalties:** `SRC_UNVERIFIED_FEED` (`0.15`), `SRC_SEMI_VERIFIED` (`0.10`), `HOA_MISSING_ATTACHED` (`0.12`), `REPAIR_UNDERSTATED` (`0.10`), `RENT_OUTLIER_HIGH/LOW` (`0.10`), `ARV_OUTLIER_LOW` (`0.10`), `LAYOUT_OBSOLESCENCE` (`0.08`), `TH_LOT_ANOMALY` (`0.08`), `ZERO_REHAB_OLD_BUILD` (`0.15`, triggers `$15/sf` floor!), `ARV_MISSING` (`0.08` — partial-track only), `RENT_MISSING` (`0.05` — partial-track only). *(Note: `DOM >= 45d` gets a neutral-positive **`◆ DOM 74d · Leverage`** badge — never penalized as an error!)*

---

## 7. Programmatic Verification, Worked Examples & Monte Carlo Stress Tests

All figures below come **directly** from `python3 src/verify_ranking.py` → `results/verified_metrics.json`.

### 7.1 Step-by-Step Worked Waterfalls (`P001`–`P003` + Winner `#1 P010`, `#2 P006`, `#3 P012`)

#### Fix-and-Flip Levered Waterfall (`85% P + 100% R₀`, Cap `75% ARV`, `L_p`-First, `10.5%` Drawn IO)

| Line Item | **`P006`** *(#2)* | **`P012`** *(#3)* | **`P010`** *(#1)* | **`P001`** *(Raw)* | **`P002`** *(PO-Box)* | **`P003`** *(PO-Box)* |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| List `P` / ARV `A` | `$262k / $468k` | `$182k / $342k` | `$92k / $210k` | `$156k / $254k` | `$184k / $252k` | `$340k / $449k` |
| Base `R₀` (`c%` ramp) → `R_base` | `$65k` (`21.25%`) → `$78,815` | `$44k` (`19.40%`) → `$52,536` | `$38k` (`19.25%`) → `$45,314` | `$25k` (`16.04%`) → `$29,009` | `$33k` (`10.57%`) → `$36,488` | `$56k` (`13.79%`) → `$63,724` |
| `d_rehab` / Total `D_hold` | `82d / 177d` | `70d / 165d` | `69d / 164d` | `49d / 159d` | `61d / 156d` | `66d / 176d` |
| Buy Closing (`C_buy`) | `$2,972` | `$2,783` | `$1,952` | `$2,136` | `$2,796` | `$3,240` |
| Sell Closing (`C_sell`, incl. TDI/xfer) | `$32,106` | `$23,372` | `$14,820` | `$18,751` *(TDI `$1,541`)* | `$17,432` | `$32,389` *(TDI `$2,504`)* |
| Carry: Tax / Ins / Util / HOA | `$998 / $1,427 / $1,746 / $0` | `$1,346 / $919 / $1,627 / $0` | `$325 / $526 / $1,618 / $0` | `$1,513 / $710 / $1,568 / $0` | `$1,287 / $835 / $1,923 / $0` | `$3,651 / $1,719 / $1,447 / $1,447` |
| Bridge `L_tot` *(capped?)* | `$287,700` *(No)* | `$198,700` *(No)* | `$116,200` *(No)* | `$157,600` *(No)* | `$189,000` *(YES!)* | `$336,750` *(YES!)* |
| Pts (`2%`) / Fee / Drawn Int. | `$5,754 / $1,500 / $13,882` | `$3,974 / $1,500 / $8,988` | `$2,324 / $1,500 / $5,105` | `$3,152 / $1,500 / $7,032` | `$3,780 / $1,500 / $8,196` | `$6,735 / $1,500 / $16,596` |
| **Peak Cash (`E`)** | **`$81,395`** | **`$56,975`** | **`$34,463`** | **`$45,021`** | **`$51,805`** | **`$103,308`** |
| **Pre-Tax `NFP` (`Margin%`)** | **`+$66,799` (`14.27%`)** | **`+$62,953` (`18.41%`)** | **`+$44,517` (`21.20%`)** | **`+$32,628` (`12.85%`)** | **`-$6,237` (`-2.47%`)** | **`-$23,447` (`-5.22%`)** |
| *All-Cash `NFP` Memo* | *`+$87,936`* | *`+$77,416`* | *`+$53,446`* | *`+$44,313`* | *`+$7,239` (illusion!)* | *`+$1,384`* |
| `CoC` / `EAR(+30d)` / `XIRR` | `82.1% / 187.7% / 335.2%` | `110.5% / 302.8% / 594.2%` | `129.2% / 376.0% / 809.0%` | `72.5% / 186.5% / 328.0%` | `-12.0% / -22.3% / -30.2%` | `-22.7% / -36.6% / -47.8%` |
| **Closed-Form `MAO` (`req. disc.`)**\* | **`$280,614`** (`-7.1%`) | **`$208,740`** (`-14.7%`) | **`$105,559`** (`-14.7%`) | **`$158,444`** (`-1.6%`) | **`$150,192`** (`+18.4%`) | **`$276,314`** (`+18.7%`) |
| *After-Tax (`24% QBI` / `Sch-C`)* | *`$45,668 / $37,495`* | *`$43,039 / $35,336`* | *`$30,435 / $24,988`* | *`$22,307 / $18,315`* | *loss* | *loss* |

*\*`req. disc. = (list − MAO)/list`: negative means **headroom above list** (e.g., `P006` `-7.1%` = `+7.1%` room; `P010` `-14.7%` = `+14.7%` room); positive means required discount below list.*

#### Buy-and-Hold & BRRRR Comparison (`P010`, `P012`, `P007`, `P001`–`P003`)

| Metric | **`P010`** *(NC `28208`)* | **`P012`** *(GA `30318`)* | **`P007`** *(IN `46203`)* | **`P001`** *(TX `76114`)* | **`P002`** *(GA `30353`\*)* | **`P003`** *(TX `76147`\*)* |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Feed Rent (`$/mo`) | `$2,480` | `$3,050` *(+41.9%)* | `$2,080` | `$2,660` *(+83.4%)* | `$1,520` *(-40.4%)* | `$3,900` *(+71.6%)* |
| `NOI_econ` (`OER%`) | `$17,504` (`36.8%`) | `$17,555` (`48.4%`) | `$12,831` (`44.7%`) | `$14,396` (`51.5%`) | `$6,965` (`58.9%`) | `$17,213` (`60.5%`) |
| Tax / Ins / HOA (`$/yr`) | `$1,650 / $1,200 / $0` | `$5,596 / $1,881 / $0` | `$3,040 / $1,200 / $0` | `$5,657 / $1,778 / $0` | `$4,124 / $1,386 / $0` | `$9,999 / $1,796 / $3,000` |
| **BH Cash In (`E₀`)** / `PMT` | `$71,074` / `$471` | `$103,906` / `$931` | `$48,618` / `$593` | `$72,689` / `$798` | `$88,422` / `$941` | `$158,924` / `$1,740` |
| **BH `CF/mo` (`CoC%`)** | **`+$988` (`16.7%`)** | **`+$532` (`6.1%`)** | **`+$476` (`11.7%`)** | **`+$402` (`6.6%`)** | **`-$361` (`-4.9%`)** | **`-$305` (`-2.3%`)** |
| **BH `DSCR_e` / `DSCR_l`** | **`3.10×` / `3.50×`** | `1.57×` / `1.96×` | **`1.80×` / `2.20×`** | `1.50×` / `1.88×` | `0.62×` / `1.09×` | `0.82×` / `1.31×` |
| BH `Cap_all-in` / `BER` | `12.50%` / `49.7%` | `7.30%` / `74.1%` | `9.46%` / `68.1%` | `7.59%` / `76.6%` | `3.08%` / `118.8%` | `4.16%` / `101.5%` |
| **BH 5-Yr `IRR` (`g=2%`)** | **`30.2%`** *(`$144.4k`, `3.03×`)* | `21.9%` *(`$156.5k`, `2.51×`)* | `20.2%` *(`$58.3k`, `2.20×`)* | `21.7%` *(`$107.0k`, `2.47×`)* | — | `5.4%` *(`$49.7k`, `1.31×`)* |
| **BRRRR Auto-LTV / `CLID`** | **`75.0%` / `-$2,205`** | `62.7%` / `$49,779` | `75.0%` / `$36,449` | `69.2%` / `$34,071` | `33.8%` / `$160,688` | `46.8%` / `$239,938` |
| BRRRR `CF/mo` (`Badge`) | **`+$384` (`FULL_RECOVERY`)** | `$0` (`STANDARD`) | `+$292` (`STANDARD`) | `$0` (`STANDARD`) | `$0` *(uncon. `-$709`)* | `$0` *(uncon. `-$863`)* |

**`P001` BRRRR Double-Entry Proof (Resolving `#12` Bug Check):** Under locked terms (`85% P`, `$1,500` fee, `L_p`-first, smooth `16.04%` contingency), unconstrained `75% ARV` refi (`$190,500`):
`C_pre = $47,938.46` | `CashBack = $28,137.50` | `CLID = $19,800.96` → **`CLID + CashBack = $19,800.96 + $28,137.50 = $47,938.46` (exact to `< 1e-6`!)** — monthly CF = **`-$99.84/mo`**, `DSCR_econ = 0.92×` vs `DSCR_lender = 1.39×`. Auto-sizing drops refi to **`69.24%` ARV (`$175,864`)**, raising `CLID` to `$34,071` to reach `$0.00/mo`.

### 7.2 `P001`–`P003`: Raw Feed vs. Market-Adjusted Stress (`10,000` Trials)

| ID | Scenario *(Rent / Rehab `R₀`)* | Flip `NFP` (`P10` / `P(Loss)`) | BH `CF/mo` (`P10` / `P(CF<0)`) | BRRRR Auto-LTV (`CLID` / `CF`) | Operational Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`P001`** | **Raw Feed** (`$2,660` / `$25k`) | `+$32,628` (`+$3,446` / `7.9%`) | `+$402` (`+$75` / `5.5%`) | `69.2%` (`$34,071` / `$0`) | Passes `#12/14` **conditional** — fragile! |
| **`P001`** | **Stress 2BR SAFMR** (`$1,450` / `$39.5k`, `$20/sf`) | **`+$13,425`** (`-$16,959` / **`27.1%`**) | **`-$426`** (`-$610` / **`99.6%`**) | `21.5%` (`$170,773` / `$0`; *uncon `-$927`!*) | **Destroyed by realistic rent & rehab** |
| **`P001`** | *3BR-swap memo (`$1,910` / `$39.5k`)* | *`+$13,425` (`-$17,475` / `28.2%`)* | *`-$111` (`-$343` / `73.7%`)* | *`39.6%` (`$125,807` / `$0`)* | Even if miskeyed `3bd/2ba`, BH bleeds! |
| **`P002`** | **Raw Feed** (`$1,520` / `$33k`) | `-$6,237` (`-$38,320` / `69.7%`) | `-$361` (`-$548` / `98.8%`) | `33.8%` (`$160,688` / `$0`) | Quarantined PO-Box; fails both tracks |
| **`P002`** | **Stress ATL 4BR** (`$2,550` / `$61.6k`, `$20/sf`) | **`-$40,457`** (`-$77,100` / `97.0%`) | **`+$343`** (`+$45` / **`7.4%`**) | `74.7%` (`$93,290` / `$0`) | **BH FLIPS positive if feed fixed!** |
| **`P003`** | **Raw Feed** (`$3,900` / `$56k`) | `-$23,447` (`-$76,726` / `78.9%`) | `-$305` (`-$779` / `81.6%`) | `46.8%` (`$239,938` / `$0`) | Quarantined PO-Box; fails both tracks |
| **`P003`** | **Stress FW 3BR** (`$2,273` / `$56k`) | `-$23,447` (`-$77,765` / `79.5%`) | **`-$1,418`** (`-$1,733` / **`100.0%`**) | `10.5%` (`$398,979` / `$0`; *uncon `-$1,976`!*) | Catastrophic TX tax + HOA + 1ba drag |

### 7.3 Full 14-Deal Ranked Table, Multi-Track Showdown, Watchlist & Quarantine

| Rank | ID | City, ST | Best Track *(Passes)* | `S_raw` | `C` | `γ(C)` | **`S_adj`** | Key Metric | `P10` Floor | Cond.? | `P(Top-3)` (±SE) | `P(#1)` |
| ---: | :--- | :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- | :---: | :--- | ---: |
| **1** | **`P010`** | Charlotte, NC | **`bh`** *(`flip,bh,brrrr`)* | `100.00` | `0.900` | `0.980` | **`98.00`** | `$988/mo` (`16.7%`) | `$753/mo` | NO | **`91.9%`** (±0.27%) | `35.4%` |
| **2** | **`P006`** | Charlotte, NC | **`flip`** *(`flip`)* | `94.78` | `1.000` | `1.000` | **`94.78`** | `NFP $66,799` (`14.3%`) | `$43,211` | NO | **`72.0%`** (±0.45%) | **`58.7%`** |
| **3** | **`P012`** | Atlanta, GA | **`flip`** *(`flip,bh`)* | `92.33` | `0.900` | `0.980` | **`90.49`** | `NFP $62,953` (`18.4%`) | `$44,378` | NO | **`54.7%`** (±0.50%) | `3.3%` |
| 4 | `P007` | Indianapolis, IN | `bh` *(`bh`)* | `87.60` | `0.900` | `0.980` | `85.85` | `$476/mo` (`11.7%`) | `$283/mo` | NO | `30.0%` (±0.46%) | `1.2%` |
| 5 | `P005` | Atlanta, GA | `flip` *(`flip`)* | `85.61` | `1.000` | `1.000` | `85.61` | `NFP $57,387` (`12.9%`) | `$35,914` | NO | `37.5%` (±0.48%) | `1.4%` |
| 6 | `P011` | Fort Worth, TX | `flip` *(`flip`)* | `86.82` | `0.850` | `0.970` | `84.22` | `NFP $65,283` (`22.1%`) | `$31,009` | NO | `7.2%` (±0.26%) | `0.0%` |
| 7 | `P034` | Charlotte, NC | `flip` *(`flip`; null rent)* | `76.23` | `0.855` | `0.971` | `74.02` | `NFP $48,494` (`15.4%`) | `$31,131` | NO | `2.6%` (±0.16%) | `0.0%` |
| 8 | `P013` | Columbus, OH | `flip` *(`flip,bh`)* | `71.50` | `1.000` | `1.000` | `71.50` | `NFP $43,042` (`17.9%`) | `$29,508` | NO | `1.1%` (±0.10%) | `0.0%` |
| 9 | `P004` | Fort Worth, TX | `flip` *(`flip`)* | `71.15` | `1.000` | `1.000` | `71.15` | `NFP $44,452` (`13.7%`) | `$27,903` | NO | `2.7%` (±0.16%) | `0.0%` |
| 10 | `P009` | Jacksonville, FL | `bh` *(`bh`)* | `61.32` | `0.900` | `0.980` | `60.09` | `$404/mo` (`8.6%`) | `$192/mo` | NO | `0.4%` (±0.06%) | `0.0%` |
| 11 | `P038` | Indianapolis, IN | `flip` *(`$0`→`$22.65k` floor)* | `61.12` | `0.723` | `0.945` | `57.73` | `NFP $41,958` (`19.5%`) | `$17,046` | YES | `0.0%` (±0.00%) | `0.0%` |
| 12 | **`P001`** | Fort Worth, TX | **`bh`** *(`flip,bh`)* | `56.29` | `0.633` | `0.927` | **`52.17`** | `$402/mo` (`6.6%`) | `$75/mo` | **YES** | **`0.0%`** (±0.00%) | `0.0%` |
| 13 | `P008` | Charlotte, NC | `bh` *(`bh`)* | `49.42` | `0.900` | `0.980` | `48.43` | `$393/mo` (`6.9%`) | `$180/mo` | NO | `0.0%` (±0.01%) | `0.0%` |
| 14 | `P033` | Columbus, OH | `bh` *(`bh`; null ARV)* | `39.17` | `0.704` | `0.941` | `36.85` | `$444/mo` (`8.7%`) | `$172/mo` | YES | `0.0%` (±0.00%) | `0.0%` |

*(Multi-track showdown `S_adj`: `P010` → `bh 98.00` > `brrrr 85.73` > `flip 74.58`; `P012` → `flip 90.49` > `bh 58.64` [brrrr fail]; `P013` → `flip 71.50` > `bh 70.42` [brrrr fail]; `P001` → `bh 52.17` > `flip 41.33` [brrrr fail]. **`P011`** passes Flip at `#6` (`84.22`) while its unconstrained 75% BRRRR is **blocked as `CASH_OUT_TRAP`**: `CLID -$5,218`, `CF -$827/mo`!)*

- **Negotiation Watchlist (`3` deals — `DOM >= 45d`, `list <= 1.25×MAO`):** **`P014`** (FW TX, `62d`, list `$218,000`, MAO `$189,821`, **`12.9%` disc.**), **`P015`** (ATL GA, `79d`, list `$232,000`, MAO `$198,685`, **`14.4%` disc.**), **`P016`** (Columbus OH, `54d`, list `$154,000`, MAO `$124,314`, **`19.3%` disc.**).
- **Stage 0 Quarantined (`8` deals):** `P002` (`NON_RESIDENTIAL_ZIP:30353`), `P003` (`NON_RESIDENTIAL_ZIP:76147`), `P031` (`NON_ACTIVE:Pending`), `P032` (`NON_ACTIVE:Sold`), `P035` (`NON_RESIDENTIAL_ZIP:75221`), `P037` (`INVALID_SQFT`), `P039` (`DUPLICATE_ADDRESS_ZIP` of `P004`), `P040` (`LIST_GT_150PCT_ARV` + `1bd/5ba`).
- **Rejected (`15` deals):** `P017`–`P030`, `P036` (`ARV < list`).

### 7.4 Exact Brent Break-Even Kill-Switches & Tornado Sensitivities

| ID | Flip BE ARV (`NP=0`, cushion) | Flip BE Rehab Headroom | Flip BE Hold Delay | BH BE Rent (`CF=0`, cushion) | BH BE Rate | BRRRR BE ARV (`CLID=0`) |
| :--- | :--- | ---: | ---: | :--- | ---: | ---: |
| **`P010`** | `$162,286` (`-22.7%`) | `$44,517` | `+918d` | `$1,035` (`-58.2%`) | `N/A` *(>25%)*\* | `$206,984` |
| **`P006`** | `$396,404` (`-15.3%`) | `$66,799` | `+628d` | `$2,693` (`-2.1%`) | `7.54%` | `$509,427` |
| **`P012`** | `$274,598` (`-19.7%`) | `$62,953` | `+780d` | `$2,273` (`-25.5%`) | `12.56%` | `$354,266` |
| **`P007`** | `$155,940` (`+2.6%`) | `-$3,684` | `-76d` | `$1,384` (`-33.4%`) | `14.56%` | `$201,845` |
| **`P001`** | `$218,917` (`-13.8%`) | `$32,628` | `+472d` | `$2,073` (`-22.1%`) | `11.96%` | `$281,239` |
| **`P002`** | `$258,701` (`+2.7%`) | `-$6,237` | `-79d` | `$2,048` (`+34.7%`) | `2.98%` | `$334,289` |
| **`P003`** | `$474,753` (`+5.7%`) | `-$23,447` | `N/A` | `$4,346` (`+11.4%`) | `5.42%` | `$609,720` |

*\*`P010` BH BE Rate returns `N/A` because `brent_root` searches `[0.5%, 25.0%]` and `P010`'s tiny `$69,000` loan stays cash-flow positive above `25.0%` annual interest (`NOI = $17,504` > `ADS = $17,260` @ `25%`, `CF = +$20.30/mo`).*

**Top Tornado Drivers (`low` → `high`, total `swing`):**
- **`P006` Flip (`$66,799` base):** `ARV ±15%` **`$1,303 → $132,296`** (`$130,993` swing) · `Rehab −10%/+50% R₀` `$87,114 → $48,114` (`$39,000`) · `Sell ±2%` `$76,159 → $57,439` (`$18,720`) · `Hold −30/+120d` `$69,989 → $54,040` (`$15,949`) · `Bridge ±200 bps` (`$5,289`) · `Tax ±0.5%` (`$1,271`).
- **`P010` BH (`$988/mo` base):** `Rent ±20%` **`$649 → $1,327`** (`$678/mo` swing) · `Vacancy 3–15%` `$1,079 → $805` (`$274`) · `Rate ±200 bps` `$1,078 → $891` (`$187`) · `Tax ±0.5%` `$1,075 → $900` (`$175`).
- **`P001` Flip (`$32,628` base):** `ARV ±15%` **`-$2,807 → $68,064`** (`$70,871` swing) · `Rehab −10%/+50% R₀` `$39,137 → $24,137` (`$15,000`) · `Hold −30/+120d` `$34,704 → $24,326` (`$10,377`) · `Sell ±2%` (`$10,160`).
- **`P003` BH (`-$305/mo` base):** `Rent ±20%` `-$839 → +$228` (`$1,067/mo` swing) · `Rate ±200 bps` `+$26 → -$663` (`$690`) · **`HOA $0–$450/mo`** `-$55 → -$505` (`$450/mo` swing — proving why missing HOA must *never* default to `$0`!).

### 7.5 10,000-Trial Correlated Copula Monte Carlo Stability

- **Copula & Marginals (`seed = 42`, per-property CRN, min eigenvalue `= 0.3956` PSD):** `6×6` Gaussian copula correlating ARV (`Student-t, ν=5, σ=6%/9%`), Rent (`Student-t, ν=6, σ=7%/12%`, `r=+0.40` w/ ARV), **Rehab directly on `R₀`** (shifted lognormal, floor `0.90`, `median=1.00/P90≈1.18` clean vs `1.08/1.43` unverified, `r=+0.60` w/ Hold), Hold delay (`Gamma(2, 12/18d)`), Vacancy (`Beta(4.2, 55.8)`, `mean=7%`, `r=-0.30` w/ Rent), and Rate shock (`Normal σ=65 bps`, `r=-0.25` w/ ARV), plus independent `Triangular($150, $250, $400)` HOA when missing on TH/Condo.
- **Global Rank Stability:** **Kendall's `τ`:** Mean **`0.6986`** (Median `0.7143`, `P10 = 0.5604`) | **Spearman's `ρ`:** Mean **`0.8431`** (Median `0.8637`, `P10 = 0.7187`).
- **Honest Explanation of `τ = 0.6986 < 0.75` (NOT a Bug!):**
  1. **Tight mid-tier clustering:** `#4 P007 (85.85)`, `#5 P005 (85.61)`, and `#6 P011 (84.22)` sit within **`1.63 pts`**, and `#7–#9` (`74.02–71.15`) sit within **`2.87 pts`** — naturally swapping positions under `±6%–9%` ARV and `±7%–12%` rent shocks.
  2. **Deterministic contingency vs `R₀`-centered MC:** Deterministic flips deduct `c = 14%–22%` contingency up front, whereas clean MLS MC centers rehab at `1.00·R₀` (`mean ≈ 1.04·R₀`). Consequently, **`P006` (`C=1.000`, uncapped `100.0`) takes `P(Rank #1) = 58.7%` vs `P010` (`C=0.900`, capped `98.0` by `γ=0.980`) at `35.4%`** (pairwise **`P(P006 > P010) = 0.6055`** vs `P(P010 > P006) = 0.3945`). Importantly, **all 3 deterministic picks stay dominant (`P(Top-3): 91.9%, 72.0%, 54.7%`)** while `P001` scores **`0.0%` Top-3**.
- **Top-3 Tail Risk (`CVaR₉₅`):** `P010` BH **`+$589/mo`** (`0.0%` neg CF) · `P006` Flip **`+$12,870`** (`0.9%` loss) · `P012` Flip **`+$22,931`** (`0.4%` loss) — compare against `P001` Flip **`-$20,783`** (`7.9%` raw loss, **`-$43,593`** stressed!).

### 7.6 Automated Verification Suite Summary (`21/21` PASSED, Exit Code `0`)

`PMT` PV identity (`2.21e-09`) · Flip unlevered/levered reconciliation (`3.64e-11`) · `XIRR` NPV root (`9.64e-11`) · Closed-form MAO all branches (`$0.0000` err) · Rental leverage identity · `GA HB 586` (`6/62mo = $0`, `63/360mo = $442.50`) · GA sell-only transfer tax (`$2,796` exact) · TX TDI Mar 1 2026 formula · `CLID <= 0` winner (`P010`) vs trap (`P011`) · Negative `NOI` (`-$4,313`, DSCR `-0.35×`) · All-cash `L = 0` (`DSCR = None`) · Null ARV (`P033` → `['bh']`) · Null rent (`P034` → `['flip']`) · `$0` repair 1962 (`P038` → `$22,650` floor) · `ARV < list` (`P036`) & `EAR(-1.25) = -1.0` · Exact 8-deal Stage-0 quarantine · Missing TH HOA imputation (`$250` vs `$240`) · Smooth `$20/sf` ramp (`ΔNFP = $50.81`) · **IIA `|ΔS_adj| = 0.000000000000`** vs naive min-max reversal · Compensation-paradox knockout · Copula PSD (`min eig = 0.3956`).

---

## 8. Mobile Parking-Lot UX ("30 Seconds on a Phone") & Trust Architecture

### 8.1 Cognitive & Ergonomic Design Rules

- **Working Memory (Cowan, 2001) & Progressive Disclosure (Nielsen, 2006):** Layer 1 caps strictly at **4 hero numeric chunks**, **1 strategy pill**, and **max 2 `$`-impact inline flags** (Ancker et al., 2017: `-30%` alert acceptance per extra alert per encounter!).
- **Mobile Reach & Sunlight Legibility (Hoober, 2013; Clark, 2015; WCAG 2.2):** Primary actions sit in the lower thumb zone (`>= 48 × 48 CSS px`, exceeding Apple HIG `44 pt` & WCAG 2.5.5 AAA). Default high-contrast light palette **`>= 7:1`** (WCAG 1.4.6 AAA for outdoor glare). Redundant shape + icon + text (WCAG 1.4.1 colorblind safe). `tabular-nums` alignment, tap-only (no hover tooltips), offline-cached PWA for suburban cell dead zones.
- **10-Minute Budget:** `0:00–0:30` scan Funnel + Top 3 → `0:30–3:30` Tap-to-Trace on Top 3 → `3:30–6:00` Side-by-Side Matrix → `6:00–9:00` Quarantine spot-check + 10s Pre-Call Check → `9:00–10:00` 1-tap MAO text to seller/wholesaler.

### 8.2 Real-Data `~390 px` Wireframe A — Triage Home (`P010`, `P006`, `P012`)

```text
+------------------------------------------+
| MAYA DEALS · [85% Bridge|Cash]  [☀] [⚙]  |
+------------------------------------------+
| [40]→[8 quar]→[15 rej]→[*3*]|[3 wtch]    |
+------------------------------------------+
| TOP 3 TO INSPECT FIRST     (Tap #=Trace) |
|                                          |
| ╔══════════════════════════════════════╗ |
| ║ #1 · 98 pts ▾  P010   [RENT|FLIP|BR] ║ |
| ║ 715 N Summit, Charlotte NC 28208     ║ |
| ║──────────────────────────────────────║ |
| ║  MONTHLY CF        CASH-ON-CASH      ║ |
| ║  +$988/mo  (↗)     16.7%     (↗)     ║ |
| ║  ($11.9k/yr)       ($71.1k cash in)  ║ |
| ║                                      ║ |
| ║  NOI DSCR          P10 MO. CF        ║ |
| ║  3.10x     (↗)     +$753/mo  (↗)     ║ |
| ║  (w/ CapEx)        (0.0% neg CF)     ║ |
| ║──────────────────────────────────────║ |
| ║ [■ C=0.90] [▲ Wholesaler email]      ║ |
| ║ BRRRR: ■ FULL RECOVERY (+$2.2k out)  ║ |
| ║                                      ║ |
| ║ Why #1 > #4 (P007): +$512/mo CF &    ║ |
| ║ +$471/mo P10 floor; same C=0.90.     ║ |
| ║──────────────────────────────────────║ |
| ║ List $92k · Flip MAO $105.6k (+14.7%)║ |
| ║ [ Compare ]  [ Trace / Edit > ]      ║ |
| ╚══════════════════════════════════════╝ |
| ┌──────────────────────────────────────┐ |
| │ #2 · 94.8 pts ▾ P006  [FLIP] ■C=1.00 │ |
| │ +$66.8k · $81.4k · P10 +$43.2k · -15%│ |
| └──────────────────────────────────────┘ |
| ┌──────────────────────────────────────┐ |
| │ #3 · 90.5 pts ▾ P012 [FLIP|RENT]▲.90 │ |
| │ +$63.0k · $57.0k · P10 +$44.4k · -20%│ |
| └──────────────────────────────────────┘ |
+------------------------------------------+
| [★ Top 3] [⇄ Compare] [⊘ Quar:8] [≡]    |
+------------------------------------------+
```

*(Strictly 4 hero numeric chunks on Card #1; `98 pts ▾` is a subordinate `12 px` tappable sort chip! Notice the natural mix `bh + flip + flip`, so no Diversity Swap Banner is triggered.)*

### 8.3 Real-Data `~390 px` Wireframe B — Layer-2 Tap-to-Trace Drawer (`P006` Flip)

```text
+------------------------------------------+
|             ━━━ drag ━━━                 |
| TRACE: Net Flip Profit    [Reset]  [ X ] |
| P006 · Charlotte NC 28205 · FLIP (85% B) |
+------------------------------------------+
| SORT SCORE TRACE  (Fixed Anchors, IIA)   |
| NFP 29.8/35 + Vel 30.0/30 + P10 35.0/35  |
| = 94.8 raw × 1.00 (C=1.00) = 94.8 pts    |
+------------------------------------------+
| FORMULA LINEAGE  (Verified Exact)        |
|   ARV Estimate           $468,000 [VERF] |
| - Sell Costs             -$32,106 [ASSM] |
| - Purchase (List)       -$262,000 [FEED] |
| - Rehab + 21.25% Cont.   -$78,815 [VERF] |
| - Buy Closing             -$2,972 [ASSM] |
| - Carry (NC/ins/util)     -$4,171 [ASSM] |
| - Debt (pts/fee/int)     -$21,136 [ASSM] |
| ---------------------------------------- |
| = NET PROFIT (pre-tax)    $66,799        |
|   EAR+30d 188% | XIRR 335% | P(Loss) 0.9%|
|   After-Tax: $45.7k (24%QBI) / $37.5k SchC|
+------------------------------------------+
| BREAK-EVEN KILL SWITCHES (Brent exact)   |
| ARV Drop:    [████████░░░░]  -15.3%      |
|   $468k -> $396.4k (= $0)                |
| Rehab Jump:  [█████████░░░]  +$66.8k     |
| Hold Slip:   [██████████░░]  +628 days   |
+------------------------------------------+
| WHAT-IF SLIDERS  (Dietvorst control)     |
| Offer: $262k [───●────]  Rehab: $65k [●] |
| ARV %:   0%  [───●────]  Hold: 5.8mo [●] |
+------------------------------------------+
| [✓ Pre-Call Check]   [Copy MAO Text ↗]   |
+------------------------------------------+
```

*(Arithmetic verified: rounded lines `$468,000 − $32,106 − $262,000 − $78,815 − $2,972 − $4,171 − $21,136 = $66,800`, `$1` line-item rounding vs exact `$66,799.36`; `P006` score bar `0.35×85.09 + 0.30×100 + 0.35×100 = 94.78` exact!)*

### 8.4 Real-Data `~390 px` Wireframe C — Side-by-Side Comparison Matrix (`Zone A` vs `Zone B`)

```text
+------------------------------------------+
| ← COMPARE TOP 3     [+ #4 P007] [Toggle] |
+----------------+------------+------------+
| METRIC (Sticky)| #1 P010    | #2 P006    |
|                | RENT*      | FLIP   (→) |
+----------------+------------+------------+
| ▸ ZONE A: UNIVERSAL ANCHORS              |
| Cash Needed    | $71.1k     | $81.4k     |
| P10 Downside   | +$753/mo   | +$43.2k    |
| Kill Cushion   | -58% Rent  | -15% ARV   |
| Data Trust     | ■ C=0.90   | ■ C=1.00   |
| List vs MAO    | $92k/$106k | $262/$281k |
| Rank Edge      | +$512 CF   | Cleanest   |
|  vs #4 (P007)  | +$471 P10  | $66.8k NFP |
+----------------+------------+------------+
| ▸ ZONE B: STRATEGY-NATIVE (No Blending)  |
| [Rent] Mo. CF  | +$988/mo   | — (flip)   |
| [Rent] CoC     | 16.7%      | — (flip)   |
| [Rent] NOI DSCR| 3.10x      | — (flip)   |
| [Flip] Profit  | — (switch) | +$66.8k    |
| [Flip] Margin  | — (switch) | 14.3% ARV  |
| [Flip] Hold    | — (switch) | 5.8 mo     |
+----------------+------------+------------+
| [← Swipe for #3 P012 & #4 P007] [Share]  |
+------------------------------------------+
```

*(Desktop `>= 1024 px` displays all 4 columns `#1 P010 | #2 P006 | #3 P012 | #4 P007` simultaneously + `P10/P50/P90` dot-range sparklines. Dual-eligible deals like `P010`, `P012`, and `P001` switch views via pill — never averaged!)*

### 8.5 Real-Data `~390 px` Wireframe D — Quarantine Bucket (`P002`, `P003`) & Contrastive Cards

```text
+------------------------------------------+
| ← QUARANTINED (8)    "Fix to Re-Score"   |
| Excluded from Top 3 — never deleted      |
+------------------------------------------+
| ╔══════════════════════════════════════╗ |
| ║ ⊘ P002 · 2716 Willow Ln  [FIX REQ'D] ║ |
| ║   Atlanta, GA 30353 (SFR · 3,082 sf) ║ |
| ║   • PO Box-only ZIP (30353, no ZCTA) ║ |
| ║   ◆ Rent -40.4% low? ($1,520/$0.49sf)║ |
| ║     ATL 4BR $2,550 -> BH +$343/mo!   ║ |
| ║   [ Correct ZIP ] [ Verify Rent ]    ║ |
| ╚══════════════════════════════════════╝ |
| ╔══════════════════════════════════════╗ |
| ║ ⊘ P003 · 6302 Maple Ct   [FIX REQ'D] ║ |
| ║   Fort Worth, TX 76147 (TH · 3/1)    ║ |
| ║   • PO Box-only ZIP (76147, no ZCTA) ║ |
| ║   ▲ HOA $250/mo IMPUTED (+72% FMR)   ║ |
| ║   ◆ DOM 74d · Leverage (-18.7% MAO)  ║ |
| ║   [ Correct ZIP ] [ View Raw JSON ]  ║ |
| ╚══════════════════════════════════════╝ |
+------------------------------------------+
```

**Deterministic Contrastive Explanations (Miller, 2019; Wang & Benbasat, 2007 — Zero LLM Prose):**
- **`#1 P010` vs `#4 P007`:** *"Beat `#4` (`P007`, `85.9` pts) by **`+$512/mo` cash flow** and **`+$471/mo` `P10` downside floor**; same `C = 0.90` confidence (`P010` also clears Flip & clean `CLID = -$2,205` BRRRR)."*
- **`#2 P006` vs `#5 P005`:** *"Beat `#5` (`P005`, `85.6` pts) by **`+$9,412` Net Profit** and **`+$7,297` `P10` floor**; both `C = 1.00` verified (`P006` sits `1.4 pp` stronger on Margin/ARV)."*

### 8.6 Day 1 → Week 12 Trust Calibration & Anti-Automation-Bias Safeguards

| Stage | Timeline | Trust Mechanism *(Cited)* | Maya's Action (`<1 min`) | Target KPI |
| :--- | :--- | :--- | :--- | :--- |
| **Onboarding** | Day 1 | `"Run your last 3 deals"` check + editable defaults Day 1 (Dietvorst et al., 2018) | Confirm tax/closing/OpEx; test 1 slider | First focus `<= 30 s`; triage `<= 10 min` |
| **Exploration** | Wk 1–2 | 1-tap override reason chips (`[Bad block]`, `[Seller motivated]`, `[Rent off]`, `[Roof/MEP]`) | Tap 1 chip on manual swaps | `100%` overrides logged |
| **Calibration** | Wk 3–6 | Walkthrough actuals (3 fields: `Rehab Bid`, `Agent ARV`, `Comp Rent`) → *human-approved* bias update (Kulesza et al., 2015) | Enter 3 numbers; `Accept` / `Keep` | Signed rehab/rent bias trending toward `0` |
| **Calibrated** | Wk 7–12 | `Predicted vs Actual` scatter + Top-3→LOI hit rate dashboard (Lee & See, 2004) | Monthly 5-min review | `>= 2×` offers/hour; calibrated override rate |

**Anti-Automation-Bias Guardrails (Skitka et al., 1999; Buçinca et al., 2021):** (1) **Zero letter-grade halos** (`A+`, `"HOT DEAL"` banned); (2) **Commit-Point-Only 10s Pre-Call Check** when tapping `[Copy MAO Text]` — 3 boxes confirming address/ZIP & beds/baths, kill-switch reviewed, rehab/rent verified or flagged to ask seller (*never* added to passive browsing!); (3) **Weekly `"Hidden Miss"` card** surfacing 1 random near-miss/Watchlist property to catch omission errors; (4) **Capability footer** reminding Maya this ranks *what to inspect*, not *what to buy*.

---

## 9. Authoritative References

### Real Estate Underwriting, Statutes, Tax & Market Data
1. **ATTOM Data Solutions (2026).** *2025 Year-End U.S. Home Flipping Report* (median gross profit `$65,981`, `25.5%` gross ROI, `163d` avg hold). https://www.attomdata.com/
2. **Texas Constitution Art. VIII, § 29.** Prohibition on state real estate transfer tax (`0%`). https://www.findlaw.com/
3. **Texas Department of Insurance (TDI).** *Promulgated Basic Premium Schedule, Order No. 2025-9697 (eff. Mar 1, 2026)* (`$780 + 0.00494 × (A − $100,000)`).
4. **Tarrant County / Fort Worth ISD Tax Digest (2026).** Combined non-homestead rate `$2.227049/$100` (`FWISD 1.029099 + City 0.705650 + Tarrant 0.186000 + JPS 0.159000 + TCC 0.120000 + TRWD 0.027300`).
5. **Fulton County / City of Atlanta / APS Tax Digest (2025).** `40.909 mills × 0.40 = 1.63636%` non-homestead. https://www.fultoncountyga.gov/ · https://www.atlantaga.gov/
6. **Georgia O.C.G.A. § 48-6-1** (real estate transfer tax, `$1.00/$1,000` sell-side default) & **O.C.G.A. § 48-6-60/61 as amended by GA HB 586 (eff. July 1, 2025)** (`$1.50/$500` intangible recording tax only on notes `> 62 months`). https://dor.georgia.gov/
7. **Fannie Mae Selling Guide** (Eligibility Matrix `75% LTV` LLPA cliff; Cash-Out Refi `75%` / `12-mo` loan-age seasoning; `B3-4.1-01` `6-mo PITIA` reserves) & **Freddie Mac Seller/Servicer Guide / PMMS**. https://www.fanniemae.com/ · https://www.freddiemac.com/
8. **HUD / FHA `24 CFR § 203.37a`** (90-day anti-flipping rule & 91–180d second appraisal) & **FY 2026 HUD Small Area Fair Market Rents (SAFMR)** (`76114`: 2BR `$1,450`, 3BR `$1,910`). https://www.hud.gov/
9. **IRS Publication 527** (*Residential Rental Property* — MACRS 27.5-yr depreciation), **IRC § 1031**, **IRC § 199A (QBI)**, **SSA 2026 Wage Base (`$184,500`)**, *Suburban Realty Co. v. U.S.* https://www.irs.gov/
10. **Appraisal Institute / CCIM Institute / IREM / NAA** income-property OpEx & CapEx reserve benchmarks; **J Scott** (*The Book on Estimating Rehab Costs*); **Houzz Research (2025/2026)** (*U.S. Houzz & Home Study*: `~37%` over budget vs `~3%` under); **FHFA HPI** (`1991–2025` `~5.9%` nominal CAGR); **Zillow Group** (*Zestimate Accuracy*: `~1.8%` on-market vs `~7.2%` off-market, https://www.zillow.com/z/zestimate/); **Zip-Codes.com** USPS classification (`76114` standard; `30353`, `76147`, `75221` PO-Box-only).

### Multi-Criteria Decision Analysis (MCDA) & Risk Theory
11. **Arrow, K. J. (1951).** *Social Choice and Individual Values.* Wiley. **Arrow, K. J., & Raynaud, H. (1986).** *Social Choice and Multicriterion Decision-Making.* MIT Press.
12. **Bawa, V. S. (1975).** Optimal rules for ordering uncertain prospects. *J. Financial Economics*, 2(1), 95–121.
13. **Belton, V., & Gear, T. E. (1983).** On a short-coming of Saaty's method of analytic hierarchies. *Omega*, 11(3), 228–230. https://doi.org/10.1016/0305-0483(83)90047-6
14. **Belton, V., & Stewart, T. J. (2002).** *Multiple Criteria Decision Analysis: An Integrated Approach.* Kluwer. https://doi.org/10.1007/978-1-4615-1495-4
15. **Dawes, R. M. (1979).** The robust beauty of improper linear models in decision making. *American Psychologist*, 34(7), 571–582.
16. **Einhorn, H. J. (1970).** Use of nonlinear, noncompensatory models in decision making. *Psychol. Bull.*, 73(3), 221–230.
17. **Fishburn, P. C. (1977).** Mean-risk analysis with risk associated with below-target returns. *Am. Econ. Rev.*, 67(2), 116–126.
18. **Flyvbjerg, B., Holm, M. K. S., & Buhl, S. L. (2002).** Underestimating costs in public works projects. *JAPA*, 68(3), 279–295.
19. **García-Cascales, M. S., & Lamata, M. T. (2012).** On rank reversal and TOPSIS method. *Math. Comput. Modelling*, 56(5–6), 123–132. https://doi.org/10.1016/j.mcm.2011.12.022
20. **Keeney, R. L., & Raiffa, H. (1976).** *Decisions with Multiple Objectives.* Wiley. **Luce, R. D., & Raiffa, H. (1957).** *Games and Decisions.* Wiley.
21. **Saaty, T. L. (1990).** How to make a decision: The analytic hierarchy process. *EJOR*, 48(1), 9–26. https://doi.org/10.1016/0377-2217(90)90057-I
22. **Simon, H. A. (1956).** Rational choice and the structure of the environment. *Psychol. Rev.*, 63(2), 129–138. https://doi.org/10.1037/h0042769
23. **Sortino, F. A., & Price, L. N. (1994).** Performance measurement in a downside risk framework. *J. Investing*, 3(3), 59–64.

### Rapid Decision UX, Cognitive Load, XAI & Trust Calibration
24. **Ancker, J. S., et al. (2017).** Effects of workload, work complexity, and repeated alerts on alert fatigue. *BMC Med. Inform. Decis. Mak.*, 17, Art. 36. https://doi.org/10.1186/s12911-017-0430-8
25. **Buçinca, Z., Malaya, M. B., & Gajos, K. Z. (2021).** To Trust or to Think: Cognitive Forcing Functions. *Proc. ACM Hum.-Comput. Interact. (CSCW1)*. https://doi.org/10.1145/3449287
26. **Clark, J. (2015).** *Designing for Touch.* A Book Apart.
27. **Cowan, N. (2001).** The magical number 4 in short-term memory. *Behavioral and Brain Sciences*, 24(1), 87–114. https://doi.org/10.1017/S0140525X01003922
28. **Dietvorst, B. J., Simmons, J. P., & Massey, C. (2015).** Algorithm aversion. *JEP: General*, 144(1), 114–126. https://doi.org/10.1037/xge0000033 · **(2018).** Overcoming algorithm aversion. *Management Science*, 64(3), 1155–1170. https://doi.org/10.1287/mnsc.2016.2643
29. **Hoober, S. (2013).** How Do Users Really Hold Mobile Devices? *UXmatters*. https://www.uxmatters.com/mt/archives/2013/02/how-do-users-really-hold-mobile-devices.php
30. **Kulesza, T., Burnett, M., Wong, W.-K., & Stumpf, S. (2015).** Principles of explanatory debugging. *IUI '15*, pp. 126–137. https://doi.org/10.1145/2678025.2701399
31. **Lee, J. D., & See, K. A. (2004).** Trust in automation. *Human Factors*, 46(1), 50–80. https://doi.org/10.1518/hfes.46.1.50_30392
32. **Miller, T. (2019).** Explanation in artificial intelligence: Insights from the social sciences. *Artificial Intelligence*, 267, 1–38. https://doi.org/10.1016/j.artint.2018.07.007
33. **Nielsen, J. (2006).** *Progressive Disclosure.* NN/g. https://www.nngroup.com/articles/progressive-disclosure/ · **Pernice, K. (2017).** *F-Shaped Pattern.* NN/g. https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content/
34. **Parasuraman, R., & Riley, V. (1997).** Humans and automation: Use, misuse, disuse, abuse. *Human Factors*, 39(2), 230–253. https://doi.org/10.1518/001872097778543886
35. **Skitka, L. J., Mosier, K. L., & Burdick, M. (1999).** Does automation bias decision-making? *IJHCS*, 51(5), 991–1006. https://doi.org/10.1006/ijhc.1999.0252
36. **Sweller, J. (1988).** Cognitive load during problem solving. *Cognitive Science*, 12(2), 257–285. https://doi.org/10.1207/s15516709cog1202_4
37. **Wachter, S., Mittelstadt, B., & Russell, C. (2018).** Counterfactual explanations without opening the black box. *Harv. J.L. & Tech.*, 31(2), 841–887. https://doi.org/10.2139/ssrn.3063289
38. **Wang, W., & Benbasat, I. (2007).** Recommendation agents: Effects of explanation facilities on trusting beliefs. *JMIS*, 23(4), 217–246. https://doi.org/10.2753/MIS0742-1222230410
39. **W3C WCAG 2.2** (`SC 1.4.1`, `1.4.3`, `1.4.6`, `1.4.11`, `2.5.5`, `2.5.8`), **Apple HIG (`44×44 pt`)**, & **Google Material Design (`48×48 dp`)**.
