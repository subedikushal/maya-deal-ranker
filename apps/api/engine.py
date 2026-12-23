"""
engine.py — Maya's 4-Stage, IIA-Invariant Real Estate Deal-Ranking Engine.

Evaluates every listing independently across three strategies:
  1. Fix-and-Flip (levered bridge default or all-cash)
  2. Buy-and-Hold (30-yr fixed rental with itemized non-homestead OpEx + CapEx)
  3. BRRRR (bridge -> DSCR/solvency auto-sized cash-out refi, CLID<=0 safe)

Pipeline:
  Stage 0 — Status, schema, duplicate & non-residential/invalid ZIP quarantine
  Stage 1 — Non-compensatory hard feasibility gates + Watchlist routing
  Stage 2 — Fixed-anchor orthogonal utility (incl. correlated MC P10) x gamma(C)
  Stage 3 — Option A Best-of-Track pooling + global 4-tier sort & explanations
"""

from __future__ import annotations

import math
import re
import zlib
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import brentq
from scipy.stats import beta as sp_beta
from scipy.stats import gamma as sp_gamma
from scipy.stats import norm, t as sp_t

from market_data import BED_FMR_MULT, resolve_market, validate_residential_zip

# ---------------------------------------------------------------------------
# Locked Constants (Reference Year 2026)
# ---------------------------------------------------------------------------
REF_YEAR = 2026
DEFAULT_N_MC = 10_000
DEFAULT_SEED = 42
LIVE_STATUSES = {"active", "new"}

BRIDGE_LTC_P = 0.85
BRIDGE_MAX_ARV = 0.75
BRIDGE_RATE = 0.105
BRIDGE_PTS = 0.02
BRIDGE_FEE = 1500.0

PERM_LTV = 0.75
PERM_RATE = 0.0725
PERM_TERM_MO = 360
REFI_CC_PCT = 0.025

COMM_PCT = 0.055
CONC_PCT = 0.010

VAC_RATE = 0.07
PM_EGI_PCT = 0.08
MAINT_GSR_PCT = 0.07
CAPEX_GSR_PCT = 0.06
LEASE_GSR_PCT = 1.0 / 24.0
IMPUTED_TH_HOA = 250.0
STRESS_TH_HOA = 350.0
ZERO_REHAB_FLOOR_PSF = 15.0

SPREAD_PRIOR_MEAN = 0.17
SPREAD_PRIOR_SD = 0.08

IRR_APPREC_ANCHOR = 0.020
IRR_APPREC_MEMO = 0.035
IRR_RENT_GROWTH = 0.030
EXIT_SELL_PCT_5YR = 0.070

# 6x6 Gaussian copula correlation matrix (positive-definite, min eig = 0.3956)
# [0] ARV error, [1] Rent error, [2] Rehab overrun, [3] Hold delay, [4] Vacancy, [5] Rate shock
_COPULA_CORR = np.array([
    [ 1.00,  0.40, -0.05, -0.10, -0.15, -0.25],
    [ 0.40,  1.00,  0.00,  0.00, -0.30, -0.10],
    [-0.05,  0.00,  1.00,  0.60,  0.00,  0.00],
    [-0.10,  0.00,  0.60,  1.00,  0.00,  0.05],
    [-0.15, -0.30,  0.00,  0.00,  1.00,  0.00],
    [-0.25, -0.10,  0.00,  0.05,  0.00,  1.00],
], dtype=float)
assert np.all(np.linalg.eigvalsh(_COPULA_CORR) > 0), "Copula correlation matrix must be PSD"
COPULA_L = np.linalg.cholesky(_COPULA_CORR)

# ---------------------------------------------------------------------------
# 1. Pure Financial & Formatting Helpers
# ---------------------------------------------------------------------------
def tdi_tx_title(value: float) -> float:
    """TX TDI basic owner's title policy effective Mar 1, 2026 (Order 2025-9697)."""
    if value <= 100_000.0:
        return max(328.0, 328.0 + 0.00452 * max(0.0, value - 10_000.0))
    if value <= 1_000_000.0:
        return 780.0 + round(0.00494 * (value - 100_000.0))
    return 5226.0 + round(0.00406 * (value - 1_000_000.0))


def mortgage_tax(market: Dict[str, Any], loan: float, term_months: int) -> float:
    """State mortgage/intangible tax (honors GA HB 586 >62 mo & FL doc stamps)."""
    if loan <= 0.0 or term_months < market["mort_tax_min_months"]:
        return 0.0
    if market.get("mort_tax_round_500", False):
        return math.ceil(loan / 500.0) * 1.50
    return loan * market["mort_tax_pct"]


def calc_pmt(loan: float, annual_rate: float = PERM_RATE, n_months: int = PERM_TERM_MO) -> float:
    """Exact US fixed-rate monthly payment using nominal r/12 compounding."""
    if loan <= 0.0 or n_months <= 0:
        return 0.0
    rm = annual_rate / 12.0
    if rm == 0.0:
        return loan / n_months
    f = (1.0 + rm) ** n_months
    return loan * (rm * f) / (f - 1.0)


def loan_balance_after(loan: float, annual_rate: float, n_months: int, k_months: int) -> float:
    if loan <= 0.0 or k_months >= n_months:
        return 0.0
    if k_months <= 0:
        return loan
    rm = annual_rate / 12.0
    fn = (1.0 + rm) ** n_months
    fk = (1.0 + rm) ** k_months
    return loan * (fn - fk) / (fn - 1.0)


def solve_max_loan_for_pmt(max_pmt: float, annual_rate: float = PERM_RATE, n_months: int = PERM_TERM_MO) -> float:
    if max_pmt <= 0.0:
        return 0.0
    rm = annual_rate / 12.0
    return max_pmt * (1.0 - (1.0 + rm) ** (-n_months)) / rm


def safe_ear(coc: float, hold_days: float) -> float:
    """Guarded effective annual return: avoids NaN/complex roots when CoC <= -100%."""
    if hold_days <= 0.0:
        return 0.0
    if coc <= -1.0:
        return -1.0
    return min((1.0 + coc) ** (365.0 / hold_days) - 1.0, 1e6)


def solve_irr_periodic(cfs: List[float], periods_per_year: float = 1.0) -> Optional[float]:
    if not cfs or len(cfs) < 2:
        return None
    if not (any(c < 0 for c in cfs) and any(c > 0 for c in cfs)):
        return None

    def npv(r: float) -> float:
        return sum(c / ((1.0 + r) ** (t / periods_per_year)) for t, c in enumerate(cfs))

    grid = [-0.99, -0.90, -0.75, -0.50, -0.25, -0.10, 0.0, 0.05, 0.10, 0.20, 0.40, 0.80,
            1.5, 3.0, 6.0, 15.0, 50.0, 200.0, 1000.0]
    vals = [npv(r) for r in grid]
    for i in range(len(grid) - 1):
        v0, v1 = vals[i], vals[i + 1]
        if abs(v0) < 1e-12:
            return grid[i]
        if v0 * v1 < 0:
            try:
                return float(brentq(npv, grid[i], grid[i + 1], xtol=1e-12, maxiter=200))
            except ValueError:
                continue
    return None


def solve_xirr_dated(cashflows: List[Tuple[float, float]]) -> Optional[float]:
    if not cashflows or not (any(a < 0 for _, a in cashflows) and any(a > 0 for _, a in cashflows)):
        return None
    t0 = min(d for d, _ in cashflows)

    def npv(r: float) -> float:
        return sum(a / ((1.0 + r) ** ((d - t0) / 365.0)) for d, a in cashflows)

    grid = [-0.99, -0.90, -0.75, -0.50, -0.25, -0.10, 0.0, 0.05, 0.10, 0.20, 0.40, 0.80,
            1.5, 3.0, 6.0, 15.0, 50.0, 200.0, 1000.0, 5000.0]
    vals = []
    for r in grid:
        try:
            vals.append(npv(r))
        except OverflowError:
            vals.append(float("nan"))
    for i in range(len(grid) - 1):
        v0, v1 = vals[i], vals[i + 1]
        if math.isnan(v0) or math.isnan(v1):
            continue
        if abs(v0) < 1e-10:
            return grid[i]
        if v0 * v1 < 0:
            try:
                r_sol = float(brentq(npv, grid[i], grid[i + 1], xtol=1e-14, rtol=1e-14, maxiter=300))
                for _ in range(2):
                    f_val = npv(r_sol)
                    df_val = sum(
                        -((d - t0) / 365.0) * a / ((1.0 + r_sol) ** ((d - t0) / 365.0 + 1.0))
                        for d, a in cashflows
                    )
                    if df_val != 0.0 and abs(f_val) > 1e-11:
                        r_new = r_sol - f_val / df_val
                        if r_new > -0.9999 and abs(npv(r_new)) < abs(f_val):
                            r_sol = r_new
                return r_sol
            except ValueError:
                continue
    return None


def linear_utility(x: float, lo: float, hi: float) -> float:
    return float(np.clip((x - lo) / (hi - lo), 0.0, 1.0) * 100.0)


def bayesian_shrink_arv(
    p: float,
    r0: float,
    arv: float,
    sigma_obs: float = 0.08,
    verified: bool = False,
) -> float:
    """One-sided empirical-Bayes shrinkage of raw spread 1 - (P + R0)/ARV toward prior mean."""
    if verified or arv <= 0.0 or arv <= p + r0:
        return float(arv)
    s_obs = 1.0 - (p + r0) / arv
    if s_obs <= SPREAD_PRIOR_MEAN:
        return float(arv)
    prior_var = SPREAD_PRIOR_SD ** 2
    w = prior_var / (prior_var + sigma_obs ** 2)
    s_post = min(0.85, w * s_obs + (1.0 - w) * SPREAD_PRIOR_MEAN)
    return float(min(arv, (p + r0) / (1.0 - s_post)))


def get_fmr_benchmark(prop: Dict[str, Any], market: Dict[str, Any]) -> float:
    raw_beds = prop.get("beds")
    beds = 3 if (raw_beds is None or raw_beds <= 0) else max(1, min(5, int(round(raw_beds))))
    z = str(prop.get("zip") or "").strip()
    if z in market.get("zip_safmr", {}) and beds in market["zip_safmr"][z]:
        return float(market["zip_safmr"][z][beds])
    if "fmr_by_beds" in market and beds in market["fmr_by_beds"]:
        return float(market["fmr_by_beds"][beds])
    return float(market["fmr_3br"] * BED_FMR_MULT[beds])


def normalize_addr(prop: Dict[str, Any]) -> str:
    s = str(prop.get("address") or "").lower()
    s = re.sub(r"[.,#]", "", s)
    subs = [
        (r"\bstreet\b", "st"), (r"\bavenue\b", "ave"), (r"\blane\b", "ln"),
        (r"\bcourt\b", "ct"), (r"\bdrive\b", "dr"), (r"\broad\b", "rd"),
        (r"\bboulevard\b", "blvd"), (r"\bparkway\b", "pkwy"),
    ]
    for pat, repl in subs:
        s = re.sub(pat, repl, s)
    s = re.sub(r"\s+", " ", s).strip()
    return f"{s}|{str(prop.get('zip') or '').strip()}"


def is_attached(prop: Dict[str, Any]) -> bool:
    pt = str(prop.get("property_type") or "").strip().lower()
    return pt in ("townhouse", "townhome", "condo", "condominium")


def is_layout_obsolete(prop: Dict[str, Any]) -> bool:
    beds = prop.get("beds")
    baths = prop.get("baths")
    if beds is None or baths is None or beds <= 0:
        return False
    if baths > beds:
        return True
    if beds >= 3 and baths <= 1:
        return True
    return False


def safe_year_built(prop: Dict[str, Any]) -> int:
    yr = prop.get("year_built")
    if yr is None or yr <= 0:
        return 1990
    return int(round(yr))


def safe_sqft(prop: Dict[str, Any]) -> float:
    sq = prop.get("sqft")
    return float(sq) if (sq is not None and sq > 0) else 0.0


def safe_list_price(prop: Dict[str, Any]) -> float:
    lp = prop.get("list_price")
    return float(lp) if (lp is not None and lp > 0) else 0.0


def effective_hoa_monthly(prop: Dict[str, Any], override_hoa: Optional[float] = None) -> Tuple[float, bool]:
    if override_hoa is not None:
        return float(override_hoa), False
    if prop.get("hoa_monthly") is not None:
        return max(0.0, float(prop["hoa_monthly"])), False
    if is_attached(prop):
        return IMPUTED_TH_HOA, True
    return 0.0, False


def effective_tax_rate(prop: Dict[str, Any], market: Dict[str, Any], val_basis: float, override: Optional[float] = None) -> float:
    if override is not None:
        return float(override)
    taxes_ann = prop.get("taxes_annual")
    if taxes_ann is not None and float(taxes_ann) > 0 and val_basis > 0:
        return float(taxes_ann) / val_basis
    return float(market["tax_rate"])


def effective_ins_annual(prop: Dict[str, Any], market: Dict[str, Any], val_basis: float) -> float:
    ins_ann = prop.get("insurance_annual")
    if ins_ann is not None and float(ins_ann) > 0:
        return float(ins_ann)
    if is_attached(prop):
        return max(market["ins_min_th"], val_basis * market["ins_rate_th"])
    return max(market["ins_min_sfr"], val_basis * market["ins_rate_sfr"])


# ---------------------------------------------------------------------------
# 2. Smooth Ramps & Shared Bridge Engine
# ---------------------------------------------------------------------------
def rehab_ramps(r0: float, sqft: float, year_built: int) -> Dict[str, float]:
    """Smooth continuous ramps for rehab contingency & duration (no $20/sf cliff)."""
    r_psf = r0 / sqft if sqft > 0 else 0.0
    c_base = float(np.clip(0.08 + 0.0024 * r_psf, 0.10, 0.20))
    age_add = 0.05 if year_built <= 1991 else 0.0  # age >= 35 in 2026
    c = c_base + age_add
    d_rehab = int(round(float(np.clip(30.0 + 1.5 * r_psf, 40.0, 130.0)) + (15.0 if sqft > 2500 else 0.0)))
    return {
        "r_psf": r_psf,
        "c_base": c_base,
        "age_add": age_add,
        "c_total": c,
        "r_base": r0 * (1.0 + c),
        "d_rehab": d_rehab,
    }


def flip_hold_days(d_rehab: int, layout_obs: bool, d_list_base: int = 45, hold_delay_days: float = 0.0) -> Dict[str, float]:
    d_list = d_list_base + (15 if layout_obs else 0)
    d_hold = d_rehab + d_list + 35 + 15 + hold_delay_days
    return {"d_rehab": d_rehab, "d_list": d_list, "d_hold": d_hold, "h_yr": d_hold / 365.0, "h_mo": d_hold / (365.0 / 12.0)}


def bridge_loan_terms(
    p: float, r0: float, arv: float, d_hold: float, d_rehab: float,
    market: Dict[str, Any], levered: bool = True, bridge_ltc_p: float = BRIDGE_LTC_P,
    rate: float = BRIDGE_RATE,
) -> Dict[str, Any]:
    """Shared bridge engine (Flip & BRRRR): Lp-first wire priority, drawn IO interest."""
    if not levered:
        return {
            "L_cap": 0.0, "L_tot": 0.0, "L_p": 0.0, "L_r": 0.0, "pts": 0.0,
            "lender_fee": 0.0, "mort_tax": 0.0, "interest_drawn": 0.0, "interest_dutch": 0.0, "capped": False,
        }
    l_cap = BRIDGE_MAX_ARV * arv
    raw_l = bridge_ltc_p * p + r0
    l_tot = max(0.0, min(raw_l, l_cap))
    l_p = min(bridge_ltc_p * p, l_tot)
    l_r = max(0.0, l_tot - l_p)
    pts = BRIDGE_PTS * l_tot
    fee = BRIDGE_FEE
    term_mo = max(1, int(math.ceil(d_hold / (365.0 / 12.0))))
    m_tax = mortgage_tax(market, l_tot, term_mo)
    eff_rehab = min(d_rehab, d_hold)
    interest_drawn = rate * (l_p * d_hold + l_r * (d_hold - 0.5 * eff_rehab)) / 365.0
    interest_dutch = rate * l_tot * d_hold / 365.0
    return {
        "L_cap": l_cap, "L_tot": l_tot, "L_p": l_p, "L_r": l_r,
        "pts": pts, "lender_fee": fee, "mort_tax": m_tax,
        "interest_drawn": interest_drawn, "interest_dutch": interest_dutch,
        "capped": raw_l > l_cap + 1e-9,
    }


# ---------------------------------------------------------------------------
# 3. Track Underwriting Engines (Flip, Buy-and-Hold, BRRRR)
# ---------------------------------------------------------------------------
def closed_form_flip_mao(
    prop: Dict[str, Any],
    market: Dict[str, Any],
    arv_override: Optional[float] = None,
    r0_override: Optional[float] = None,
    r_total_override: Optional[float] = None,
    target_profit: Optional[float] = None,
    levered: bool = True,
    hoa_override: Optional[float] = None,
    bridge_ltc_p: float = BRIDGE_LTC_P,
) -> Optional[float]:
    arv_raw = arv_override if arv_override is not None else prop.get("arv_estimate")
    sqft = safe_sqft(prop)
    if arv_raw is None or arv_raw <= 0 or sqft <= 0:
        return None
    arv = float(arv_raw)
    r0 = max(0.0, float(r0_override if r0_override is not None else (prop.get("repair_estimate") or 0.0)))
    ramp = rehab_ramps(r0, sqft, safe_year_built(prop))
    r_tot = float(r_total_override) if r_total_override is not None else ramp["r_base"]
    d_rehab = ramp["d_rehab"]
    hold = flip_hold_days(d_rehab, is_layout_obsolete(prop), d_list_base=45)
    d_hold, h_yr, h_mo = hold["d_hold"], hold["h_yr"], hold["h_mo"]
    pi_target = float(target_profit) if target_profit is not None else max(30_000.0, 0.10 * arv)

    # Note: if explicit taxes_annual provided, treat it as fixed carry instead of tau*P
    taxes_ann_override = prop.get("taxes_annual")
    if taxes_ann_override is not None and float(taxes_ann_override) > 0:
        tau = 0.0
        tax_fixed_hold = float(taxes_ann_override) * h_yr
    else:
        tau = float(market["tax_rate"])
        tax_fixed_hold = 0.0

    b0, b1 = market["buy_fixed"], market["buy_pct"]
    tdi = tdi_tx_title(arv) if market["tdi_tx_title"] else 0.0
    c_sell = arv * (COMM_PCT + CONC_PCT + market["xfer_sell_pct"]) + tdi + market["sell_fixed"]
    util_mo = 250.0 if is_attached(prop) else (300.0 if sqft <= 2500 else 375.0)
    hoa_mo, _ = effective_hoa_monthly(prop, hoa_override)
    uh = (util_mo + hoa_mo) * h_mo + tax_fixed_hold

    l_cap = BRIDGE_MAX_ARV * arv
    term_mo = max(1, int(math.ceil(d_hold / (365.0 / 12.0))))
    fl_mt = market["mort_tax_pct"] if market["mort_tax_min_months"] <= term_mo else 0.0
    pts_eff = BRIDGE_PTS + fl_mt
    i = BRIDGE_RATE
    alpha = bridge_ltc_p
    eff_rehab = min(d_rehab, d_hold)

    p_ins = 500.0 / (0.009 * h_yr) - r0
    p_b1 = (l_cap - r0) / alpha if levered else 1e18
    p_b2 = l_cap / alpha if levered else 1e18
    cuts = sorted(set([0.0, 1e9] + [x for x in (p_ins, p_b1, p_b2) if 0.0 < x < 1e9]))

    for lo, hi in zip(cuts[:-1], cuts[1:]):
        mid = 0.5 * (lo + hi)
        if 0.009 * (mid + r0) * h_yr >= 500.0:
            a_ins, b_ins = 0.009 * h_yr, 0.009 * r0 * h_yr
        else:
            a_ins, b_ins = 0.0, 500.0

        ka_base = 1.0 + b1 + tau * h_yr + a_ins
        kb_base = r_tot + b0 + c_sell + uh + b_ins

        if not levered:
            ka, kb = ka_base, kb_base
        elif alpha * mid + r0 <= l_cap:
            ka = ka_base + pts_eff * alpha + i * alpha * h_yr
            kb = kb_base + pts_eff * r0 + i * r0 * (d_hold - 0.5 * eff_rehab) / 365.0 + BRIDGE_FEE
        elif alpha * mid <= l_cap:
            ka = ka_base + i * alpha * (0.5 * eff_rehab) / 365.0
            kb = kb_base + pts_eff * l_cap + i * l_cap * (d_hold - 0.5 * eff_rehab) / 365.0 + BRIDGE_FEE
        else:
            ka = ka_base
            kb = kb_base + pts_eff * l_cap + i * l_cap * h_yr + BRIDGE_FEE

        p_sol = (arv - pi_target - kb) / ka
        if lo - 1e-6 <= p_sol <= hi + 1e-6:
            return float(p_sol)

    return float((arv - pi_target - (r_tot + b0 + c_sell + uh + max(500.0, 0.009 * r0 * h_yr))) / (1.0 + b1 + tau * h_yr))


def underwrite_flip(
    prop: Dict[str, Any],
    market: Dict[str, Any],
    levered: bool = True,
    price_override: Optional[float] = None,
    arv_override: Optional[float] = None,
    r0_override: Optional[float] = None,
    r_total_override: Optional[float] = None,
    hold_delay_days: float = 0.0,
    rate_override: Optional[float] = None,
    tax_rate_override: Optional[float] = None,
    sell_cost_add_pct: float = 0.0,
    hoa_override: Optional[float] = None,
    bridge_ltc_p: float = BRIDGE_LTC_P,
    compute_xirr: bool = True,
) -> Optional[Dict[str, Any]]:
    arv_raw = arv_override if arv_override is not None else prop.get("arv_estimate")
    sqft = safe_sqft(prop)
    p = float(price_override) if price_override is not None else safe_list_price(prop)
    if arv_raw is None or arv_raw <= 0 or sqft <= 0 or p <= 0:
        return None
    arv = float(arv_raw)
    r0_raw = max(0.0, float(r0_override if r0_override is not None else (prop.get("repair_estimate") or 0.0)))
    ramp = rehab_ramps(r0_raw, sqft, safe_year_built(prop))
    r_tot = float(r_total_override) if r_total_override is not None else ramp["r_base"]
    d_rehab = ramp["d_rehab"]
    hold = flip_hold_days(d_rehab, is_layout_obsolete(prop), d_list_base=45, hold_delay_days=hold_delay_days)
    d_hold, h_yr, h_mo = hold["d_hold"], hold["h_yr"], hold["h_mo"]

    rate = rate_override if rate_override is not None else BRIDGE_RATE
    loan = bridge_loan_terms(p, r0_raw, arv, d_hold, d_rehab, market, levered=levered, bridge_ltc_p=bridge_ltc_p, rate=rate)

    c_buy = market["buy_fixed"] + market["buy_pct"] * p + loan["mort_tax"]
    tdi = tdi_tx_title(arv) if market["tdi_tx_title"] else 0.0
    c_sell = arv * (COMM_PCT + CONC_PCT + market["xfer_sell_pct"] + sell_cost_add_pct) + tdi + market["sell_fixed"]

    tau = effective_tax_rate(prop, market, p, override=tax_rate_override)
    tax_hold = tau * p * h_yr
    ins_hold = max(500.0, 0.009 * (p + r0_raw) * h_yr)
    util_mo = 250.0 if is_attached(prop) else (300.0 if sqft <= 2500 else 375.0)
    hoa_mo, hoa_imp = effective_hoa_monthly(prop, hoa_override)
    c_nd = tax_hold + ins_hold + (util_mo + hoa_mo) * h_mo

    tpc = p + r_tot + c_buy + c_sell + c_nd + loan["interest_drawn"] + loan["pts"] + loan["lender_fee"]
    peak_cash = (p + r_tot - loan["L_tot"]) + c_buy + loan["lender_fee"] + loan["pts"] + c_nd + loan["interest_drawn"]
    nfp = arv - tpc
    margin_arv = nfp / arv
    coc = nfp / peak_cash if peak_cash > 0 else float("nan")
    ear = safe_ear(coc, d_hold) if not math.isnan(coc) else float("nan")
    ear_30 = safe_ear(coc, d_hold + 30.0) if not math.isnan(coc) else float("nan")

    xirr = None
    if compute_xirr and peak_cash > 0 and nfp > -peak_cash:
        cfs: List[Tuple[float, float]] = []
        day0_out = -((p + r0_raw - loan["L_tot"]) + c_buy + loan["lender_fee"] + loan["pts"])
        cfs.append((0.0, day0_out))
        n_m = max(1, int(math.ceil(d_hold / 30.416667)))
        cont_amt = r_tot - r0_raw
        n_rehab_m = max(1, int(math.ceil(d_rehab / 30.416667)))
        for m in range(1, n_m + 1):
            day = min(d_hold, m * (d_hold / n_m))
            out_m = (c_nd + loan["interest_drawn"]) / n_m
            if m <= n_rehab_m:
                out_m += cont_amt / n_rehab_m
            cfs.append((day, -out_m))
        cfs.append((d_hold, arv - c_sell - loan["L_tot"]))
        xirr = solve_xirr_dated(cfs)

    mao = closed_form_flip_mao(
        prop, market, arv_override=arv, r0_override=r0_raw, r_total_override=r_tot,
        levered=levered, hoa_override=hoa_override, bridge_ltc_p=bridge_ltc_p,
    )

    return {
        "p": p, "arv": arv, "r0": r0_raw, "r_tot": r_tot, "c_cont": ramp["c_total"], "r_psf": ramp["r_psf"],
        "d_rehab": d_rehab, "d_list": hold["d_list"], "d_hold": d_hold,
        "c_buy": c_buy, "c_sell": c_sell, "tdi_tx": tdi, "tax_hold": tax_hold, "ins_hold": ins_hold,
        "util_hold": util_mo * h_mo, "hoa_mo": hoa_mo, "hoa_imputed": hoa_imp, "hoa_hold": hoa_mo * h_mo,
        "c_nd": c_nd, "loan": loan, "tpc": tpc, "peak_cash": peak_cash,
        "nfp": nfp, "margin_arv": margin_arv, "coc": coc, "ear": ear, "ear_30d": ear_30,
        "xirr": xirr, "mao": mao, "req_discount_pct": (p - mao) / p if (mao is not None and p > 0) else None,
    }


def rental_opex(
    prop: Dict[str, Any], market: Dict[str, Any], rent_mo: float, val_basis: float,
    vac_rate: float = VAC_RATE, tax_rate_override: Optional[float] = None,
    hoa_override: Optional[float] = None, opex_age_mult: float = 1.0,
) -> Dict[str, Any]:
    gsr = 12.0 * rent_mo
    vac = vac_rate * gsr
    egi = gsr - vac
    tau = effective_tax_rate(prop, market, val_basis, override=tax_rate_override)
    tax_yr = val_basis * tau
    ins_yr = effective_ins_annual(prop, market, val_basis)
    pm_yr = PM_EGI_PCT * egi
    maint_yr = MAINT_GSR_PCT * gsr * opex_age_mult
    capex_yr = CAPEX_GSR_PCT * gsr * opex_age_mult
    lease_yr = LEASE_GSR_PCT * gsr
    hoa_mo, hoa_imp = effective_hoa_monthly(prop, hoa_override)
    hoa_yr = 12.0 * hoa_mo
    opex_incl = tax_yr + ins_yr + pm_yr + maint_yr + capex_yr + lease_yr + hoa_yr
    noi_econ = egi - opex_incl
    return {
        "gsr": gsr, "vac": vac, "egi": egi, "tax_yr": tax_yr, "ins_yr": ins_yr,
        "pm_yr": pm_yr, "maint_yr": maint_yr, "capex_yr": capex_yr, "lease_yr": lease_yr,
        "hoa_mo": hoa_mo, "hoa_yr": hoa_yr, "hoa_imputed": hoa_imp,
        "opex_incl": opex_incl, "oer": (opex_incl / egi) if egi > 0 else float("inf"),
        "noi_econ": noi_econ,
    }


def five_yr_bh_irr(
    e0: float, loan: float, annual_rate: float, val0: float, gsr0: float,
    tax0: float, ins0: float, hoa0: float, vac_rate: float,
    g_apprec: float = IRR_APPREC_ANCHOR, g_rent: float = IRR_RENT_GROWTH,
    exit_pct: float = EXIT_SELL_PCT_5YR, opex_age_mult: float = 1.0,
) -> Dict[str, Any]:
    if e0 <= 0:
        return {"net_profit_5yr": None, "em_5yr": None, "irr_5yr": None}
    ads = 12.0 * calc_pmt(loan, annual_rate, PERM_TERM_MO)
    cfs = [-e0]
    for yr in range(1, 6):
        gsr = gsr0 * ((1.0 + g_rent) ** (yr - 1))
        egi = gsr * (1.0 - vac_rate)
        tax = tax0 * ((1.0 + g_apprec) ** (yr - 1))
        ins = ins0 * ((1.0 + g_apprec) ** (yr - 1))
        hoa = hoa0 * ((1.0 + g_rent) ** (yr - 1))
        opex = tax + ins + hoa + PM_EGI_PCT * egi + (MAINT_GSR_PCT + CAPEX_GSR_PCT) * gsr * opex_age_mult + LEASE_GSR_PCT * gsr
        cf = (egi - opex) - ads
        if yr < 5:
            cfs.append(cf)
        else:
            v5 = val0 * ((1.0 + g_apprec) ** 5)
            b60 = loan_balance_after(loan, annual_rate, PERM_TERM_MO, 60)
            cfs.append(cf + v5 * (1.0 - exit_pct) - b60)
    net_profit = sum(cfs)
    irr = solve_irr_periodic(cfs, periods_per_year=1.0)
    return {"net_profit_5yr": net_profit, "em_5yr": (e0 + net_profit) / e0, "irr_5yr": irr}


def underwrite_bh(
    prop: Dict[str, Any],
    market: Dict[str, Any],
    levered: bool = True,
    rent_override: Optional[float] = None,
    r0_override: Optional[float] = None,
    rate_override: Optional[float] = None,
    vac_override: Optional[float] = None,
    tax_rate_override: Optional[float] = None,
    hoa_override: Optional[float] = None,
    opex_age_mult: float = 1.0,
    g_apprec: float = IRR_APPREC_ANCHOR,
    compute_irr: bool = True,
) -> Optional[Dict[str, Any]]:
    rent_mo = rent_override if rent_override is not None else prop.get("rent_estimate_monthly")
    sqft = safe_sqft(prop)
    p = safe_list_price(prop)
    if rent_mo is None or rent_mo <= 0 or sqft <= 0 or p <= 0:
        return None
    rent_mo = float(rent_mo)
    arv_raw = prop.get("arv_estimate")
    val_basis = float(arv_raw) if (arv_raw is not None and arv_raw > 0) else p

    r0_raw = max(0.0, float(r0_override if r0_override is not None else (prop.get("repair_estimate") or 0.0)))
    ramp = rehab_ramps(r0_raw, sqft, safe_year_built(prop))
    r_tot = ramp["r_base"]

    vac_rate = vac_override if vac_override is not None else VAC_RATE
    op = rental_opex(prop, market, rent_mo, val_basis, vac_rate=vac_rate, tax_rate_override=tax_rate_override,
                     hoa_override=hoa_override, opex_age_mult=opex_age_mult)

    rate = rate_override if rate_override is not None else PERM_RATE
    l_bh = PERM_LTV * p if levered else 0.0
    m_tax = mortgage_tax(market, l_bh, PERM_TERM_MO) if levered else 0.0
    c_buy = 0.030 * p + m_tax
    b_all = p + r_tot + c_buy
    e0 = (p - l_bh) + r_tot + c_buy
    m_pmt = calc_pmt(l_bh, rate, PERM_TERM_MO)
    ads = 12.0 * m_pmt
    pitia = m_pmt + (op["tax_yr"] + op["ins_yr"] + op["hoa_yr"]) / 12.0
    cf_yr = op["noi_econ"] - ads
    cf_mo = cf_yr / 12.0
    coc = cf_yr / e0 if e0 > 0 else float("nan")
    cap_all = op["noi_econ"] / b_all if b_all > 0 else float("nan")
    dscr_econ = (op["noi_econ"] / ads) if ads > 0 else None
    dscr_lender = (rent_mo / pitia) if (levered and pitia > 0) else None
    ber_exact = ((op["opex_incl"] - op["pm_yr"]) + ads) / (op["gsr"] * (1.0 - PM_EGI_PCT)) if op["gsr"] > 0 else float("inf")

    y5 = five_yr_bh_irr(
        e0, l_bh, rate, val_basis, op["gsr"], op["tax_yr"], op["ins_yr"], op["hoa_yr"],
        vac_rate, g_apprec=g_apprec, opex_age_mult=opex_age_mult,
    ) if compute_irr else {}

    return {
        "p": p, "val_basis": val_basis, "r0": r0_raw, "r_tot": r_tot, "rent_mo": rent_mo,
        "opex": op, "loan": l_bh, "mort_tax": m_tax, "c_buy": c_buy, "b_all": b_all, "e0": e0,
        "pmt": m_pmt, "ads": ads, "pitia": pitia, "cf_yr": cf_yr, "cf_mo": cf_mo,
        "coc": coc, "cap_all_in": cap_all, "dscr_econ": dscr_econ, "dscr_lender": dscr_lender,
        "ber_exact": ber_exact, "irr_5yr": y5.get("irr_5yr"),
    }


def underwrite_brrrr(
    prop: Dict[str, Any],
    market: Dict[str, Any],
    levered: bool = True,
    arv_override: Optional[float] = None,
    rent_override: Optional[float] = None,
    r0_override: Optional[float] = None,
    refi_rate_override: Optional[float] = None,
    vac_override: Optional[float] = None,
    tax_rate_override: Optional[float] = None,
    hoa_override: Optional[float] = None,
    opex_age_mult: float = 1.0,
    auto_size_ltv: bool = True,
    g_apprec: float = IRR_APPREC_ANCHOR,
    compute_irr: bool = True,
) -> Optional[Dict[str, Any]]:
    arv_raw = arv_override if arv_override is not None else prop.get("arv_estimate")
    rent_raw = rent_override if rent_override is not None else prop.get("rent_estimate_monthly")
    sqft = safe_sqft(prop)
    p = safe_list_price(prop)
    if arv_raw is None or arv_raw <= 0 or rent_raw is None or rent_raw <= 0 or sqft <= 0 or p <= 0:
        return None
    arv = float(arv_raw)
    rent_mo = float(rent_raw)
    r0_raw = max(0.0, float(r0_override if r0_override is not None else (prop.get("repair_estimate") or 0.0)))
    ramp = rehab_ramps(r0_raw, sqft, safe_year_built(prop))
    r_tot = ramp["r_base"]
    d_rehab = ramp["d_rehab"]
    d_bridge = max(180, d_rehab + 45)
    h_br_mo = d_bridge / (365.0 / 12.0)

    vac_rate = vac_override if vac_override is not None else VAC_RATE
    op = rental_opex(prop, market, rent_mo, arv, vac_rate=vac_rate, tax_rate_override=tax_rate_override,
                     hoa_override=hoa_override, opex_age_mult=opex_age_mult)

    bridge = bridge_loan_terms(p, r0_raw, arv, d_bridge, d_rehab, market, levered=levered)
    c_buy_1 = 0.025 * p + bridge["mort_tax"]
    tau = effective_tax_rate(prop, market, p, override=tax_rate_override)
    carry_1 = (tau * p / 12.0 + 1.25 * op["ins_yr"] / 12.0 + 200.0 + op["hoa_mo"]) * h_br_mo
    c_pre = (p - bridge["L_p"]) + (r_tot - bridge["L_r"]) + c_buy_1 + bridge["pts"] + bridge["lender_fee"] + bridge["interest_drawn"] + carry_1

    refi_rate = refi_rate_override if refi_rate_override is not None else PERM_RATE
    tia_mo = (op["tax_yr"] + op["ins_yr"] + op["hoa_yr"]) / 12.0

    l_max_ltv = PERM_LTV * arv
    l_max_dscr_l = solve_max_loan_for_pmt(rent_mo / 1.20 - tia_mo, refi_rate, PERM_TERM_MO)
    l_max_dscr_e = solve_max_loan_for_pmt((op["noi_econ"] / 12.0) / 1.00, refi_rate, PERM_TERM_MO)

    if not levered:
        l_refi = 0.0
    elif auto_size_ltv:
        l_refi = max(0.0, min(l_max_ltv, l_max_dscr_l, l_max_dscr_e))
    else:
        l_refi = l_max_ltv

    mort_tax_refi = mortgage_tax(market, l_refi, PERM_TERM_MO) if l_refi > 0 else 0.0
    c_refi = (REFI_CC_PCT * l_refi + mort_tax_refi) if l_refi > 0 else 0.0
    cash_back = l_refi - bridge["L_tot"] - c_refi
    total_all_in = p + r_tot + c_buy_1 + bridge["pts"] + bridge["lender_fee"] + bridge["interest_drawn"] + carry_1 + c_refi
    clid = total_all_in - l_refi
    assert abs((clid + cash_back) - c_pre) < 1e-6, f"BRRRR conservation failed on {prop['id']}"

    cap_recov_pct = 0.0 if c_pre <= 0 else float(np.clip(cash_back / c_pre, 0.0, 1.0))
    surplus = max(0.0, -clid)

    m_pmt = calc_pmt(l_refi, refi_rate, PERM_TERM_MO)
    ads = 12.0 * m_pmt
    pitia = m_pmt + tia_mo
    cf_yr = op["noi_econ"] - ads
    cf_mo = cf_yr / 12.0
    dscr_econ = (op["noi_econ"] / ads) if ads > 0 else None
    dscr_lender = (rent_mo / pitia) if (l_refi > 0 and pitia > 0) else None

    if clid <= 0.0:
        status_badge = "FULL_RECOVERY" if cf_mo >= 0.0 else "CASH_OUT_TRAP"
    else:
        status_badge = "STANDARD"

    uncon_badge = status_badge
    uncon_cf_mo = cf_mo
    uncon_clid = clid
    if auto_size_ltv and levered:
        u_mt = mortgage_tax(market, l_max_ltv, PERM_TERM_MO)
        u_cr = REFI_CC_PCT * l_max_ltv + u_mt
        u_allin = p + r_tot + c_buy_1 + bridge["pts"] + bridge["lender_fee"] + bridge["interest_drawn"] + carry_1 + u_cr
        uncon_clid = u_allin - l_max_ltv
        u_ads = 12.0 * calc_pmt(l_max_ltv, refi_rate, PERM_TERM_MO)
        uncon_cf_mo = (op["noi_econ"] - u_ads) / 12.0
        if uncon_clid <= 0.0 and uncon_cf_mo < 0.0:
            uncon_badge = "CASH_OUT_TRAP"
        elif uncon_clid <= 0.0 and uncon_cf_mo >= 0.0:
            uncon_badge = "FULL_RECOVERY"
        else:
            uncon_badge = "STANDARD"

    irr_5yr = None
    if compute_irr:
        m_refi = max(1, int(round(h_br_mo)))
        dated: List[Tuple[float, float]] = [(0.0, -c_pre), (m_refi * 30.416667, cash_back)]
        for mo in range(m_refi + 1, 61):
            yr_idx = (mo - 1) // 12
            gsr_m = rent_mo * ((1.0 + IRR_RENT_GROWTH) ** yr_idx)
            egi_m = gsr_m * (1.0 - vac_rate)
            tax_m = (op["tax_yr"] / 12.0) * ((1.0 + g_apprec) ** yr_idx)
            ins_m = (op["ins_yr"] / 12.0) * ((1.0 + g_apprec) ** yr_idx)
            hoa_m = op["hoa_mo"] * ((1.0 + IRR_RENT_GROWTH) ** yr_idx)
            opex_m = tax_m + ins_m + hoa_m + PM_EGI_PCT * egi_m + (MAINT_GSR_PCT + CAPEX_GSR_PCT) * gsr_m * opex_age_mult + LEASE_GSR_PCT * gsr_m
            cf_m = (egi_m - opex_m) - m_pmt
            if mo == 60:
                v5 = arv * ((1.0 + g_apprec) ** 5)
                b_rem = loan_balance_after(l_refi, refi_rate, PERM_TERM_MO, 60 - m_refi)
                cf_m += v5 * (1.0 - EXIT_SELL_PCT_5YR) - b_rem
            dated.append((mo * 30.416667, cf_m))
        irr_5yr = solve_xirr_dated(dated)

    return {
        "p": p, "arv": arv, "r0": r0_raw, "r_tot": r_tot, "rent_mo": rent_mo,
        "c_pre": c_pre, "l_refi": l_refi, "ltv_actual": (l_refi / arv) if arv > 0 else 0.0,
        "cash_back": cash_back, "clid": clid, "cap_recov_pct": cap_recov_pct,
        "surplus": surplus, "cf_mo": cf_mo, "dscr_econ": dscr_econ, "dscr_lender": dscr_lender,
        "status_badge": status_badge, "opex": op, "irr_5yr": irr_5yr,
        "unconstrained_75": {"clid": uncon_clid, "cf_mo": uncon_cf_mo, "status_badge": uncon_badge},
    }


# ---------------------------------------------------------------------------
# 4. Data-Quality Audit & Confidence Score C = prod(1 - pi_j)
# ---------------------------------------------------------------------------
def audit_data_quality(
    prop: Dict[str, Any],
    market: Dict[str, Any],
    lookup_tier: str,
    is_duplicate: bool = False,
    enforce_zcta: bool = True,
) -> Dict[str, Any]:
    flags: List[Dict[str, Any]] = []
    quarantine_reasons: List[str] = []
    partial_blocks: List[str] = []

    def add_flag(code: str, pi: float, detail: str, direction: str = "neutral"):
        flags.append({"code": code, "pi": pi, "detail": detail, "direction": direction})

    status = str(prop.get("status") or "").strip()
    if status.lower() not in LIVE_STATUSES:
        quarantine_reasons.append(f"NON_ACTIVE:{status or 'Blank'}")
    if is_duplicate:
        quarantine_reasons.append("DUPLICATE_ADDRESS_ZIP")
    sqft = prop.get("sqft")
    if sqft is None or sqft <= 0:
        quarantine_reasons.append("INVALID_SQFT")
    lp = prop.get("list_price")
    if lp is None or lp <= 0:
        quarantine_reasons.append("INVALID_LIST_PRICE")
    z = str(prop.get("zip") or "").strip()
    zip_ok, zip_reason, zcta_loaded = validate_residential_zip(z, enforce_zcta=enforce_zcta)
    if not zip_ok and zip_reason:
        quarantine_reasons.append(zip_reason)
    if enforce_zcta and not zcta_loaded:
        add_flag("ZCTA_MASTER_UNAVAILABLE", 0.05, "Offline Census ZCTA master list missing; only static PO-Box check active")
    has_verified_arv = prop.get("verified_arv") is not None and float(prop["verified_arv"]) > 0
    has_verified_rent = prop.get("verified_rent") is not None and float(prop["verified_rent"]) > 0
    arv = float(prop["verified_arv"]) if has_verified_arv else prop.get("arv_estimate")
    rent = float(prop["verified_rent"]) if has_verified_rent else prop.get("rent_estimate_monthly")
    if (arv is None or arv <= 0) and (rent is None or rent <= 0):
        quarantine_reasons.append("MISSING_ARV_AND_RENT")
    if arv is not None and arv > 0 and lp is not None and lp > 1.5 * arv:
        quarantine_reasons.append("LIST_GT_150PCT_ARV")
    rep_raw_chk = prop.get("repair_estimate")
    if rep_raw_chk is not None and rep_raw_chk < 0:
        quarantine_reasons.append("INVALID_REPAIR_ESTIMATE")
    beds_chk, baths_chk = prop.get("beds"), prop.get("baths")
    if (beds_chk is not None and beds_chk < 0) or (baths_chk is not None and baths_chk < 0):
        quarantine_reasons.append("INVALID_BEDS_BATHS")

    # Partial-field routing
    if arv is None or arv <= 0:
        partial_blocks.extend(["flip", "brrrr"])
        add_flag("ARV_MISSING", 0.08, "ARV missing: Flip & BRRRR blocked; BH runs")
    if rent is None or rent <= 0:
        partial_blocks.extend(["bh", "brrrr"])
        add_flag("RENT_MISSING", 0.05, "Rent missing: BH & BRRRR blocked; Flip runs")

    # Market lookup fallback transparency (CITY_LOOKUP adds zero penalty -> exact parity)
    if lookup_tier == "STATE_DEFAULT":
        add_flag("MARKET_STATE_DEFAULT", 0.05, f"Using state non-homestead default ({prop.get('state')})")
    elif lookup_tier == "NATIONAL_DEFAULT":
        add_flag("MARKET_NATIONAL_DEFAULT", 0.08, "Using national fallback tax/FMR defaults")

    # Missing year_built fallback
    yr_raw = prop.get("year_built")
    if yr_raw is None or yr_raw <= 0:
        add_flag("YEAR_BUILT_MISSING", 0.05, "year_built missing; defaulted to 1990")
    yr = safe_year_built(prop)
    age = REF_YEAR - yr

    # Source reliability (softened when verified comps are supplied)
    src = str(prop.get("source") or "").strip()
    src_mult = 0.5 if (has_verified_arv or has_verified_rent) else 1.0
    src_note = " (comps verified)" if (has_verified_arv or has_verified_rent) else ""
    if src == "Partner Feed":
        add_flag("SRC_UNVERIFIED_FEED", 0.15 * src_mult, f"Unverified Partner Feed{src_note}")
    elif src in ("Wholesaler Email", "Auction Feed"):
        add_flag("SRC_SEMI_VERIFIED", 0.10 * src_mult, f"{src} — verify title & comps{src_note}")
    elif src == "Legacy System":
        add_flag("SRC_LEGACY_SYSTEM", 0.10 * src_mult, f"Legacy System — verify currency & comps{src_note}")
    elif src == "County Records":
        add_flag("SRC_COUNTY_RECORDS", 0.05 * src_mult, f"County Records — public physicals; verify ARV/rent/interior{src_note}")

    # Stale 'New' status contradiction
    days_listed = int(prop.get("days_listed") or 0)
    if status.lower() == "new" and days_listed > 30:
        add_flag("NEW_STATUS_STALE", 0.05, f"Status 'New' contradicts {days_listed} days listed (>30d)")

    # Physical / layout / HOA anomalies
    beds, baths = prop.get("beds"), prop.get("baths")
    lot = prop.get("lot_sqft") or 0
    if is_layout_obsolete(prop):
        add_flag("LAYOUT_OBSOLESCENCE", 0.08, f"Layout {beds}bd/{baths}ba obsolescence/swap risk")
    if is_attached(prop) and lot > 6000:
        add_flag("TH_LOT_ANOMALY", 0.08, f"{prop.get('property_type')} lot {int(lot):,} sf (>6,000 sf)")
    if is_attached(prop) and prop.get("hoa_monthly") is None:
        add_flag("HOA_MISSING_ATTACHED", 0.12, f"Missing HOA: imputed ${IMPUTED_TH_HOA:.0f}/mo")

    # Rehab & age anomalies
    rep = max(0.0, float(prop.get("repair_estimate") or 0.0))
    sq_val = safe_sqft(prop)
    if sq_val > 0 and beds is not None and beds >= 1 and (sq_val / beds) < 250.0:
        add_flag(
            "SQFT_PER_BED_ANOMALY",
            0.12,
            f"Tiny {sq_val / beds:.0f} sf/bed ({int(sq_val)} sf for {beds}bd) — verify sqft/beds",
        )
    if sq_val > 0:
        r_psf = rep / sq_val
        if rep == 0.0 and age >= 30:
            add_flag("ZERO_REHAB_OLD_BUILD", 0.15, f"$0 repair on {age}-yr build; ${ZERO_REHAB_FLOOR_PSF:.0f}/sf floor applied")
        elif r_psf < 10.0 or (r_psf < 15.0 and age >= 20):
            add_flag("REPAIR_UNDERSTATED", 0.10, f"Repair ${r_psf:.2f}/sf below $15/sf floor on {age}-yr build")

    # ARV/sqft outlier (suppressed when verified_arv override is provided)
    if sq_val > 0 and arv is not None and arv > 0 and not has_verified_arv:
        arv_psf = arv / sq_val
        if arv_psf < market["min_arv_psf"]:
            add_flag("ARV_OUTLIER_LOW", 0.10, f"ARV ${arv_psf:.2f}/sf below ${market['min_arv_psf']:.0f}/sf floor")

    # Bidirectional rent outlier vs FY2026 FMR/SAFMR (suppressed when verified_rent override is provided)
    fmr = get_fmr_benchmark(prop, market)
    rent_ratio_vs_fmr = None
    if rent is not None and rent > 0 and fmr > 0:
        rent_ratio_vs_fmr = rent / fmr
        if not has_verified_rent:
            if rent_ratio_vs_fmr >= 1.35:
                add_flag("RENT_OUTLIER_HIGH", 0.10, f"Rent +{(rent_ratio_vs_fmr - 1) * 100:.1f}% vs FMR ${fmr:,.0f}", direction="high")
            elif rent_ratio_vs_fmr <= 0.65:
                add_flag("RENT_OUTLIER_LOW", 0.10, f"Rent {(rent_ratio_vs_fmr - 1) * 100:.1f}% vs FMR ${fmr:,.0f}", direction="low")

    c_score = 1.0
    for f in flags:
        c_score *= (1.0 - f["pi"])
    gamma = 0.80 + 0.20 * c_score

    return {
        "quarantined": len(quarantine_reasons) > 0,
        "quarantine_reasons": quarantine_reasons,
        "partial_blocks": sorted(set(partial_blocks)),
        "flags": flags,
        "flag_codes": [f["code"] for f in flags],
        "confidence_C": round(c_score, 6),
        "gamma": round(gamma, 6),
        "fmr_benchmark": fmr,
        "rent_vs_fmr_ratio": round(rent_ratio_vs_fmr, 4) if rent_ratio_vs_fmr is not None else None,
        "dom_leverage_signal": int(prop.get("days_listed") or 0) >= 45,
    }


# ---------------------------------------------------------------------------
# 5. Per-Property Correlated Monte Carlo (Strict IIA via CRN seed!)
# ---------------------------------------------------------------------------
def mc_simulate_property(
    prop: Dict[str, Any], market: Dict[str, Any], dq: Dict[str, Any],
    n_trials: int = DEFAULT_N_MC, seed: int = DEFAULT_SEED,
    levered: bool = True,
) -> Dict[str, Any]:
    out: Dict[str, Any] = {"flip": None, "bh": None, "brrrr": None}
    sqft = safe_sqft(prop)
    p = safe_list_price(prop)
    if sqft <= 0 or p <= 0 or n_trials <= 0:
        return out

    pid_hash = zlib.crc32(str(prop.get("id") or "").encode("utf-8")) & 0xFFFFFFFF
    rng = np.random.default_rng(seed + pid_hash)
    z = rng.standard_normal((n_trials, 6)) @ COPULA_L.T
    u = np.clip(norm.cdf(z), 1e-6, 1.0 - 1e-6)

    has_verified_arv = prop.get("verified_arv") is not None and float(prop["verified_arv"]) > 0
    has_verified_rent = prop.get("verified_rent") is not None and float(prop["verified_rent"]) > 0

    low_conf = dq["confidence_C"] < 0.72 or str(prop.get("source") or "") in ("Partner Feed", "Legacy System")
    yr = safe_year_built(prop)
    age = REF_YEAR - yr

    t_scale = math.sqrt(5.0 / 3.0)
    sigma_arv = 0.04 if has_verified_arv else (0.09 if low_conf else 0.06)
    arv_mult = np.clip(1.0 + (sp_t.ppf(u[:, 0], df=5) / t_scale) * sigma_arv, 0.60, 1.40)

    t_scale_r = math.sqrt(6.0 / 4.0)
    has_rent_out = ("RENT_OUTLIER_HIGH" in dq["flag_codes"]) or ("RENT_OUTLIER_LOW" in dq["flag_codes"])
    sigma_rent = 0.04 if has_verified_rent else (0.12 if (has_rent_out or low_conf) else 0.07)
    rent_mult = np.clip(1.0 + (sp_t.ppf(u[:, 1], df=6) / t_scale_r) * sigma_rent, 0.50, 1.50)

    # Zero double-counting: rehab overrun multiplies raw R0 directly (never R0*(1+c))
    if low_conf or ("REPAIR_UNDERSTATED" in dq["flag_codes"]):
        med_excess, sig_ln = 0.18, 0.85
    else:
        med_excess, sig_ln = 0.10, 0.75
    rehab_mult = np.clip(0.90 + np.exp(math.log(med_excess) + sig_ln * z[:, 2]), 0.90, 2.50)

    gamma_scale = 18.0 if low_conf else 12.0
    hold_delay_d = np.clip(sp_gamma.ppf(u[:, 3], a=2.0, scale=gamma_scale), 0.0, 150.0)
    vac_draw = np.clip(sp_beta.ppf(u[:, 4], a=4.2, b=55.8), 0.02, 0.25)

    rate_shock = 0.0065 * z[:, 5]
    perm_rate_draw = np.clip(PERM_RATE + rate_shock, 0.045, 0.11)
    bridge_rate_draw = np.clip(BRIDGE_RATE + 0.5 * rate_shock, 0.075, 0.145)

    if is_attached(prop) and prop.get("hoa_monthly") is None:
        hoa_draw = rng.triangular(150.0, 250.0, 400.0, size=n_trials)
    elif prop.get("hoa_monthly") is not None:
        hoa_draw = np.full(n_trials, max(0.0, float(prop["hoa_monthly"])))
    else:
        hoa_draw = np.zeros(n_trials)

    k_age = 12.0 if age >= 35 else 25.0
    opex_mult = np.clip(rng.gamma(shape=k_age, scale=1.0 / k_age, size=n_trials), 0.5, 2.2)

    r0_feed = max(0.0, float(prop.get("repair_estimate") or 0.0))
    r0_center = ZERO_REHAB_FLOOR_PSF * sqft if (r0_feed == 0.0 and age >= 30) else r0_feed
    r_draw = r0_center * rehab_mult
    d_rehab = rehab_ramps(r0_center, sqft, yr)["d_rehab"]

    # Flip MC (with one-sided Bayesian spread shrinkage for unverified comps)
    arv_raw = float(prop["verified_arv"]) if has_verified_arv else prop.get("arv_estimate")
    if arv_raw is not None and arv_raw > 0:
        sigma_obs_arv = 0.05 if has_verified_arv else (0.12 if low_conf else 0.08)
        arv_mc_center = bayesian_shrink_arv(p, r0_center, float(arv_raw), sigma_obs_arv, verified=has_verified_arv)
        arv_draw = arv_mc_center * arv_mult
        d_list = 45 + (15 if is_layout_obsolete(prop) else 0)
        d_hold = d_rehab + d_list + 50.0 + hold_delay_d
        h_yr = d_hold / 365.0
        h_mo = d_hold / (365.0 / 12.0)
        if levered:
            l_cap = BRIDGE_MAX_ARV * arv_draw
            l_tot = np.maximum(0.0, np.minimum(BRIDGE_LTC_P * p + r0_center, l_cap))
            l_p = np.minimum(BRIDGE_LTC_P * p, l_tot)
            l_r = np.maximum(0.0, l_tot - l_p)
            pts = BRIDGE_PTS * l_tot
            fl_mt = market["mort_tax_pct"] * l_tot if market["mort_tax_min_months"] <= 12 else 0.0
            eff_rehab = np.minimum(d_rehab, d_hold)
            int_dr = bridge_rate_draw * (l_p * d_hold + l_r * (d_hold - 0.5 * eff_rehab)) / 365.0
            fee_vec = BRIDGE_FEE
        else:
            l_tot = np.zeros(n_trials)
            pts = np.zeros(n_trials)
            fl_mt = np.zeros(n_trials)
            int_dr = np.zeros(n_trials)
            fee_vec = 0.0
        c_buy = market["buy_fixed"] + market["buy_pct"] * p + fl_mt
        tdi_vec = (780.0 + np.round(0.00494 * (arv_draw - 100_000.0))) if market["tdi_tx_title"] else np.zeros(n_trials)
        c_sell = arv_draw * (COMM_PCT + CONC_PCT + market["xfer_sell_pct"]) + tdi_vec + market["sell_fixed"]
        tau_p = effective_tax_rate(prop, market, p)
        tax_h = tau_p * p * h_yr
        ins_h = np.maximum(500.0, 0.009 * (p + r0_center) * h_yr)
        util_mo = 250.0 if is_attached(prop) else (300.0 if sqft <= 2500 else 375.0)
        c_nd = tax_h + ins_h + (util_mo + hoa_draw) * h_mo
        nfp_vec = arv_draw - (p + r_draw + c_buy + c_sell + c_nd + int_dr + pts + fee_vec)
        p10, p50, p90 = np.percentile(nfp_vec, [10, 50, 90])
        p5_cut = np.percentile(nfp_vec, 5)
        hurdle_vec = np.maximum(30_000.0, 0.10 * arv_draw)
        margin_vec = nfp_vec / np.maximum(arv_draw, 1.0)
        out["flip"] = {
            "nfp_p10": float(p10),
            "nfp_p50": float(p50),
            "nfp_p90": float(p90),
            "cvar95": float(np.mean(nfp_vec[nfp_vec <= p5_cut])),
            "p_loss": float(np.mean(nfp_vec < 0.0)),
            "p_clear_hurdle": float(np.mean(nfp_vec >= hurdle_vec)),
            "p10_margin_arv": float(np.percentile(margin_vec, 10)),
            "arv_post_shrinkage": float(arv_mc_center),
        }

    # BH & BRRRR MC
    rent_raw = float(prop["verified_rent"]) if has_verified_rent else prop.get("rent_estimate_monthly")
    if rent_raw is not None and rent_raw > 0:
        rent_center = float(rent_raw)
        rent_draw = rent_center * rent_mult
        arv_base_vec = (float(arv_raw) * arv_mult) if (arv_raw is not None and arv_raw > 0) else np.full(n_trials, p)
        gsr = 12.0 * rent_draw
        egi = gsr * (1.0 - vac_draw)
        val_scalar = float(arv_raw) if (arv_raw is not None and arv_raw > 0) else p
        tau_v = effective_tax_rate(prop, market, val_scalar)
        tax_yr = arv_base_vec * tau_v
        if prop.get("insurance_annual") is not None and float(prop["insurance_annual"]) > 0:
            ins_yr = np.full(n_trials, float(prop["insurance_annual"]))
        elif is_attached(prop):
            ins_yr = np.maximum(market["ins_min_th"], arv_base_vec * market["ins_rate_th"])
        else:
            ins_yr = np.maximum(market["ins_min_sfr"], arv_base_vec * market["ins_rate_sfr"])
        opex = tax_yr + ins_yr + PM_EGI_PCT * egi + (MAINT_GSR_PCT + CAPEX_GSR_PCT) * gsr * opex_mult + LEASE_GSR_PCT * gsr + 12.0 * hoa_draw
        noi = egi - opex

        rm = perm_rate_draw / 12.0
        f = (1.0 + rm) ** PERM_TERM_MO
        if levered:
            l_bh = PERM_LTV * p
            ads_bh = 12.0 * l_bh * (rm * f) / (f - 1.0)
            cf_mo_bh = (noi - ads_bh) / 12.0
            dscr_bh = noi / ads_bh
        else:
            ads_bh = np.zeros(n_trials)
            cf_mo_bh = noi / 12.0
            dscr_bh = np.full(n_trials, 99.0)
        p10_cf, p50_cf, p90_cf = np.percentile(cf_mo_bh, [10, 50, 90])
        p5_cf = np.percentile(cf_mo_bh, 5)
        out["bh"] = {
            "cf_mo_p10": float(p10_cf),
            "cf_mo_p50": float(p50_cf),
            "cf_mo_p90": float(p90_cf),
            "cvar95_cf_mo": float(np.mean(cf_mo_bh[cf_mo_bh <= p5_cf])),
            "dscr_econ_p10": float(np.percentile(dscr_bh, 10)),
            "p_cf_neg": float(np.mean(cf_mo_bh < 0.0)),
        }

        if arv_raw is not None and arv_raw > 0:
            if levered:
                det_br = underwrite_brrrr(prop, market, levered=True, r0_override=r0_center, auto_size_ltv=True, compute_irr=False)
                target_ltv = det_br["ltv_actual"] if det_br is not None else PERM_LTV
                l_refi_vec = np.minimum(PERM_LTV * arv_base_vec, target_ltv * arv_base_vec)
                ads_br = 12.0 * l_refi_vec * (rm * f) / (f - 1.0)
                cf_mo_br = (noi - ads_br) / 12.0
                dscr_br = np.where(ads_br > 0, noi / np.maximum(ads_br, 1e-6), 99.0)
            else:
                cf_mo_br = noi / 12.0
                dscr_br = np.full(n_trials, 99.0)
            out["brrrr"] = {
                "cf_mo_p10": float(np.percentile(cf_mo_br, 10)),
                "dscr_econ_p10": float(np.percentile(dscr_br, 10)),
                "p_cf_neg": float(np.mean(cf_mo_br < 0.0)),
            }

    return out


# ---------------------------------------------------------------------------
# 6. Brent's-Method Break-Even Kill-Switches
# ---------------------------------------------------------------------------
def brent_root(fn, lo: float, hi: float, xtol: float = 1e-3) -> Optional[float]:
    try:
        f_lo, f_hi = fn(lo), fn(hi)
        if abs(f_lo) < 1e-8:
            return float(lo)
        if abs(f_hi) < 1e-8:
            return float(hi)
        if f_lo * f_hi > 0:
            return None
        return float(brentq(fn, lo, hi, xtol=xtol, maxiter=200))
    except Exception:
        return None


def compute_breakevens(prop: Dict[str, Any], market: Dict[str, Any], r0_eval: float, levered: bool = True) -> Dict[str, Any]:
    be: Dict[str, Any] = {
        "flip_be_arv": None, "flip_be_arv_cushion_pct": None, "flip_be_rehab_headroom": None,
        "bh_be_rent": None, "bh_be_rent_cushion_pct": None, "bh_be_rate_pct": None,
        "brrrr_be_arv_clid0": None,
    }
    f0 = underwrite_flip(prop, market, levered=levered, r0_override=r0_eval, compute_xirr=False)
    if f0 is not None:
        arv0 = f0["arv"]
        be_arv = brent_root(
            lambda a: underwrite_flip(prop, market, levered=levered, arv_override=a, r0_override=r0_eval, compute_xirr=False)["nfp"],
            0.4 * arv0, 2.5 * arv0, xtol=0.05,
        )
        be_rehab = brent_root(
            lambda r: underwrite_flip(prop, market, levered=levered, r0_override=r0_eval, r_total_override=r, compute_xirr=False)["nfp"],
            0.0, 2.0 * arv0, xtol=0.05,
        )
        be["flip_be_arv"] = be_arv
        be["flip_be_arv_cushion_pct"] = (be_arv / arv0 - 1.0) if be_arv is not None else None
        be["flip_be_rehab_headroom"] = (be_rehab - f0["r_tot"]) if be_rehab is not None else None

    b0 = underwrite_bh(prop, market, levered=levered, r0_override=r0_eval, compute_irr=False)
    if b0 is not None:
        rm0 = b0["rent_mo"]
        be_rent = brent_root(
            lambda rn: underwrite_bh(prop, market, levered=levered, rent_override=rn, r0_override=r0_eval, compute_irr=False)["cf_mo"],
            100.0, 3.0 * rm0 + 5000.0, xtol=0.05,
        )
        be["bh_be_rent"] = be_rent
        be["bh_be_rent_cushion_pct"] = (be_rent / rm0 - 1.0) if be_rent is not None else None
        if levered:
            be_rate = brent_root(
                lambda rt: underwrite_bh(prop, market, levered=True, rate_override=rt, r0_override=r0_eval, compute_irr=False)["cf_mo"],
                0.005, 0.25, xtol=1e-5,
            )
            be["bh_be_rate_pct"] = be_rate

    if levered:
        br0 = underwrite_brrrr(prop, market, levered=True, r0_override=r0_eval, auto_size_ltv=False, compute_irr=False)
        if br0 is not None:
            arv0 = br0["arv"]
            be["brrrr_be_arv_clid0"] = brent_root(
                lambda a: underwrite_brrrr(prop, market, levered=True, arv_override=a, r0_override=r0_eval, auto_size_ltv=False, compute_irr=False)["clid"],
                0.4 * arv0, 3.5 * arv0, xtol=0.05,
            )
    return be


# ---------------------------------------------------------------------------
# 7. Full Pipeline Runner, Multi-Metric Sort & Explanations
# ---------------------------------------------------------------------------
def _fmt_breakdown(track: str, sc: Dict[str, Any], gamma: float, c_score: float) -> str:
    pl = sc["pillars"]
    if track == "flip":
        lhs = f"Margin {pl['margin']:.1f}*0.30 + Vel {pl['ear_30d']:.1f}*0.25 + P_clear {pl['p_clear']:.1f}*0.45"
    elif track == "bh":
        lhs = f"CoC {pl['coc']:.1f}*0.35 + DSCRp10 {pl['dscr_p10']:.1f}*0.30 + IRR5 {pl['irr_5yr']:.1f}*0.35"
    else:
        lhs = f"CapRecov {pl['cap_recov']:.1f}*0.40 + DSCRp10 {pl['dscr_p10']:.1f}*0.30 + IRR5 {pl['irr_5yr']:.1f}*0.30"
    return f"{lhs} = {sc['s_raw']:.2f} * {gamma:.3f} (C={c_score:.2f}) = {sc['s_adj']:.2f}"


def _primary_dollar_return(track: Optional[str], rec: Dict[str, Any]) -> float:
    if track == "flip" and rec["flip"] is not None:
        return float(rec["flip"]["nfp"])
    if track == "bh" and rec["bh"] is not None:
        return float(rec["bh"]["cf_mo"] * 12.0)
    if track == "brrrr" and rec["brrrr"] is not None:
        return float(rec["brrrr"]["cf_mo"] * 12.0 + rec["brrrr"]["surplus"])
    return -1e12


def _primary_p10(track: Optional[str], rec: Dict[str, Any]) -> float:
    if track and track in rec["scores"]:
        return float(rec["scores"][track]["p10_metric"])
    return -1e12


def _failed_gates_summary(rec: Dict[str, Any]) -> str:
    parts = []
    for t in ("flip", "bh", "brrrr"):
        g = rec["gates"].get(t)
        if g is None:
            continue
        if not g["passed"]:
            fails = [k for k, v in g["checks"].items() if not v]
            parts.append(f"{t}: {', '.join(fails)}")
    return "; ".join(parts)


def rank_properties(
    listings: List[Dict[str, Any]],
    *,
    n_mc: int = DEFAULT_N_MC,
    seed: int = DEFAULT_SEED,
    levered: bool = True,
    enforce_zcta: bool = True,
) -> List[Dict[str, Any]]:
    """
    Run the complete 4-stage pipeline on any list of property dicts and return
    records globally sorted across all calculated metrics with ranks & explanations.
    """
    seen_addrs: set[str] = set()
    records: List[Dict[str, Any]] = []

    for prop in listings:
        ver_arv = prop.get("verified_arv")
        ver_rent = prop.get("verified_rent")
        if (ver_arv is not None and float(ver_arv) > 0) or (ver_rent is not None and float(ver_rent) > 0):
            prop = dict(prop)
            if ver_arv is not None and float(ver_arv) > 0:
                prop["arv_estimate"] = float(ver_arv)
            if ver_rent is not None and float(ver_rent) > 0:
                prop["rent_estimate_monthly"] = float(ver_rent)

        market, lookup_tier = resolve_market(prop)
        norm_key = normalize_addr(prop)
        is_dup = False
        if str(prop.get("status") or "").strip().lower() in LIVE_STATUSES and norm_key != "|":
            if norm_key in seen_addrs:
                is_dup = True
            else:
                seen_addrs.add(norm_key)

        dq = audit_data_quality(prop, market, lookup_tier, is_duplicate=is_dup, enforce_zcta=enforce_zcta)

        r0_eval = max(0.0, float(prop.get("repair_estimate") or 0.0))
        sq = safe_sqft(prop)
        if r0_eval == 0.0 and (REF_YEAR - safe_year_built(prop)) >= 30 and sq > 0:
            r0_eval = ZERO_REHAB_FLOOR_PSF * sq

        mc = mc_simulate_property(prop, market, dq, n_trials=n_mc, seed=seed, levered=levered)

        flip_main = underwrite_flip(prop, market, levered=levered, r0_override=r0_eval)
        flip_cash = underwrite_flip(prop, market, levered=False, r0_override=r0_eval, compute_xirr=False)
        bh_main = underwrite_bh(prop, market, levered=levered, r0_override=r0_eval)
        brrrr_main = underwrite_brrrr(prop, market, levered=levered, r0_override=r0_eval, auto_size_ltv=True)

        gates: Dict[str, Dict[str, Any]] = {}
        scores: Dict[str, Dict[str, Any]] = {}
        gamma = dq["gamma"]

        # Flip Gate & Score
        if flip_main is not None and "flip" not in dq["partial_blocks"]:
            min_prof = max(30_000.0, 0.10 * flip_main["arv"])
            g_list = {
                "nfp_gte_floor": flip_main["nfp"] >= min_prof,
                "margin_gte_10pct": flip_main["margin_arv"] >= 0.10,
                "arv_gt_list": flip_main["arv"] > flip_main["p"],
            }
            gates["flip"] = {"passed": all(g_list.values()), "checks": g_list}
            if mc.get("flip") is not None:
                nfp_p10 = mc["flip"]["nfp_p10"]
                flip_p_clear = mc["flip"]["p_clear_hurdle"]
                flip_p10_margin = mc["flip"]["p10_margin_arv"]
            else:
                fb = underwrite_flip(
                    prop, market, levered=levered, arv_override=0.93 * flip_main["arv"],
                    r0_override=r0_eval, r_total_override=r0_eval * (1.0 + flip_main["c_cont"] + 0.25),
                    hold_delay_days=60, compute_xirr=False,
                )
                nfp_p10 = fb["nfp"] if fb else -1e9
                fb_arv = fb["arv"] if (fb and fb["arv"] > 0) else max(flip_main["arv"], 1.0)
                flip_p10_margin = (nfp_p10 / fb_arv) if fb else -1.0
                # Deterministic hurdle cushion proxy when Monte Carlo is disabled (n_mc == 0)
                flip_p_clear = (
                    float(norm.cdf((flip_main["nfp"] - min_prof) / max(0.08 * flip_main["arv"], 1.0)))
                    if fb else 0.0
                )
            u_margin = linear_utility(flip_main["margin_arv"], 0.10, 0.26)
            u_vel = linear_utility(flip_main["ear_30d"], 0.25, 2.50)
            u_prob = linear_utility(flip_p_clear, 0.10, 0.85)
            s_raw = 0.30 * u_margin + 0.25 * u_vel + 0.45 * u_prob
            scores["flip"] = {
                "s_raw": round(s_raw, 4),
                "s_adj": round(s_raw * gamma, 4),
                "pillars": {"margin": round(u_margin, 2), "ear_30d": round(u_vel, 2), "p_clear": round(u_prob, 2)},
                "p10_metric": round(nfp_p10, 2),
                "p_clear_hurdle": round(flip_p_clear, 6),
                "p10_margin_arv": round(flip_p10_margin, 6),
            }

        # Buy-and-Hold Gate & Score
        if bh_main is not None and "bh" not in dq["partial_blocks"]:
            d_e = bh_main["dscr_econ"] if bh_main["dscr_econ"] is not None else 99.0
            d_l = bh_main["dscr_lender"] if bh_main["dscr_lender"] is not None else 99.0
            g_list = {
                "dscr_econ_gte_100": d_e >= 1.00,
                "dscr_lender_gte_115": d_l >= 1.15,
                "coc_gte_4pct": bh_main["coc"] >= 0.04,
                "noi_positive": bh_main["opex"]["noi_econ"] > 0.0,
            }
            gates["bh"] = {"passed": all(g_list.values()), "checks": g_list}
            if mc.get("bh") is not None:
                dscr_p10 = mc["bh"]["dscr_econ_p10"]
                cf_p10 = mc["bh"]["cf_mo_p10"]
            else:
                fb = underwrite_bh(
                    prop, market, levered=levered, rent_override=0.90 * bh_main["rent_mo"],
                    r0_override=r0_eval, tax_rate_override=market["tax_rate"] * 1.10, compute_irr=False,
                )
                dscr_p10 = (fb["dscr_econ"] if (fb and fb["dscr_econ"] is not None) else 0.0)
                cf_p10 = fb["cf_mo"] if fb else -1e9
            irr5 = bh_main["irr_5yr"] if bh_main["irr_5yr"] is not None else -1.0
            u_coc = linear_utility(bh_main["coc"], 0.04, 0.14)
            u_dscr = linear_utility(dscr_p10, 0.90, 1.35)
            u_irr = linear_utility(irr5, 0.08, 0.22)
            s_raw = 0.35 * u_coc + 0.30 * u_dscr + 0.35 * u_irr
            scores["bh"] = {
                "s_raw": round(s_raw, 4),
                "s_adj": round(s_raw * gamma, 4),
                "pillars": {"coc": round(u_coc, 2), "dscr_p10": round(u_dscr, 2), "irr_5yr": round(u_irr, 2)},
                "p10_metric": round(cf_p10, 2),
            }

        # BRRRR Gate & Score
        if brrrr_main is not None and "brrrr" not in dq["partial_blocks"]:
            d_e = brrrr_main["dscr_econ"] if brrrr_main["dscr_econ"] is not None else 99.0
            d_l = brrrr_main["dscr_lender"] if brrrr_main["dscr_lender"] is not None else 99.0
            uncon_trap = brrrr_main["unconstrained_75"]["status_badge"] == "CASH_OUT_TRAP"
            g_list = {
                "dscr_econ_gte_100": d_e >= 1.00,
                "dscr_lender_gte_120": d_l >= 1.20 or brrrr_main["l_refi"] == 0.0,
                "cap_recov_gte_50pct": brrrr_main["cap_recov_pct"] >= 0.50,
                "not_cash_out_trap": (brrrr_main["status_badge"] != "CASH_OUT_TRAP") and (not uncon_trap),
            }
            gates["brrrr"] = {"passed": all(g_list.values()), "checks": g_list}
            if mc.get("brrrr") is not None:
                dscr_p10 = mc["brrrr"]["dscr_econ_p10"]
                cf_p10 = mc["brrrr"]["cf_mo_p10"]
            else:
                fb = underwrite_brrrr(
                    prop, market, levered=levered, rent_override=0.90 * brrrr_main["rent_mo"],
                    r0_override=r0_eval, auto_size_ltv=True, compute_irr=False,
                )
                dscr_p10 = (fb["dscr_econ"] if (fb and fb["dscr_econ"] is not None) else 0.0)
                cf_p10 = fb["cf_mo"] if fb else -1e9
            irr5 = brrrr_main["irr_5yr"] if brrrr_main["irr_5yr"] is not None else -1.0
            u_cr = linear_utility(brrrr_main["cap_recov_pct"], 0.50, 1.00)
            u_dscr = linear_utility(dscr_p10, 0.90, 1.30)
            u_irr = linear_utility(irr5, 0.10, 0.26)
            s_raw = 0.40 * u_cr + 0.30 * u_dscr + 0.30 * u_irr
            scores["brrrr"] = {
                "s_raw": round(s_raw, 4),
                "s_adj": round(s_raw * gamma, 4),
                "pillars": {"cap_recov": round(u_cr, 2), "dscr_p10": round(u_dscr, 2), "irr_5yr": round(u_irr, 2)},
                "p10_metric": round(cf_p10, 2),
            }

        passing_tracks = [t for t, g in gates.items() if g["passed"]]
        best_track = None
        best_s_adj = None
        if passing_tracks:
            best_track = max(passing_tracks, key=lambda t: (scores[t]["s_adj"], scores[t]["p10_metric"]))
            best_s_adj = scores[best_track]["s_adj"]

        diag_track = max(scores.keys(), key=lambda t: (scores[t]["s_adj"], scores[t]["p10_metric"])) if scores else None
        diag_score = scores[diag_track]["s_adj"] if diag_track else None

        # Decision bucket assignment
        dom = int(prop.get("days_listed") or 0)
        lp = safe_list_price(prop)
        mao_ref = flip_main["mao"] if flip_main else None
        if dq["quarantined"]:
            bucket = "QUARANTINED"
            bucket_prio = 3
        elif passing_tracks:
            bucket = "PASS"
            bucket_prio = 0
        elif dom >= 45 and mao_ref is not None and mao_ref > 0 and lp <= 1.25 * mao_ref:
            bucket = "WATCHLIST"
            bucket_prio = 1
        else:
            bucket = "REJECTED"
            bucket_prio = 2

        conditional_pick = False
        if bucket == "PASS" and best_track is not None:
            if dq["confidence_C"] < 0.75 or scores[best_track]["p10_metric"] < 0.0:
                conditional_pick = True

        be = compute_breakevens(prop, market, r0_eval, levered=levered)

        hoa_used, hoa_imp = effective_hoa_monthly(prop)
        tax_basis_disp = float(prop["arv_estimate"]) if (prop.get("arv_estimate") and prop["arv_estimate"] > 0) else lp
        tax_rate_used = effective_tax_rate(prop, market, tax_basis_disp)

        records.append({
            "prop": prop,
            "market": market,
            "market_lookup_tier": lookup_tier,
            "tax_rate_used": tax_rate_used,
            "hoa_used": hoa_used,
            "hoa_imputed": hoa_imp,
            "dq": dq,
            "mc": mc,
            "flip": flip_main,
            "flip_cash": flip_cash,
            "bh": bh_main,
            "brrrr": brrrr_main,
            "gates": gates,
            "scores": scores,
            "passing_tracks": passing_tracks,
            "best_track": best_track,
            "best_s_adj": best_s_adj,
            "diag_track": diag_track,
            "diag_score": diag_score,
            "bucket": bucket,
            "bucket_prio": bucket_prio,
            "conditional_pick": conditional_pick,
            "breakevens": be,
        })

    # Global deterministic 4-tier multi-metric sort
    def sort_key(r: Dict[str, Any]) -> Tuple:
        pid = str(r["prop"].get("id") or "")
        if r["bucket_prio"] == 0:  # PASS
            t = r["best_track"]
            surplus = r["brrrr"]["surplus"] if (t == "brrrr" and r["brrrr"]) else 0.0
            return (0, -(r["best_s_adj"] or 0.0), -_primary_p10(t, r), -surplus, -_primary_dollar_return(t, r), pid)
        if r["bucket_prio"] == 1:  # WATCHLIST (closest to MAO first)
            req_d = r["flip"]["req_discount_pct"] if (r["flip"] and r["flip"]["req_discount_pct"] is not None) else 9.99
            dom = int(r["prop"].get("days_listed") or 0)
            return (1, req_d, -(r["diag_score"] or 0.0), -dom, pid)
        if r["bucket_prio"] == 2:  # REJECTED
            dt = r["diag_track"]
            return (2, -(r["diag_score"] or 0.0), -_primary_dollar_return(dt, r), -r["dq"]["confidence_C"], pid)
        # QUARANTINED
        return (3, -(r["diag_score"] or 0.0), -r["dq"]["confidence_C"], pid)

    records.sort(key=sort_key)

    # Assign ranks & generate deterministic contrastive explanations
    pass_list = [r for r in records if r["bucket"] == "PASS"]
    runner_up = pass_list[3] if len(pass_list) >= 4 else None
    cutoff_3 = pass_list[2] if len(pass_list) >= 3 else None

    elig_idx = 0
    for overall_idx, r in enumerate(records, start=1):
        r["rank_overall"] = overall_idx
        if r["bucket"] == "PASS":
            elig_idx += 1
            r["eligible_rank"] = elig_idx
            r["is_top_3"] = elig_idx <= 3
            active_track = r["best_track"]
            r["recommended_strategy"] = active_track
            r["final_score"] = r["best_s_adj"]
            r["raw_strategy_score"] = r["scores"][active_track]["s_raw"]
            r["score_breakdown"] = _fmt_breakdown(
                active_track, r["scores"][active_track], r["dq"]["gamma"], r["dq"]["confidence_C"]
            )
            cond_tag = " [CONDITIONAL PICK]" if r["conditional_pick"] else ""
            if elig_idx <= 3:
                if runner_up is not None:
                    gap = r["final_score"] - runner_up["best_s_adj"]
                    r["rank_explanation"] = (
                        f"Top #{elig_idx} ({active_track.upper()}){cond_tag}: "
                        f"beats #4 {runner_up['prop']['id']} by +{gap:.2f} pts"
                    )
                else:
                    r["rank_explanation"] = (
                        f"Top #{elig_idx} ({active_track.upper()}){cond_tag}: "
                        f"clears all Stage-1 gates ({r['final_score']:.2f} pts)"
                    )
            else:
                gap = (cutoff_3["best_s_adj"] - r["final_score"]) if cutoff_3 else 0.0
                r["rank_explanation"] = (
                    f"Pass #{elig_idx} ({active_track.upper()}){cond_tag}: "
                    f"-{gap:.2f} pts behind #3 {cutoff_3['prop']['id'] if cutoff_3 else ''}"
                ).strip()
        else:
            r["eligible_rank"] = None
            r["is_top_3"] = False
            dt = r["diag_track"]
            r["recommended_strategy"] = f"diag:{dt}" if dt else "unavailable"
            r["final_score"] = r["diag_score"]
            r["raw_strategy_score"] = r["scores"][dt]["s_raw"] if (dt and dt in r["scores"]) else None
            r["score_breakdown"] = (
                _fmt_breakdown(dt, r["scores"][dt], r["dq"]["gamma"], r["dq"]["confidence_C"])
                if (dt and dt in r["scores"]) else "No evaluable strategy"
            )
            if r["bucket"] == "WATCHLIST":
                dom = int(r["prop"].get("days_listed") or 0)
                mao = r["flip"]["mao"] if r["flip"] else 0.0
                disc = (r["flip"]["req_discount_pct"] or 0.0) * 100.0 if r["flip"] else 0.0
                r["rank_explanation"] = (
                    f"Watchlist: DOM {dom}d leverage; offer near MAO ${mao:,.0f} ({disc:.1f}% discount needed)"
                )
            elif r["bucket"] == "REJECTED":
                r["rank_explanation"] = f"Failed Stage 1 — {_failed_gates_summary(r)}"
            else:
                reasons = "; ".join(r["dq"]["quarantine_reasons"])
                extra = ""
                if "RENT_OUTLIER_LOW" in r["dq"]["flag_codes"]:
                    fmr = r["dq"]["fmr_benchmark"]
                    extra = f" | Hidden upside: low rent vs ${fmr:,.0f} FMR — fix data & re-run"
                r["rank_explanation"] = f"Quarantined Stage 0 ({reasons}){extra}"

    return records
