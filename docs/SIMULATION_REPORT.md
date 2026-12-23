# 52-Week Latent Ground-Truth Oracle Simulation Report (BayesGate v2)

Generated programmatically from [`output/simulation_52wk_results.json`](output/simulation_52wk_results.json) by [`simulate_unseen.py`](simulate_unseen.py).
Runtime: **15.59s** | Reproducibility SHA-256 (excluding timing): `a4b716fe6233ac26017513ff3901587b3e8b8b10d0afcaca0b6610df69cf4f1a` | Seed: `2026`.

---

## 1. Executive Summary (Overall, 52 Weeks × 40 Listings = 2,080 Properties)

| Ranker | Picks | Win Rate | Track Win | Blowup Rate | Dead/Corrupt | Mean Val/Pick | Weekly Total | P10 | CVaR90 | NDCG@3 | Prec@3 | Regret/Wk |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 155 | 62.6% | 60.0% | 11.0% | 1.9% | $52,450 | $156,342 | -$12,884 | -$27,390 | 0.703 | 0.625 | $34,465 |
| Naive 70%-Rule | 156 | 56.4% | 56.4% | 22.4% | 15.4% | $42,980 | $128,939 | -$15,000 | -$19,059 | 0.554 | 0.564 | $66,301 |
| Naive 1%-Rule | 156 | 32.0% | 11.5% | 34.6% | 10.9% | -$2,029 | -$6,086 | -$15,000 | -$16,574 | 0.217 | 0.321 | $160,419 |
| Min-Max Weighted Sum | 156 | 53.2% | 53.2% | 17.9% | 10.9% | $37,417 | $112,252 | -$15,000 | -$15,850 | 0.467 | 0.532 | $86,915 |

- **Bottom Line:** Across **52 weeks** and **10 unseen U.S. metros** (zero overlap with `market_data.CITY_MARKET_PARAMS`), **BayesGate v2** achieved a **62.6%** Top-3 True Win Rate and **11.0%** Blowup Rate (with **1.9%** dead/corrupt parcel picks) across **155** deployed picks, generating **$52,450** mean realized value per pick and **$8,129,760** cumulative 52-week portfolio value.
- **Scale & Selectivity:** Rather than forcing 156 picks blindly, BayesGate v2 respects **Empty-Inbox Honesty** when no deal clears Stage-1 non-compensatory gates (0/52 empty weeks).

---

## 2. Regime-by-Regime Breakdown

### Baseline Regime (28 weeks — nominal 7.25% perm / 10.5% bridge)

| Ranker | Picks | Win Rate | Track Win | Blowup Rate | Dead/Corrupt | Mean Val/Pick | Weekly Total | P10 | CVaR90 | NDCG@3 | Prec@3 | Regret/Wk |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 84 | 70.2% | 69.0% | 8.3% | 3.6% | $65,286 | $195,858 | $379 | -$14,865 | 0.727 | 0.702 | $42,840 |
| Naive 70%-Rule | 84 | 65.5% | 65.5% | 15.5% | 11.9% | $55,906 | $167,719 | -$15,000 | -$19,604 | 0.627 | 0.655 | $71,984 |
| Naive 1%-Rule | 84 | 38.1% | 14.3% | 34.5% | 6.0% | -$1,160 | -$3,479 | -$15,000 | -$17,653 | 0.199 | 0.381 | $195,551 |
| Min-Max Weighted Sum | 84 | 64.3% | 64.3% | 9.5% | 7.1% | $48,062 | $144,185 | $504 | -$12,872 | 0.548 | 0.643 | $98,345 |

### High-Rate Stress Regime (8 weeks — true 8.75% perm / 12.5% bridge)

| Ranker | Picks | Win Rate | Track Win | Blowup Rate | Dead/Corrupt | Mean Val/Pick | Weekly Total | P10 | CVaR90 | NDCG@3 | Prec@3 | Regret/Wk |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 24 | 62.5% | 62.5% | 8.3% | 0.0% | $51,239 | $153,718 | $4,502 | -$12,360 | 0.742 | 0.625 | $40,968 |
| Naive 70%-Rule | 24 | 58.3% | 58.3% | 16.7% | 12.5% | $42,090 | $126,269 | -$15,000 | -$15,029 | 0.593 | 0.583 | $68,418 |
| Naive 1%-Rule | 24 | 29.2% | 4.2% | 29.2% | 8.3% | -$3,852 | -$11,557 | -$15,000 | -$15,937 | 0.225 | 0.292 | $152,663 |
| Min-Max Weighted Sum | 24 | 54.2% | 54.2% | 16.7% | 8.3% | $33,729 | $101,187 | -$12,120 | -$14,834 | 0.410 | 0.542 | $94,569 |

### Downturn / ARV-Compression Regime (8 weeks — true ARV -15%, hold +45d)

| Ranker | Picks | Win Rate | Track Win | Blowup Rate | Dead/Corrupt | Mean Val/Pick | Weekly Total | P10 | CVaR90 | NDCG@3 | Prec@3 | Regret/Wk |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 24 | 29.2% | 29.2% | 29.2% | 0.0% | $12,671 | $38,012 | -$23,958 | -$44,870 | 0.495 | 0.292 | $7,059 |
| Naive 70%-Rule | 24 | 25.0% | 25.0% | 41.7% | 12.5% | $7,352 | $22,056 | -$23,124 | -$39,636 | 0.257 | 0.250 | $24,345 |
| Naive 1%-Rule | 24 | 16.7% | 12.5% | 29.2% | 12.5% | -$877 | -$2,631 | -$15,000 | -$16,974 | 0.224 | 0.167 | $51,410 |
| Min-Max Weighted Sum | 24 | 12.5% | 12.5% | 41.7% | 12.5% | $2,936 | $8,809 | -$15,000 | -$18,312 | 0.103 | 0.125 | $52,149 |

### Heavy-Corruption Vendor Regime (8 weeks — 25% corrupt feeds/ZIPs/duplicates)

| Ranker | Picks | Win Rate | Track Win | Blowup Rate | Dead/Corrupt | Mean Val/Pick | Weekly Total | P10 | CVaR90 | NDCG@3 | Prec@3 | Regret/Wk |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 23 | 69.6% | 56.5% | 4.3% | 0.0% | $48,344 | $138,988 | $8,143 | -$25,131 | 0.788 | 0.688 | $26,059 |
| Naive 70%-Rule | 24 | 54.2% | 54.2% | 33.3% | 33.3% | $34,254 | $102,762 | -$15,000 | -$15,000 | 0.555 | 0.542 | $86,252 |
| Naive 1%-Rule | 24 | 29.2% | 8.3% | 45.8% | 29.2% | -$4,399 | -$13,196 | -$15,000 | -$15,211 | 0.262 | 0.292 | $154,225 |
| Min-Max Weighted Sum | 24 | 54.2% | 54.2% | 25.0% | 25.0% | $38,331 | $114,992 | -$15,000 | -$15,000 | 0.607 | 0.542 | $74,021 |


### Empty-Inbox Honesty & Downturn Capital Preservation

| Ranker | Empty Wks (All 52) | 0-Winner Wks (All) | Empty Acc (All) | Empty Acc (Downturn) | False-Empty Rate | Balanced Acc |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 0/52 | 0/52 | N/A | N/A (0 wk) | 0.0% | 100.0% |
| Naive 70%-Rule | 0/52 | 0/52 | N/A | N/A (0 wk) | 0.0% | 100.0% |
| Naive 1%-Rule | 0/52 | 0/52 | N/A | N/A (0 wk) | 0.0% | 100.0% |
| Min-Max Weighted Sum | 0/52 | 0/52 | N/A | N/A (0 wk) | 0.0% | 100.0% |

*Note on lagging downturn comps:* In Downturn weeks (`ARV -15%`, `hold +45d`), vendor feeds report pre-crash comps without a macro warning, so single-week listing-level rankers cannot anticipate an unannounced market-wide `-15%` repricing on 0-winner weeks. Even blind to the macro shock, BayesGate v2 preserves materially more value and cuts Opportunity Regret sharply relative to all three baselines.

### Dead / Corrupt Pick Breakdown (Root Cause)

| Ranker | Total Dead/Corrupt Picks | PO-Box ZIP | Duplicate | sqft=0 | Neg Repair | Stale New (Off-Mkt) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| BayesGate v2 | 3 | 0 | 0 | 0 | 0 | 3 |
| Naive 70%-Rule | 24 | 8 | 1 | 1 | 10 | 4 |
| Naive 1%-Rule | 17 | 8 | 1 | 1 | 2 | 5 |
| Min-Max Weighted Sum | 17 | 6 | 1 | 1 | 5 | 4 |

---

## 3. Paired Statistical Tests (BayesGate v2 vs. Baselines, n = 52 Weeks)

Paired week-level cluster bootstrap (**2,000** resamples, deterministic seed `3025`) for 95% confidence intervals, plus paired Wilcoxon signed-rank tests (`zero_method="wilcox"`) on weekly totals, opportunity regret, NDCG@3, and Precision@3.

| Comparison (BayesGate v2 − Baseline) | Win Rate Δ (pp, 95% CI) | Blowup Δ (pp, 95% CI) | Val/Pick Δ (95% CI) | Weekly Total Δ (95% CI, Wilcoxon p) | Regret Δ (95% CI, Wilcoxon p) | NDCG@3 Δ (95% CI, p) | Prec@3 Δ (95% CI, p) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| BayesGate v2 vs Naive 70%-Rule | +6.17 [+0.64, +11.95] | -11.47 [-17.81, -5.07] | $9,470 [$4,522, $14,370] | $27,403 [$12,798, $41,856], p=0.0005 | -$31,836 [-$44,926, -$18,886], p=4.88e-05 | +0.1487 [+0.0846, +0.2172], p=4.74e-05 | +0.0609 [+0.0064, +0.1186], p=0.0418 |
| BayesGate v2 vs Naive 1%-Rule | +30.53 [+21.15, +39.72] | -23.65 [-32.62, -14.64] | $54,479 [$44,729, $64,064] | $162,428 [$133,419, $190,893], p=1.48e-09 | -$125,954 [-$154,953, -$99,314], p=2.59e-09 | +0.4859 [+0.3792, +0.5875], p=3.19e-08 | +0.3045 [+0.2115, +0.3942], p=1.11e-06 |
| BayesGate v2 vs Min-Max Weighted Sum | +9.38 [+1.92, +16.88] | -6.98 [-12.70, -1.21] | $15,033 [$8,593, $21,936] | $44,090 [$24,902, $64,749], p=0.0002 | -$52,449 [-$71,256, -$35,094], p=3.55e-06 | +0.2354 [+0.1531, +0.3232], p=6.29e-06 | +0.0929 [+0.0192, +0.1667], p=0.0072 |

---

## 4. IIA Rank-Reversal Stress Test (Decoy Injection)

Appending **one single strictly inferior decoy listing** (`list_price = $1,200,000`, `ARV = $300,000`, `repair = $260,000`, `rent = $600/mo`) to each weekly batch stretches batch min-max denominators without entering Top 3 itself.

- **Min-Max Weighted Sum:** Top-3 ordered list changed in **48/52 weeks (92.3%)**; decoy entered Top 3 in **0** weeks.
- **BayesGate v2 (tested across all 52 weeks):** Top-3 ordered list changed in **0/52 weeks (0.0%)** (strictly IIA-invariant by construction via fixed anchors and per-property CRN seeds).

---

## 5. Methodology, Unseen Markets & Zero-Leakage Guarantee

- **Scale & Macro Schedule:** `52 weeks × 40 listings = 2,080 properties`, `seed = 2026`, shuffled deterministically across `28` Baseline weeks, `8` High-Rate Stress weeks (true perm `8.75%`, bridge `12.5%`), `8` Downturn / ARV-Compression weeks (true ARV `-15%`, hold `+45d`), and `8` Heavy-Corruption Vendor weeks (`25%` defect rate vs `8%` baseline).
- **10 Unseen U.S. Metros:** Phoenix AZ, Tampa FL, Cleveland OH, Detroit MI, Birmingham AL, Denver CO, Philadelphia PA, Raleigh NC, San Antonio TX, Pittsburgh PA. All 10 trigger `STATE_DEFAULT` (`pi = 0.05`) in BayesGate v2 while latent county taxes deviate by `Uniform(0.88, 1.15)` around each state baseline. Valid parcels sample real 2026 Census ZCTAs from `reference/zcta_2026.txt`; corrupt PO-Box parcels sample verified non-ZCTA ZIPs absent from `zcta_2026.txt`.
- **Zero Oracle Leakage:** Latent `true_*` ground-truth dictionaries are stored strictly outside all ranker calls. Every ranker receives a fresh `copy.deepcopy` of the exact **18-column CSV feed schema** (`id, address, city, state, zip, property_type, beds, baths, sqft, year_built, lot_sqft, list_price, arv_estimate, repair_estimate, rent_estimate_monthly, days_listed, status, source`), omitting `hoa_monthly`. A runtime assertion verifies schema equality on every call.
- **Noisy Vendor Feed Diagnostics (realized over 2,080 listings):**
  - Median `feed_rehab / true_rehab`: **0.838** (underestimation: **16.2%** low)
  - Mean AVM bias — unverified (`Partner Feed`/`Legacy System`/`Wholesaler Email`): **+6.06%** vs clean (`MLS Direct`/`Agent Listing`): **-0.34%**
  - Defect counts: PO-Box non-ZCTA ZIPs = **67**, Pending/Sold = **32**, Stale New (>30d) = **76**, Duplicates = **31**, $0 old-build repairs = **32**, Negative repairs = **21**, sqft=0 = **27**, Inflated +55% rent traps = **112**, Inverted -40% rent errors = **55**, Omitted HOA on attached units = **454**.
- **Unified Economic Value & Blowup Rules:**
  - Valid live parcel value: Flip realized `true_flip_nfp`; Buy-and-Hold and BRRRR 36-month realized operating cash flow (`36 × true_bh_cf_mo`, zero speculative appreciation); unified property value = `max(v_flip, v_bh)` (used for Oracle Top 3, NDCG@3, and Opportunity Regret). Dead/PO-Box/duplicate/corrupt/unavailable parcel = **`-$15,000`** wasted due-diligence penalty.
  - Blowup rule: dead/corrupt/unavailable is **always** a blowup; Flip pick blows up if `true_flip_nfp < -$10,000`; BH/BRRRR pick blows up if monthly CF `< -$150/mo`; strategy-agnostic `Min-Max Weighted Sum` receives the **charitable** rule (blows up only if Flip `< -$10,000` AND BH CF `< -$150/mo`, or dead/corrupt).
  - Empty-Inbox NDCG@3 & Precision@3: on 0-winner weeks, returning 0 picks scores `1.0` and returning any losing pick scores `0.0`.

---

## 6. Concrete Simulated Trap Examples Avoided by BayesGate v2

### Trap Example 1: Corrupt Parcel / PO-Box / Negative-Repair Trap
- **Listing:** `W02_P018` — Detroit, MI 48210 (Townhouse, built 1951, source `Legacy System`, Week 2 / `high_rate`)
- **Corruptions / Signals:** defect=`duplicate`, rent_corruption=`normal`, true HOA=$297/mo (omitted from 18-column feed)
- **Vendor Feed vs. Latent Truth:** List $122,906 | ARV $247,000 feed vs $197,735 true | Rehab $54,000 feed vs $72,469 true | Rent $1,350/mo feed vs $1,490/mo true
- **Realized Ground Truth:** Flip NFP = -$34,212, BH Cash Flow = -$403/mo
- **Outcome:** **`Naive 70%-Rule`** picked it and realized **-$15,000** | **BayesGate v2** classified it as **`QUARANTINED`** (`Quarantined Stage 0 (DUPLICATE_ADDRESS_ZIP)`)

### Trap Example 2: Inflated +55% Rent Trap (Yield Illusion)
- **Listing:** `W35_P011` — Detroit, MI 48233 (Single Family, built 1962, source `Agent Listing`, Week 35 / `baseline`)
- **Corruptions / Signals:** defect=`none`, rent_corruption=`inflated_55pct`, true HOA=$0/mo (omitted from 18-column feed)
- **Vendor Feed vs. Latent Truth:** List $221,000 | ARV $248,500 feed vs $260,947 true | Rehab $38,000 feed vs $40,784 true | Rent $2,660/mo feed vs $1,660/mo true
- **Realized Ground Truth:** Flip NFP = -$42,883, BH Cash Flow = -$726/mo
- **Outcome:** **`Naive 1%-Rule`** picked it and realized **-$26,119** | **BayesGate v2** classified it as **`REJECTED`** (`Failed Stage 1 — flip: nfp_gte_floor, margin_gte_10pct; bh: coc_gte_4pct; brrrr: cap_recov_gte_50pct`)

### Trap Example 3: Unverified AVM + Understated Rehab Flip Blowup
- **Listing:** `W06_P005` — Birmingham, AL 35228 (Condo, built 1953, source `Legacy System`, Week 6 / `baseline`)
- **Corruptions / Signals:** defect=`none`, rent_corruption=`normal`, true HOA=$398/mo (omitted from 18-column feed)
- **Vendor Feed vs. Latent Truth:** List $144,500 | ARV $278,000 feed vs $221,424 true | Rehab $46,500 feed vs $80,629 true | Rent $1,280/mo feed vs $1,530/mo true
- **Realized Ground Truth:** Flip NFP = -$41,715, BH Cash Flow = -$429/mo
- **Outcome:** **`Min-Max Weighted Sum`** picked it and realized **-$15,429** | **BayesGate v2** classified it as **`PASS`** (`Pass #8 (FLIP) [CONDITIONAL PICK]: -23.47 pts behind #3 W06_P038`)

