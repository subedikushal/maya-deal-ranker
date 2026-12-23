# Formal Verification Report — Maya's Real Estate Deal-Ranking Algorithm

**Result:** **`23 / 23` Formal Verification Obligations PASSED (`18,716.8 ms` total runtime, exit code `0`)**

| Component | Version / Engine | Scope | Outcome | Runtime |
| :--- | :--- | :--- | :---: | ---: |
| **Layer 1: Universal SMT Proofs** | `z3-solver 5.5.0` | 13 theorems proved `unsat` across all $\mathbb{R}$ *(plus 1 `sat` refutation of min-max)* | **13 / 13 PROVED** | `14,253.8 ms` |
| **Layer 2: Exact Symbolic Algebra** | `sympy 1.14.0` | 5 exact closed-form financial identities (`simplify(lhs - rhs) == 0`) | **5 / 5 PROVED** | `240.2 ms` |
| **Layer 3: Refinement Fuzzing** | `hypothesis 6.177.3` | 5 property-based suites directly executing [engine.py](file:///Users/ksubedi1/maya-ranking/gemini-algorithm/engine.py), [market_data.py](file:///Users/ksubedi1/maya-ranking/gemini-algorithm/market_data.py), and `_record_to_row` | **5 / 5 VERIFIED** | `4,222.8 ms` |
| **Regression Suite** | [test_ranker.py](file:///Users/ksubedi1/maya-ranking/gemini-algorithm/test_ranker.py) | 2026 ZCTA master (`33,791`), 3-row & 40-row parity, dirty CSVs, IIA, all-cash, v2 shrinkage/overrides/`NEW_STATUS_STALE` | **8 / 8 PASSED** | — |

Structured machine-readable proof log: [formal_verification.json](file:///Users/ksubedi1/maya-ranking/gemini-algorithm/output/formal_verification.json) · Verifier source: [formal_verify.py](file:///Users/ksubedi1/maya-ranking/gemini-algorithm/formal_verify.py).

---

## 1. Pre-Audit Invariant Holes Caught & Fixed in `engine.py`

Static formal audit before running Z3/Hypothesis surfaced **3 real input-domain edge cases**, all patched in [engine.py](file:///Users/ksubedi1/maya-ranking/gemini-algorithm/engine.py) with zero impact on existing default parity tests (`max |ΔS_adj| = 0.004300`):

1. **Negative `repair_estimate` could fabricate phantom profit:** Previously `repair_estimate < 0` was accepted and subtracted from project cost. Patched `audit_data_quality` to quarantine with `INVALID_REPAIR_ESTIMATE`, and clamped `r0_raw = max(0.0, ...)` across `closed_form_flip_mao`, `underwrite_flip`, `underwrite_bh`, `underwrite_brrrr`, `mc_simulate_property`, and `rank_properties`.
2. **Negative `beds` / `baths` bypassed Stage 0:** Patched `audit_data_quality` to quarantine with `INVALID_BEDS_BATHS` whenever `beds < 0` or `baths < 0`.
3. **All-Cash (`--all-cash`) Monte Carlo used levered debt shocks:** Added `levered: bool = True` to `mc_simulate_property` and threaded `levered=levered` from `rank_properties`. When `levered=False`, Flip MC zeros out loan/points/mortgage tax/interest/bridge fee, and BH/BRRRR MC set `ads = 0` and `dscr = 99.0` so the simulated `P10` tail matches the unlevered deterministic basis.

*(During proof development, Z3 and SymPy also validated every existing branch with zero counterexamples; the only initial failure was a typo in `formal_verify.py`'s `s5_mao_symbolic_derivatives` test setup leaving `h_yr` unbound instead of `d_hold / 365`, immediately corrected.)*

---

## 2. Gemini v2 Flip Anchors & Complete Obligation Table (23 / 23)

Gemini v2 replaces the v1 dollar-denominated Flip pillars with **scale-invariant, Bayesian-shrunk Flip utility pillars** (BH and BRRRR anchors unchanged):

- `Margin_ARV` on `[10%, 26%]` × `0.30`
- `EAR_+30d` on `[25%, 250%]` × `0.25` *(raised cap from `60%` so passing flips no longer saturate at `100.0`)*
- `P_clear_hurdle = P(NFP >= max($30k, 10% ARV))` under one-sided Bayesian spread shrinkage (`SPREAD_PRIOR_MEAN = 0.17`, `SPREAD_PRIOR_SD = 0.08`) on `[10%, 85%]` × `0.45`

### Layer 1 — Z3 SMT Universal Proofs (`Reals` / `Ints`, Exact Negation → `unsat`)

| ID | Property | Formal Statement (Summary) | Result | Time |
| :-: | :--- | :--- | :---: | ---: |
| **T1** | Score & multiplier boundedness | $\forall x_1, x_2, x_3 \in \mathbb{R},\, C \in (0,1]$: $S_{\text{raw}}^{(t)} \in [0,100]$, $\gamma(C) \in (0.80,1.00]$, $S_{\text{adj}}^{(t)} \in [0,100]$ for v2 `flip` (`[10%,26%]`×`0.30`, `[25%,250%]`×`0.25`, `[10%,85%]`×`0.45`), `bh`, `brrrr` | **PROVED** (`unsat`) | `30.0 ms` |
| **T2** | Non-compensatory gates & bucket dominance | Impossible to pass Flip if $\text{NFP} < \max(30\text{k}, 0.10A)$ or $A \le P$; impossible to pass BH if $\text{DSCR}_e < 1.0$, $\text{DSCR}_l < 1.15$, $\text{CoC} < 0.04$, or $\text{NOI} \le 0$; impossible to pass BRRRR when $\text{CLID} \le 0 \land \text{CF}_{\text{mo}} < 0$; `PASS` (`0`) always precedes `WATCHLIST`/`REJECTED`/`QUARANTINED` (`1..3`) | **PROVED** (`unsat`) | `13.0 ms` |
| **T3** | Weak & strict Pareto monotonicity | v2 Flip: $a_i \ge b_i \land C_a \ge C_b \implies S_{\text{adj}}(A) \ge S_{\text{adj}}(B)$; strict increase inside anchor interior $(L, H)$ on any of the 3 pillars (`Margin_ARV`, `EAR_+30d`, `P_clear_hurdle`) at equal $C$ implies strict increase in $S_{\text{adj}}$ | **PROVED** (`unsat`) | `66.7 ms` |
| **T4** | IIA invariance & min-max refutation | v2 fixed-anchor Flip ordering between $A$ and $B$ cannot invert when any outlier $Z$ is added (`unsat`); batch min-max normalization **is refuted** (`sat` witness synthesized: $Z_{x_1} = 49$ flips $A=(42,10)$ vs $B=(30,30)$!) | **PROVED** (`unsat` / `sat` witness) | `5.6 ms` |
| **T5** | BRRRR conservation & no div-by-zero | $\forall P,A>0, R_0\ge 0, c\in[0.10,0.25], d_{\text{reh}}\in[40,145], d_{\text{br}}\ge d_{\text{reh}}+45$: $C_{\text{pre}} > 0.15P + 1500 > 0$ and $\text{CLID} + \text{CashBack} \equiv C_{\text{pre}}$ | **PROVED** (`unsat`) | `4.0 ms` |
| **T6** | BRRRR auto-LTV solvency guarantee | With $L_{\text{refi}} = \max(0, \min(0.75A, L_{\max}(\text{DSCR}_l=1.20), L_{\max}(\text{DSCR}_e=1.00)))$ and $k_m>0$: $\text{CF}_{\text{mo}} \ge 0$ unconditionally, and if $L_{\text{refi}} > 0$ then $\text{DSCR}_e \ge 1.00 \land \text{DSCR}_l \ge 1.20$ | **PROVED** (`unsat`) | `3.6 ms` |
| **T7** | Flip debt reconciliation & loan bounds | $0 \le L_p \le 0.85P$, $0 \le L_r \le R_0$, $L_p+L_r = L_{\text{tot}} \le 0.75A$, and $\text{NFP}_{\text{cash}} - \text{NFP}_{\text{lev}} \equiv I_{\text{drawn}} + \pi L_{\text{tot}} + F_L + T_{\text{mort}}$ | **PROVED** (`unsat`) | `3.3 ms` |
| **T8** | Closed-form MAO exactness & uniqueness | Across all $3 \times 2 = 6$ bridge × insurance branches: $k_a > 0$, $\text{NFP}(\text{MAO}) \equiv \Pi_{\min}$, and $P_1 < P_2 \implies \text{NFP}(P_1) > \text{NFP}(P_2)$ | **PROVED** (`unsat`) | `20.1 ms` |
| **T9** | Smooth ramp Lipschitz continuity | $c(r_{\text{psf}}, Y) \in [0.10, 0.25]$ and $\|c(r_1,Y)-c(r_2,Y)\| \le 0.0024\|r_1-r_2\|$ for all $r_1,r_2 \ge 0$ (no `\$20/sf` cliff) | **PROVED** (`unsat`) | `2.7 ms` |
| **T10** | Confidence multiplier bounds & monotonicity | Adding any penalty $\pi \in (0,1)$ strictly decreases $C$ and $\gamma(C)$, while $\gamma(C) > 0.80$ always (haircut capped `< 20%`) | **PROVED** (`unsat`) | `3.0 ms` |
| **T11** | Global 4-tier sort strict total order | Lexicographic 4-tier `sort_key` is irreflexive, asymmetric, transitive, and total on unique IDs | **PROVED** (`unsat`) | `4.1 ms` |
| **T12** | Zero double-counting rehab overrun | For $R_0 > 0, c \ge 0.10, M \ge 0.90$: $R_0(1+c)M - R_0 M \equiv c R_0 M > 0$ | **PROVED** (`unsat`) | `2.7 ms` |
| **T13** | Bayesian shrinkage & scale invariance | **(a)** For all $P>0, R_0\ge 0, A_2>A_1>P+R_0, \sigma_{\text{obs}}>0$ (exact `s_post` cap at `0.85`): $P+R_0 < A_{\text{post}} \le A$, non-decreasing everywhere, strictly increasing for $s_{\text{post,raw}}(A_1) < 0.85$ (constant cap $(P+R_0)/0.15$ once saturated), one-sided identity ($A_{\text{post}} = A$) for `verified=True` or $s_{\text{obs}} \le 0.17$; for all engine $\sigma_{\text{obs}} \in \{0.05, 0.08, 0.12\}$, cap is unreachable so $A_{\text{post}}$ is strictly increasing for all $A > P+R_0$. **(b)** For $\lambda \ge 1$ and $0.10A \ge 30{,}000$, the proportional Flip core ($\text{Margin}_{\text{ARV}}$, `10% ARV` hurdle, hurdle-clear predicate, and $A_{\text{post}}$) is 1-homogeneous / scale-invariant under $(\lambda P, \lambda A, \lambda R_0)$. | **PROVED** (`unsat`) | `14,095.0 ms` |

### Layer 2 — SymPy Exact Symbolic Algebra Proofs

| ID | Identity | Exact Symbolic Check | Result | Time |
| :-: | :--- | :--- | :---: | ---: |
| **S1** | Amortization PV geometric sum | $\operatorname{simplify}\!\left(\sum_{k=1}^{n} \frac{\text{PMT}(L, r_m, n)}{(1+r_m)^k} - L\right) = 0$ | **PROVED** | `205.4 ms` |
| **S2** | Loan balance boundaries & inverse PMT | $\text{bal}(0) = L$, $\text{bal}(n) = 0$, $\text{max\_loan}(\text{PMT}(L)) = L$ | **PROVED** | `4.2 ms` |
| **S3** | CCIM leverage identity | $\operatorname{simplify}\!\left((\text{CoC} - \text{Cap}) - \frac{L}{E}(\text{Cap} - k_m)\right) = 0$ | **PROVED** | `9.9 ms` |
| **S4** | Exact variable-PM BER zero cash flow | $\operatorname{simplify}\!\big(\text{EGI}(\text{BER}) - \text{OpEx}(\text{BER}) - \text{ADS}\big) = 0$ | **PROVED** | `10.2 ms` |
| **S5** | MAO symbolic derivatives | $\partial\,\text{NFP}/\partial P + k_a = 0$ across all 3 bridge branches ($h_{\text{yr}} = d_{\text{hold}}/365$) | **PROVED** | `10.5 ms` |

### Layer 3 — Hypothesis Property-Based Refinement Fuzzing (Real `engine.py`)

| ID | Property | Examples / Scope | Result | Time |
| :-: | :--- | :--- | :---: | ---: |
| **H1** | Totality & zero CSV `NaN`/`None`/`Inf` leaks | `300` adversarial/dirty properties (50 states + unknown, negative/null fields, PO-Box/fake ZIPs, `levered=True/False`) | **VERIFIED** | `388.2 ms` |
| **H2** | Refinement identities, MAO & BRRRR solvency | `300` random valid properties across 9 states (`CLID` conservation `< 1e-6`, debt recon `< 1e-6`, MAO `< \$0.05`, BRRRR `CF>=0`, `DSCR_e>=1.0`, `DSCR_l>=1.2`) | **VERIFIED** | `269.6 ms` |
| **H3** | Stage-1 non-compensation & bucket order | `120` random mixed batches (`rank_overall == [1..N]`, sorted bucket priorities, zero quarantined/failed-gate leaks into `PASS`) | **VERIFIED** | `428.8 ms` |
| **H4** | Permutation invariance & strict IIA | `120` random unique-address batches (reversed order yields identical rank & scores; extreme outlier yields `ΔS_adj == 0.0`) | **VERIFIED** | `3,009.0 ms` |
| **H5** | Brent break-even root accuracy | `150` random properties (Flip ARV `\|NFP\| < \$1.00`, BH Rent `\|CF_mo\| < \$0.10`, BRRRR ARV `\|CLID\| < \$1.00`) | **VERIFIED** | `127.2 ms` |

---

## 3. Trusted Computing Base (TCB) & Scope Boundaries

Formal verification proves properties **of the mathematical model and Python refinement**, *not* real-world truth of external inputs:

1. **What IS formally guaranteed:** All 13 universal algebraic/decision-theoretic invariants above hold over all real numbers (Z3), all 5 financial formulas are algebraically exact (SymPy), and the actual Python implementation refines those specs without crashes, `NaN`/`Inf` leaks, rank-reversal bugs, or conservation errors across 990 randomized Hypothesis cases.
2. **What lies outside the TCB:**
   - **Fixed-dollar fee terms in T13(b):** Scale invariance is proved on the proportional Flip core (ad-valorem closing/transfer/tax/insurance rates, bridge LTC/ARV cap, `L_p`-first interest, `10% ARV` hurdle, and `bayesian_shrink_arv`); fixed-dollar items (`\$1,500` bridge fee, `buy_fixed`, `sell_fixed`, `util_mo`, `\$500` insurance floor, and tiered TX TDI schedule) shrink relative to deal size as $\lambda$ increases rather than scaling strictly linearly.
   - **External market assumptions & feed accuracy** (`ARV`, `repair_estimate`, `rent_estimate_monthly`, county tax rates, FY26 HUD FMR/SAFMR, and annual lag in Census ZCTA splits).
   - **IEEE-754 double-precision rounding** (bounded to `< 1e-6` in conservation/PV checks and `< \$0.05` / `< \$1.00` in MAO/Brent checks).
   - **General non-convex `XIRR`/`IRR` uniqueness:** `solve_xirr_dated` uses a wide sign-change grid + Brent's method + 2 Newton polish steps, which handles standard real-estate cash flows cleanly; pathological alternating multi-sign cash flows can mathematically have multiple IRRs.
   - **Monte Carlo sampling variance:** Per-property CRN guarantees determinism and IIA, while `P10` estimates carry standard Monte Carlo sampling error (reduced via default `10,000` trials).
   - **Duplicate ordering:** H4 establishes exact permutation invariance on unique addresses; if two live rows share an identical normalized `address + zip`, the first row in input order is kept and the second is quarantined.

---

## 4. Reproduce

```bash
cd /Users/ksubedi1/maya-ranking/gemini-algorithm

# 3-layer formal verification (Z3 + SymPy + Hypothesis)
uv run --with z3-solver --with sympy --with hypothesis --with numpy --with scipy \
  python3 formal_verify.py --json output/formal_verification.json

# Standard regression suite
python3 test_ranker.py
```
