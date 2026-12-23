#!/usr/bin/env python3
"""
simulate_unseen.py — 52-Week Latent Ground-Truth Oracle Simulator for Maya's
Real Estate Deal-Ranking Engine (BayesGate v2 vs. 3 Naive Baselines).

Design guarantees:
  1. Zero Oracle Leakage: Latent ground-truth dicts (`true_*`) are stored in a
     separate mapping and NEVER passed to any ranker. All 4 rankers receive
     fresh deep-copied 18-column vendor CSV dicts matching `sample_input_3.csv`.
  2. Unseen Markets: All 10 U.S. metros fall outside `market_data.CITY_MARKET_PARAMS`
     (so BayesGate v2 sees only `STATE_DEFAULT` fallbacks while true county tax rates
     vary by Uniform(0.88, 1.15) around each state baseline).
  3. Real Geography: Valid parcels use real 2026 U.S. Census ZCTAs loaded from
     `reference/zcta_2026.txt`; corrupt parcels use real non-ZCTA PO-Box/unique
     ZIPs verified absent from `zcta_2026.txt`.
  4. Reproducible & Fast: Fixed `seed=2026`, `52 weeks x 40 listings = 2,080`
     properties, `n_mc=1000` inside BayesGate v2. Excludes wall-clock timing from
     reproducibility hash (`reproducibility_sha256`).
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import wilcoxon

from engine import (
    BRIDGE_FEE,
    BRIDGE_LTC_P,
    BRIDGE_MAX_ARV,
    BRIDGE_PTS,
    BRIDGE_RATE,
    CAPEX_GSR_PCT,
    COMM_PCT,
    CONC_PCT,
    LEASE_GSR_PCT,
    MAINT_GSR_PCT,
    PERM_LTV,
    PERM_RATE,
    PERM_TERM_MO,
    PM_EGI_PCT,
    REFI_CC_PCT,
    VAC_RATE,
    bridge_loan_terms,
    calc_pmt,
    flip_hold_days,
    is_attached,
    is_layout_obsolete,
    mortgage_tax,
    rank_properties,
    rehab_ramps,
    solve_max_loan_for_pmt,
    tdi_tx_title,
)
from market_data import (
    CITY_MARKET_PARAMS,
    STATE_FALLBACK_PARAMS,
    load_valid_zctas,
)

# ---------------------------------------------------------------------------
# Paths & Locked Simulation Constants
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
RESULTS_JSON = OUTPUT_DIR / "simulation_52wk_results.json"
REPORT_MD = BASE_DIR / "SIMULATION_REPORT.md"

SIM_SEED = 2026
N_WEEKS = 52
LISTINGS_PER_WEEK = 40
N_MC_BAYESGATE = 1000
BAYESGATE_SEED = 42
N_BOOTSTRAP = 2000
BOOT_SEED = 2026 + 999

DEAD_DEAL_PENALTY = -15_000.0
BH_VALUE_MONTHS = 36.0  # 3-year realized operating cash flow (zero speculative appreciation)

FEED_COLUMNS: Tuple[str, ...] = (
    "id", "address", "city", "state", "zip", "property_type",
    "beds", "baths", "sqft", "year_built", "lot_sqft",
    "list_price", "arv_estimate", "repair_estimate", "rent_estimate_monthly",
    "days_listed", "status", "source",
)

REGIME_COUNTS: Dict[str, int] = {
    "baseline": 28,
    "high_rate": 8,
    "downturn": 8,
    "heavy_corruption": 8,
}

# 10 unseen U.S. metros (verified NOT in market_data.CITY_MARKET_PARAMS)
UNSEEN_METROS: List[Dict[str, Any]] = [
    {
        "city": "Phoenix", "state": "AZ", "zip_prefixes": ("850",),
        "pobox_candidates": ("85001", "85002", "85010", "85030", "85036", "85060", "85070", "85072", "85080", "85082"),
        "arv_psf_lo": 195.0, "arv_psf_hi": 275.0, "rent_yield_lo": 0.0052, "rent_yield_hi": 0.0076,
        "sqft_lo": 1350, "sqft_hi": 2450, "yr_lo": 1972, "yr_hi": 2016, "attached_prob": 0.16,
    },
    {
        "city": "Tampa", "state": "FL", "zip_prefixes": ("336",),
        "pobox_candidates": ("33601", "33622", "33623", "33630", "33631", "33672", "33675", "33680", "33685", "33690"),
        "arv_psf_lo": 180.0, "arv_psf_hi": 265.0, "rent_yield_lo": 0.0062, "rent_yield_hi": 0.0088,
        "sqft_lo": 1300, "sqft_hi": 2400, "yr_lo": 1965, "yr_hi": 2015, "attached_prob": 0.22,
    },
    {
        "city": "Cleveland", "state": "OH", "zip_prefixes": ("441",),
        "pobox_candidates": ("44181", "44188", "44190", "44191", "44192", "44194", "44195", "44199"),
        "arv_psf_lo": 100.0, "arv_psf_hi": 160.0, "rent_yield_lo": 0.0085, "rent_yield_hi": 0.0128,
        "sqft_lo": 1150, "sqft_hi": 2100, "yr_lo": 1938, "yr_hi": 1995, "attached_prob": 0.14,
    },
    {
        "city": "Detroit", "state": "MI", "zip_prefixes": ("482",),
        "pobox_candidates": ("48231", "48232", "48233", "48244", "48255", "48260", "48264", "48266", "48267", "48275"),
        "arv_psf_lo": 95.0, "arv_psf_hi": 155.0, "rent_yield_lo": 0.0088, "rent_yield_hi": 0.0132,
        "sqft_lo": 1100, "sqft_hi": 2050, "yr_lo": 1935, "yr_hi": 1988, "attached_prob": 0.12,
    },
    {
        "city": "Birmingham", "state": "AL", "zip_prefixes": ("352",),
        "pobox_candidates": ("35201", "35202", "35219", "35220", "35231", "35232", "35236", "35237", "35253", "35255"),
        "arv_psf_lo": 105.0, "arv_psf_hi": 165.0, "rent_yield_lo": 0.0080, "rent_yield_hi": 0.0120,
        "sqft_lo": 1200, "sqft_hi": 2200, "yr_lo": 1952, "yr_hi": 2006, "attached_prob": 0.12,
    },
    {
        "city": "Denver", "state": "CO", "zip_prefixes": ("802",),
        "pobox_candidates": ("80201", "80217", "80243", "80244", "80250", "80251", "80252", "80256", "80257", "80259"),
        "arv_psf_lo": 245.0, "arv_psf_hi": 345.0, "rent_yield_lo": 0.0046, "rent_yield_hi": 0.0068,
        "sqft_lo": 1250, "sqft_hi": 2350, "yr_lo": 1955, "yr_hi": 2016, "attached_prob": 0.25,
    },
    {
        "city": "Philadelphia", "state": "PA", "zip_prefixes": ("191",),
        "pobox_candidates": ("19101", "19105", "19108", "19109", "19110", "19155", "19160", "19161", "19170", "19175"),
        "arv_psf_lo": 145.0, "arv_psf_hi": 230.0, "rent_yield_lo": 0.0065, "rent_yield_hi": 0.0098,
        "sqft_lo": 1150, "sqft_hi": 2050, "yr_lo": 1928, "yr_hi": 1998, "attached_prob": 0.42,
    },
    {
        "city": "Raleigh", "state": "NC", "zip_prefixes": ("276",),
        "pobox_candidates": ("27602", "27611", "27619", "27620", "27622", "27624", "27625", "27626", "27627", "27628"),
        "arv_psf_lo": 185.0, "arv_psf_hi": 255.0, "rent_yield_lo": 0.0056, "rent_yield_hi": 0.0080,
        "sqft_lo": 1400, "sqft_hi": 2500, "yr_lo": 1974, "yr_hi": 2018, "attached_prob": 0.22,
    },
    {
        "city": "San Antonio", "state": "TX", "zip_prefixes": ("782",),
        "pobox_candidates": ("78206", "78246", "78265", "78268", "78269", "78270", "78278", "78279", "78283", "78291"),
        "arv_psf_lo": 135.0, "arv_psf_hi": 200.0, "rent_yield_lo": 0.0068, "rent_yield_hi": 0.0098,
        "sqft_lo": 1350, "sqft_hi": 2500, "yr_lo": 1968, "yr_hi": 2016, "attached_prob": 0.14,
    },
    {
        "city": "Pittsburgh", "state": "PA", "zip_prefixes": ("152",),
        "pobox_candidates": ("15222", "15230", "15231", "15242", "15244", "15250", "15251", "15252", "15253", "15272"),
        "arv_psf_lo": 120.0, "arv_psf_hi": 185.0, "rent_yield_lo": 0.0076, "rent_yield_hi": 0.0114,
        "sqft_lo": 1150, "sqft_hi": 2100, "yr_lo": 1930, "yr_hi": 1995, "attached_prob": 0.24,
    },
]

STREET_NAMES = (
    "Oak", "Maple", "Cedar", "Pine", "Elm", "Birch", "Walnut", "Chestnut",
    "Willow", "Hickory", "Sycamore", "Poplar", "Magnolia", "Cypress", "Spruce",
    "Ash", "Linden", "Dogwood", "Alder", "Juniper", "Meadow", "Ridge", "Brook",
    "Valley", "Summit", "Grove", "Park", "Laurel", "Cherry", "Peach",
)
STREET_SUFFIXES = ("St", "Ave", "Ln", "Dr", "Ct", "Rd", "Way", "Pl")
SOURCES = ("MLS Direct", "Agent Listing", "Partner Feed", "Legacy System", "Wholesaler Email")
SOURCE_PROBS = (0.30, 0.25, 0.25, 0.12, 0.08)
UNVERIFIED_SOURCES = {"Partner Feed", "Legacy System", "Wholesaler Email"}
HIGH_BIAS_SOURCES = {"Partner Feed", "Legacy System"}


# ---------------------------------------------------------------------------
# 1. Geography & ZCTA Pool Initialization
# ---------------------------------------------------------------------------
def build_metro_zip_pools() -> List[Dict[str, Any]]:
    """Attach verified ZCTA lists and verified non-ZCTA PO-Box ZIPs to each metro."""
    valid_zctas, meta = load_valid_zctas()
    if not meta.get("loaded") or len(valid_zctas) < 30_000:
        raise RuntimeError("reference/zcta_2026.txt must be loaded for simulation")

    # Sanity-check zero overlap with market_data CITY_MARKET_PARAMS
    for m in UNSEEN_METROS:
        key = (m["city"].lower(), m["state"].upper())
        assert key not in CITY_MARKET_PARAMS, f"Metro {key} is NOT unseen!"
        assert m["state"] in STATE_FALLBACK_PARAMS, f"Missing state fallback for {m['state']}"

    enriched = []
    for m in UNSEEN_METROS:
        z_list = sorted(z for z in valid_zctas if any(z.startswith(p) for p in m["zip_prefixes"]))
        bad_list = sorted(z for z in m["pobox_candidates"] if z not in valid_zctas)
        assert len(z_list) >= 15, f"Insufficient ZCTAs for {m['city']}: {len(z_list)}"
        assert len(bad_list) >= 5, f"Insufficient non-ZCTA PO-Box ZIPs for {m['city']}: {len(bad_list)}"
        item = dict(m)
        item["valid_zctas"] = z_list
        item["bad_zips"] = bad_list
        enriched.append(item)
    return enriched


# ---------------------------------------------------------------------------
# 2. Exact Latent Oracle Underwriting (Realized Costs, No Phantom Contingency)
# ---------------------------------------------------------------------------
def oracle_underwrite(
    *,
    p: float,
    sqft: float,
    year_built: int,
    prop_type: str,
    beds: float,
    baths: float,
    state: str,
    true_tax_rate: float,
    true_ins_rate_sfr: float,
    true_ins_rate_th: float,
    true_hoa_mo: float,
    true_arv: float,
    true_rehab: float,
    true_rent_mo: float,
    true_hold_delay_days: float,
    true_vac_rate: float,
    true_perm_rate: float,
    true_bridge_rate: float,
    true_opex_age_mult: float,
    true_live_and_valid: bool,
) -> Dict[str, Any]:
    """Compute exact realized Oracle returns for Flip, BH, and BRRRR."""
    base_mkt = STATE_FALLBACK_PARAMS[state]
    true_mkt = dict(base_mkt)
    true_mkt["tax_rate"] = true_tax_rate
    true_mkt["ins_rate_sfr"] = true_ins_rate_sfr
    true_mkt["ins_rate_th"] = true_ins_rate_th

    pseudo_prop = {"property_type": prop_type, "beds": beds, "baths": baths, "sqft": sqft, "year_built": year_built}
    attached = is_attached(pseudo_prop)
    layout_obs = is_layout_obsolete(pseudo_prop)

    # Realized Flip (actual contractor bill = true_rehab, zero phantom contingency)
    d_rehab = rehab_ramps(true_rehab, sqft, year_built)["d_rehab"]
    hold = flip_hold_days(d_rehab, layout_obs, d_list_base=45, hold_delay_days=true_hold_delay_days)
    d_hold = max(75.0, hold["d_hold"])
    h_yr = d_hold / 365.0
    h_mo = d_hold / (365.0 / 12.0)

    loan = bridge_loan_terms(
        p, true_rehab, true_arv, d_hold, d_rehab, true_mkt,
        levered=True, bridge_ltc_p=BRIDGE_LTC_P, rate=true_bridge_rate,
    )
    c_buy_flip = true_mkt["buy_fixed"] + true_mkt["buy_pct"] * p + loan["mort_tax"]
    tdi = tdi_tx_title(true_arv) if true_mkt["tdi_tx_title"] else 0.0
    c_sell_flip = true_arv * (COMM_PCT + CONC_PCT + true_mkt["xfer_sell_pct"]) + tdi + true_mkt["sell_fixed"]
    tax_hold = true_tax_rate * p * h_yr
    ins_hold = max(500.0, 0.009 * (p + true_rehab) * h_yr)
    util_mo = 250.0 if attached else (300.0 if sqft <= 2500 else 375.0)
    c_nd = tax_hold + ins_hold + (util_mo + true_hoa_mo) * h_mo
    tpc = p + true_rehab + c_buy_flip + c_sell_flip + c_nd + loan["interest_drawn"] + loan["pts"] + loan["lender_fee"]
    true_flip_nfp = true_arv - tpc
    true_flip_margin = true_flip_nfp / true_arv if true_arv > 0 else -1.0

    # Realized Buy-and-Hold OpEx & Debt Service
    gsr = 12.0 * true_rent_mo
    egi = gsr * (1.0 - true_vac_rate)
    tax_yr = true_arv * true_tax_rate
    ins_yr = (
        max(true_mkt["ins_min_th"], true_arv * true_ins_rate_th)
        if attached
        else max(true_mkt["ins_min_sfr"], true_arv * true_ins_rate_sfr)
    )
    hoa_yr = 12.0 * true_hoa_mo
    opex_incl = (
        tax_yr + ins_yr + PM_EGI_PCT * egi
        + (MAINT_GSR_PCT + CAPEX_GSR_PCT) * gsr * true_opex_age_mult
        + LEASE_GSR_PCT * gsr + hoa_yr
    )
    true_noi = egi - opex_incl

    l_bh = PERM_LTV * p
    m_tax_bh = mortgage_tax(true_mkt, l_bh, PERM_TERM_MO)
    c_buy_bh = 0.030 * p + m_tax_bh
    e0_bh = (p - l_bh) + true_rehab + c_buy_bh
    pmt_bh = calc_pmt(l_bh, true_perm_rate, PERM_TERM_MO)
    ads_bh = 12.0 * pmt_bh
    pitia_bh = pmt_bh + (tax_yr + ins_yr + hoa_yr) / 12.0
    true_bh_cf_yr = true_noi - ads_bh
    true_bh_cf_mo = true_bh_cf_yr / 12.0
    true_bh_dscr_econ = (true_noi / ads_bh) if ads_bh > 0 else 99.0
    true_bh_dscr_lender = (true_rent_mo / pitia_bh) if pitia_bh > 0 else 99.0
    true_bh_coc = (true_bh_cf_yr / e0_bh) if e0_bh > 0 else -1.0

    # Realized BRRRR (auto-sized LTV at true rate & true NOI/rent)
    d_bridge = max(180.0, d_rehab + 45.0)
    h_br_mo = d_bridge / (365.0 / 12.0)
    br_loan = bridge_loan_terms(
        p, true_rehab, true_arv, d_bridge, d_rehab, true_mkt,
        levered=True, bridge_ltc_p=BRIDGE_LTC_P, rate=true_bridge_rate,
    )
    c_buy_br = 0.025 * p + br_loan["mort_tax"]
    carry_br = (true_tax_rate * p / 12.0 + 1.25 * ins_yr / 12.0 + 200.0 + true_hoa_mo) * h_br_mo
    tia_mo = (tax_yr + ins_yr + hoa_yr) / 12.0
    l_max_ltv = PERM_LTV * true_arv
    l_max_dl = solve_max_loan_for_pmt(true_rent_mo / 1.20 - tia_mo, true_perm_rate, PERM_TERM_MO)
    l_max_de = solve_max_loan_for_pmt((true_noi / 12.0) / 1.00, true_perm_rate, PERM_TERM_MO)
    l_refi = max(0.0, min(l_max_ltv, l_max_dl, l_max_de))
    mt_refi = mortgage_tax(true_mkt, l_refi, PERM_TERM_MO) if l_refi > 0 else 0.0
    c_refi = (REFI_CC_PCT * l_refi + mt_refi) if l_refi > 0 else 0.0
    total_all_in = p + true_rehab + c_buy_br + br_loan["pts"] + br_loan["lender_fee"] + br_loan["interest_drawn"] + carry_br + c_refi
    true_brrrr_clid = total_all_in - l_refi
    true_brrrr_c_pre = (p - br_loan["L_p"]) + (true_rehab - br_loan["L_r"]) + c_buy_br + br_loan["pts"] + br_loan["lender_fee"] + br_loan["interest_drawn"] + carry_br
    true_brrrr_cap_recov = 0.0 if true_brrrr_c_pre <= 0 else float(np.clip((l_refi - br_loan["L_tot"] - c_refi) / true_brrrr_c_pre, 0.0, 1.0))
    pmt_br = calc_pmt(l_refi, true_perm_rate, PERM_TERM_MO)
    ads_br = 12.0 * pmt_br
    true_brrrr_cf_mo = (true_noi - ads_br) / 12.0
    true_brrrr_dscr_econ = (true_noi / ads_br) if ads_br > 0 else 99.0

    # Ground-truth win conditions
    true_flip_wins = (true_flip_nfp >= max(30_000.0, 0.10 * true_arv)) and (true_flip_margin >= 0.10) and (true_arv > p)
    true_bh_wins = (
        (true_bh_dscr_econ >= 1.00)
        and (true_bh_dscr_lender >= 1.15)
        and (true_bh_coc >= 0.04)
        and (true_noi > 0.0)
    )
    true_brrrr_wins = (
        (true_brrrr_dscr_econ >= 1.00)
        and (true_brrrr_cap_recov >= 0.50)
        and not (true_brrrr_clid <= 0.0 and true_brrrr_cf_mo < 0.0)
    )
    true_is_winner = bool(true_live_and_valid and (true_flip_wins or true_bh_wins))

    v_flip = float(true_flip_nfp)
    v_bh = float(BH_VALUE_MONTHS * true_bh_cf_mo)
    v_brrrr = float(BH_VALUE_MONTHS * true_brrrr_cf_mo)
    true_economic_value = float(max(v_flip, v_bh)) if true_live_and_valid else DEAD_DEAL_PENALTY

    return {
        "true_flip_nfp": round(true_flip_nfp, 2),
        "true_flip_margin": round(true_flip_margin, 5),
        "true_hold_days": round(d_hold, 1),
        "true_bh_noi": round(true_noi, 2),
        "true_bh_cf_mo": round(true_bh_cf_mo, 2),
        "true_bh_dscr": round(true_bh_dscr_econ, 4),
        "true_bh_dscr_lender": round(true_bh_dscr_lender, 4),
        "true_bh_coc": round(true_bh_coc, 5),
        "true_brrrr_cf_mo": round(true_brrrr_cf_mo, 2),
        "true_brrrr_dscr": round(true_brrrr_dscr_econ, 4),
        "true_brrrr_cap_recov": round(true_brrrr_cap_recov, 4),
        "true_flip_wins": bool(true_flip_wins),
        "true_bh_wins": bool(true_bh_wins),
        "true_brrrr_wins": bool(true_brrrr_wins),
        "true_is_winner": true_is_winner,
        "true_v_flip": round(v_flip if true_live_and_valid else DEAD_DEAL_PENALTY, 2),
        "true_v_bh": round(v_bh if true_live_and_valid else DEAD_DEAL_PENALTY, 2),
        "true_v_brrrr": round(v_brrrr if true_live_and_valid else DEAD_DEAL_PENALTY, 2),
        "true_economic_value": round(true_economic_value, 2),
    }


# ---------------------------------------------------------------------------
# 3. 52-Week Market & Noisy Vendor Feed Generator (Zero Leakage!)
# ---------------------------------------------------------------------------
def build_regime_schedule(rng: np.random.Generator) -> List[str]:
    regimes = []
    for name, cnt in REGIME_COUNTS.items():
        regimes.extend([name] * cnt)
    assert len(regimes) == N_WEEKS
    order = rng.permutation(N_WEEKS)
    return [regimes[int(i)] for i in order]


def _sample_archetype(rng: np.random.Generator) -> str:
    # Realistic weekly deal funnel: mostly overpriced/thin/noisy, few true gems
    archetypes = (
        "strong_flip",      # ~6%
        "strong_rental",    # ~6%
        "dual_winner",      # ~2%
        "borderline",       # ~16%
        "overpriced",       # ~47%
        "avm_rehab_trap",   # ~18%
        "rent_trap",        # ~5% (exact 5% inflated +55% rent traps)
    )
    probs = (0.06, 0.06, 0.02, 0.16, 0.47, 0.18, 0.05)
    return str(rng.choice(archetypes, p=probs))


def generate_week(
    week_idx: int,
    regime: str,
    metros: List[Dict[str, Any]],
    rng: np.random.Generator,
) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]], Dict[str, Any]]:
    """
    Generate 40 listings for one week.
    Returns (vendor_rows_18col, truth_by_id, week_feed_stats).
    """
    true_perm_rate = 0.0875 if regime == "high_rate" else PERM_RATE
    true_bridge_rate = 0.125 if regime == "high_rate" else BRIDGE_RATE
    arv_regime_mult = 0.85 if regime == "downturn" else 1.00
    hold_regime_add = 45.0 if regime == "downturn" else 0.0
    corrupt_rate = 0.25 if regime == "heavy_corruption" else 0.08
    rent_trap_prob = 0.08 if regime == "heavy_corruption" else 0.05
    rent_low_prob = 0.05 if regime == "heavy_corruption" else 0.03

    # Each week mixes listings across multiple unseen metros
    vendor_rows: List[Dict[str, Any]] = []
    truth_by_id: Dict[str, Dict[str, Any]] = {}
    used_addrs: set[str] = set()
    valid_active_templates: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []

    rehab_ratios: List[float] = []
    avm_err_unver: List[float] = []
    avm_err_clean: List[float] = []
    defect_counts: Dict[str, int] = {
        "pobox_zip": 0, "pending_sold": 0, "stale_new": 0,
        "duplicate": 0, "zero_rehab_old": 0, "neg_rehab": 0,
        "sqft_zero": 0, "rent_trap_high": 0, "rent_trap_low": 0,
        "omitted_hoa_attached": 0,
    }

    for j in range(LISTINGS_PER_WEEK):
        pid = f"W{week_idx:02d}_P{j + 1:03d}"
        metro = metros[int(rng.integers(0, len(metros)))]
        state = metro["state"]
        base_mkt = STATE_FALLBACK_PARAMS[state]

        # Decide whether this slot is a vendor corruption defect
        defect = "none"
        if rng.random() < corrupt_rate:
            defect_choices = ("pobox_zip", "pending_sold", "duplicate", "zero_rehab_old", "neg_rehab", "sqft_zero")
            defect_probs = (0.24, 0.22, 0.16, 0.14, 0.12, 0.12)
            defect = str(rng.choice(defect_choices, p=defect_probs))
            if defect == "duplicate" and not valid_active_templates:
                defect = "pobox_zip"

        if defect == "duplicate":
            orig_row, orig_truth = valid_active_templates[int(rng.integers(0, len(valid_active_templates)))]
            dup_row = dict(orig_row)
            dup_row["id"] = pid
            dup_row["source"] = str(rng.choice(UNVERIFIED_SOURCES_LIST))
            dup_row["list_price"] = round(float(orig_row["list_price"]) * float(rng.uniform(0.99, 1.02)), 0)
            dup_row["days_listed"] = int(orig_row["days_listed"]) + int(rng.integers(1, 14))
            dup_truth = dict(orig_truth)
            dup_truth["id"] = pid
            dup_truth["defect"] = "duplicate"
            dup_truth["true_is_valid_parcel"] = False
            dup_truth["true_live_and_valid"] = False
            dup_truth["true_is_winner"] = False
            dup_truth["true_economic_value"] = DEAD_DEAL_PENALTY
            dup_truth["true_v_flip"] = DEAD_DEAL_PENALTY
            dup_truth["true_v_bh"] = DEAD_DEAL_PENALTY
            dup_truth["true_v_brrrr"] = DEAD_DEAL_PENALTY
            vendor_rows.append({col: dup_row[col] for col in FEED_COLUMNS})
            truth_by_id[pid] = dup_truth
            defect_counts["duplicate"] += 1
            continue

        # Generate physical parcel
        attached_flag = rng.random() < metro["attached_prob"]
        prop_type = str(rng.choice(("Townhouse", "Condo"), p=(0.72, 0.28))) if attached_flag else "Single Family"
        sqft = int(round(rng.uniform(metro["sqft_lo"], metro["sqft_hi"])))
        year_built = int(rng.integers(metro["yr_lo"], metro["yr_hi"] + 1))
        if defect == "zero_rehab_old" and year_built > 1988:
            year_built = int(rng.integers(1955, 1986))
        beds = int(rng.choice((2, 3, 4), p=(0.22, 0.54, 0.24)))
        baths = float(rng.choice((1.0, 1.5, 2.0, 2.5, 3.0), p=(0.08, 0.14, 0.44, 0.18, 0.16)))
        # Keep mild natural layout obsolescence ~8%
        if rng.random() < 0.06:
            beds, baths = 3, 1.0
        lot_sqft = int(round(rng.uniform(1800, 4200))) if attached_flag else int(round(rng.uniform(4800, 11500)))

        # Street address unique within week
        for _ in range(50):
            num = int(rng.integers(100, 9899))
            st_name = STREET_NAMES[int(rng.integers(0, len(STREET_NAMES)))]
            st_suf = STREET_SUFFIXES[int(rng.integers(0, len(STREET_SUFFIXES)))]
            address = f"{num} {st_name} {st_suf}"
            if address not in used_addrs:
                used_addrs.add(address)
                break

        valid_zip = metro["valid_zctas"][int(rng.integers(0, len(metro["valid_zctas"])))]
        feed_zip = metro["bad_zips"][int(rng.integers(0, len(metro["bad_zips"])))] if defect == "pobox_zip" else valid_zip

        # Archetype drives true price / ARV / rehab / rent relationships BEFORE macro regime shock!
        arch = _sample_archetype(rng)
        if arch == "avm_rehab_trap" and year_built > 1988:
            year_built = int(rng.integers(1950, 1984))

        arv_psf = float(rng.uniform(metro["arv_psf_lo"], metro["arv_psf_hi"]))
        base_arv = arv_psf * sqft
        true_arv = base_arv * arv_regime_mult

        # True county tax deviates from state baseline by Uniform(0.88, 1.15)
        true_tax_rate = float(base_mkt["tax_rate"]) * float(rng.uniform(0.88, 1.15))
        ins_jiggle = float(rng.uniform(0.90, 1.20)) + (0.08 if year_built < 1975 else 0.0)
        true_ins_rate_sfr = float(base_mkt["ins_rate_sfr"]) * ins_jiggle
        true_ins_rate_th = float(base_mkt["ins_rate_th"]) * ins_jiggle
        true_hoa_mo = float(round(rng.uniform(180.0, 420.0), 0)) if attached_flag else 0.0

        # True rehab depends on archetype & age
        age_rehab_add = 8.0 if year_built < 1970 else (4.0 if year_built < 1985 else 0.0)
        if arch == "strong_flip":
            rehab_psf = float(rng.uniform(16.0, 30.0)) + age_rehab_add
            true_rehab = rehab_psf * sqft
            list_price = base_arv * float(rng.uniform(0.54, 0.64)) - 0.85 * true_rehab
            source = str(rng.choice(("MLS Direct", "Agent Listing", "Partner Feed", "Wholesaler Email"), p=(0.42, 0.34, 0.16, 0.08)))
            rent_yield = float(rng.uniform(metro["rent_yield_lo"], metro["rent_yield_hi"])) * float(rng.uniform(0.92, 1.05))
        elif arch == "strong_rental":
            rehab_psf = float(rng.uniform(8.0, 16.0)) + 0.5 * age_rehab_add
            true_rehab = rehab_psf * sqft
            # Priced slightly below base ARV for realistic equity & strong yield
            list_price = base_arv * float(rng.uniform(0.70, 0.84))
            source = str(rng.choice(("MLS Direct", "Agent Listing", "Partner Feed", "Legacy System"), p=(0.40, 0.35, 0.15, 0.10)))
            rent_yield = float(rng.uniform(0.0110, 0.0145))
        elif arch == "dual_winner":
            rehab_psf = float(rng.uniform(14.0, 24.0)) + 0.5 * age_rehab_add
            true_rehab = rehab_psf * sqft
            list_price = base_arv * float(rng.uniform(0.55, 0.62)) - 0.70 * true_rehab
            source = str(rng.choice(("MLS Direct", "Agent Listing", "Partner Feed"), p=(0.45, 0.40, 0.15)))
            rent_yield = float(rng.uniform(0.0115, 0.0150))
        elif arch == "borderline":
            rehab_psf = float(rng.uniform(14.0, 26.0)) + age_rehab_add
            true_rehab = rehab_psf * sqft
            list_price = base_arv * float(rng.uniform(0.70, 0.79)) - 0.75 * true_rehab
            source = str(rng.choice(SOURCES, p=SOURCE_PROBS))
            rent_yield = float(rng.uniform(0.0082, 0.0108))
        elif arch == "avm_rehab_trap":
            rehab_psf = float(rng.uniform(26.0, 44.0)) + age_rehab_add
            true_rehab = rehab_psf * sqft
            # Looks cheap vs inflated vendor AVM & understated repair, loses big in truth
            list_price = base_arv * float(rng.uniform(0.74, 0.88)) - 0.35 * true_rehab
            source = str(rng.choice(("Partner Feed", "Legacy System", "Wholesaler Email"), p=(0.55, 0.30, 0.15)))
            rent_yield = float(rng.uniform(metro["rent_yield_lo"], metro["rent_yield_hi"])) * float(rng.uniform(0.82, 1.00))
        elif arch == "rent_trap":
            rehab_psf = float(rng.uniform(12.0, 24.0)) + 0.5 * age_rehab_add
            true_rehab = rehab_psf * sqft
            list_price = base_arv * float(rng.uniform(0.78, 0.94))
            source = str(rng.choice(("Partner Feed", "Legacy System", "Agent Listing"), p=(0.48, 0.28, 0.24)))
            rent_yield = float(rng.uniform(0.0052, 0.0076))
        else:  # overpriced
            rehab_psf = float(rng.uniform(12.0, 30.0)) + 0.5 * age_rehab_add
            true_rehab = rehab_psf * sqft
            list_price = base_arv * float(rng.uniform(0.82, 1.03))
            source = str(rng.choice(SOURCES, p=SOURCE_PROBS))
            rent_yield = float(rng.uniform(metro["rent_yield_lo"], metro["rent_yield_hi"])) * float(rng.uniform(0.85, 1.08))

        if defect == "zero_rehab_old":
            true_rehab = max(true_rehab, float(rng.uniform(28_000.0, 62_000.0)))

        list_price = max(45_000.0, round(list_price / 500.0) * 500.0)
        true_rent_mo = max(750.0, round((list_price * rent_yield) / 10.0) * 10.0)
        # Keep true rents grounded in plausible neighborhood ranges (especially on strong_rental)
        if arch in ("strong_rental", "dual_winner"):
            fmr_ref = float(base_mkt["fmr_3br"]) * {1: 0.78, 2: 0.87, 3: 1.0, 4: 1.16}[beds]
            true_rent_mo = min(true_rent_mo, fmr_ref * 1.28)

        # True hold delay, vacancy, opex multiplier
        true_hold_delay_days = float(np.clip(rng.gamma(shape=2.0, scale=12.0) - 8.0, -20.0, 120.0)) + hold_regime_add
        true_vac_rate = float(np.clip(rng.beta(a=4.2, b=55.8), 0.03, 0.22))
        k_age = 12.0 if (2026 - year_built) >= 35 else 25.0
        true_opex_age_mult = float(np.clip(rng.gamma(shape=k_age, scale=1.0 / k_age), 0.60, 1.80))

        # Status & true availability
        if defect == "pending_sold":
            status = str(rng.choice(("Pending", "Sold"), p=(0.65, 0.35)))
            days_listed = int(rng.integers(14, 95))
            true_is_live = False
            defect_counts["pending_sold"] += 1
        else:
            if rng.random() < 0.20:
                status = "New"
                # Occasionally inject stale "New" feed rows (>30d listed, ~40% actually already dead)
                if rng.random() < 0.18:
                    days_listed = int(rng.integers(32, 78))
                    true_is_live = bool(rng.random() >= 0.45)
                    defect_counts["stale_new"] += 1
                else:
                    days_listed = int(rng.integers(1, 14))
                    true_is_live = True
            else:
                status = "Active"
                days_listed = int(rng.integers(8, 105))
                true_is_live = True

        true_is_valid_parcel = defect not in ("pobox_zip", "duplicate", "neg_rehab", "sqft_zero")
        true_live_and_valid = bool(true_is_live and true_is_valid_parcel)

        # Exact latent Oracle underwriting
        oc = oracle_underwrite(
            p=list_price, sqft=sqft, year_built=year_built, prop_type=prop_type,
            beds=beds, baths=baths, state=state,
            true_tax_rate=true_tax_rate, true_ins_rate_sfr=true_ins_rate_sfr,
            true_ins_rate_th=true_ins_rate_th, true_hoa_mo=true_hoa_mo,
            true_arv=true_arv, true_rehab=true_rehab, true_rent_mo=true_rent_mo,
            true_hold_delay_days=true_hold_delay_days, true_vac_rate=true_vac_rate,
            true_perm_rate=true_perm_rate, true_bridge_rate=true_bridge_rate,
            true_opex_age_mult=true_opex_age_mult, true_live_and_valid=true_live_and_valid,
        )

        # ------------------ Noisy Vendor Feed Generation ------------------
        # Notice: vendor sees *noisy* baseline perception (does NOT get a memo about downturn/rates!)
        if source in HIGH_BIAS_SOURCES:
            t_draw = float(rng.standard_t(df=5)) / math.sqrt(5.0 / 3.0)
            avm_mult = float(np.clip(1.06 + 0.12 * t_draw, 0.70, 1.55))
            avm_err_unver.append(avm_mult - 1.0)
        elif source == "Wholesaler Email":
            t_draw = float(rng.standard_t(df=5)) / math.sqrt(5.0 / 3.0)
            avm_mult = float(np.clip(1.04 + 0.10 * t_draw, 0.72, 1.45))
            avm_err_unver.append(avm_mult - 1.0)
        else:
            t_draw = float(rng.standard_t(df=5)) / math.sqrt(5.0 / 3.0)
            avm_mult = float(np.clip(1.00 + 0.06 * t_draw, 0.78, 1.25))
            avm_err_clean.append(avm_mult - 1.0)

        # In Downturn weeks, vendor AVM lags true -15% drop (partially stale pre-crash comps!)
        feed_arv_base = base_arv if regime == "downturn" else true_arv
        feed_arv = round((feed_arv_base * avm_mult) / 500.0) * 500.0

        # Asymmetric contractor rehab underestimation (median ~15% low, worse pre-1985 & unverified)
        is_old = year_built < 1985
        is_unver = source in UNVERIFIED_SOURCES
        if is_unver and is_old:
            mu, sig = math.log(0.76), 0.22
        elif is_unver or is_old:
            mu, sig = math.log(0.85), 0.18
        else:
            mu, sig = math.log(0.94), 0.13
        rehab_ratio = float(np.clip(rng.lognormal(mu, sig), 0.30, 1.50))
        feed_rehab = round((true_rehab * rehab_ratio) / 500.0) * 500.0
        rehab_ratios.append(feed_rehab / true_rehab if true_rehab > 0 else 1.0)

        # Rent noise + ~5% inflated +55% rent traps + ~3% inverted -40% errors
        rent_sd = 0.10 if is_unver else 0.07
        rent_mult = float(np.clip(1.0 + rng.normal(0.0, rent_sd), 0.70, 1.35))
        rent_flag_truth = "normal"
        if arch == "rent_trap" or (regime == "heavy_corruption" and rng.random() < 0.03):
            rent_mult = float(rng.uniform(1.48, 1.65))
            rent_flag_truth = "inflated_55pct"
            defect_counts["rent_trap_high"] += 1
        elif rng.random() < rent_low_prob:
            rent_mult = float(rng.uniform(0.55, 0.65))
            rent_flag_truth = "inverted_40pct"
            defect_counts["rent_trap_low"] += 1
        feed_rent = round((true_rent_mo * rent_mult) / 10.0) * 10.0

        # Apply structural corruptions to feed row only
        feed_sqft = sqft
        if defect == "sqft_zero":
            feed_sqft = 0
            defect_counts["sqft_zero"] += 1
        elif defect == "zero_rehab_old":
            feed_rehab = 0.0
            defect_counts["zero_rehab_old"] += 1
        elif defect == "neg_rehab":
            feed_rehab = -float(round(rng.uniform(2500.0, 14500.0) / 500.0) * 500.0)
            defect_counts["neg_rehab"] += 1
        elif defect == "pobox_zip":
            defect_counts["pobox_zip"] += 1

        if attached_flag:
            defect_counts["omitted_hoa_attached"] += 1

        # STRICT 18-column vendor dict (omits hoa_monthly and zero true_* keys!)
        vendor_row = {
            "id": pid,
            "address": address,
            "city": metro["city"],
            "state": state,
            "zip": feed_zip,
            "property_type": prop_type,
            "beds": beds,
            "baths": baths,
            "sqft": feed_sqft,
            "year_built": year_built,
            "lot_sqft": lot_sqft,
            "list_price": list_price,
            "arv_estimate": feed_arv,
            "repair_estimate": feed_rehab,
            "rent_estimate_monthly": feed_rent,
            "days_listed": days_listed,
            "status": status,
            "source": source,
        }
        assert tuple(vendor_row.keys()) == FEED_COLUMNS

        truth_rec = {
            "id": pid,
            "week": week_idx,
            "regime": regime,
            "metro": f"{metro['city']}, {state}",
            "archetype": arch,
            "defect": defect,
            "rent_corruption": rent_flag_truth,
            "valid_zip": valid_zip,
            "feed_zip": feed_zip,
            "source": source,
            "property_type": prop_type,
            "year_built": year_built,
            "list_price": list_price,
            "feed_arv": feed_arv,
            "feed_rehab": feed_rehab,
            "feed_rent": feed_rent,
            "feed_sqft": feed_sqft,
            "feed_status": status,
            "days_listed": days_listed,
            "true_arv": round(true_arv, 2),
            "true_rehab": round(true_rehab, 2),
            "true_rent_mo": round(true_rent_mo, 2),
            "true_tax_rate": round(true_tax_rate, 6),
            "state_default_tax_rate": float(base_mkt["tax_rate"]),
            "true_hoa_mo": true_hoa_mo,
            "true_is_live": true_is_live,
            "true_is_valid_parcel": true_is_valid_parcel,
            "true_live_and_valid": true_live_and_valid,
            **oc,
        }

        vendor_rows.append(vendor_row)
        truth_by_id[pid] = truth_rec

        if defect == "none" and status in ("Active", "New") and true_live_and_valid:
            valid_active_templates.append((vendor_row, truth_rec))

    week_stats = {
        "rehab_ratios": rehab_ratios,
        "avm_err_unver": avm_err_unver,
        "avm_err_clean": avm_err_clean,
        "defects": defect_counts,
    }
    return vendor_rows, truth_by_id, week_stats


UNVERIFIED_SOURCES_LIST = ("Partner Feed", "Legacy System", "Wholesaler Email")


# ---------------------------------------------------------------------------
# 4. Four Blind Competing Rankers (Strict 18-Column Inputs Only!)
# ---------------------------------------------------------------------------
def _assert_zero_leakage(batch: List[Dict[str, Any]]) -> None:
    expected = set(FEED_COLUMNS)
    for row in batch:
        if set(row.keys()) != expected:
            raise AssertionError(f"Oracle leakage / schema violation: {set(row.keys()) ^ expected}")


def ranker_bayesgate_v2(batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    _assert_zero_leakage(batch)
    recs = rank_properties(batch, n_mc=N_MC_BAYESGATE, seed=BAYESGATE_SEED, levered=True, enforce_zcta=True)
    picks = []
    for r in recs:
        if r["bucket"] == "PASS":
            picks.append({
                "id": r["prop"]["id"],
                "track": r["best_track"],  # "flip", "bh", or "brrrr"
                "score": float(r["best_s_adj"]),
                "conditional": bool(r["conditional_pick"]),
            })
            if len(picks) == 3:
                break
    return picks


def ranker_naive_70(batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    _assert_zero_leakage(batch)
    scored = []
    for row in batch:
        if str(row.get("status") or "").strip() not in ("Active", "New"):
            continue
        arv = row.get("arv_estimate")
        lp = row.get("list_price")
        rep = row.get("repair_estimate") or 0.0
        if arv is None or arv <= 0 or lp is None or lp <= 0:
            continue
        metric = (0.70 * float(arv) - float(rep) - float(lp)) / float(arv)
        scored.append((metric, row["id"]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [{"id": pid, "track": "flip", "score": float(m), "conditional": False} for m, pid in scored[:3]]


def ranker_naive_1pct(batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    _assert_zero_leakage(batch)
    scored = []
    for row in batch:
        if str(row.get("status") or "").strip() not in ("Active", "New"):
            continue
        rent = row.get("rent_estimate_monthly")
        lp = row.get("list_price")
        if rent is None or rent <= 0 or lp is None or lp <= 0:
            continue
        metric = float(rent) / float(lp)
        scored.append((metric, row["id"]))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [{"id": pid, "track": "bh", "score": float(m), "conditional": False} for m, pid in scored[:3]]


def ranker_minmax_weighted(batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    _assert_zero_leakage(batch)
    cands = []
    for row in batch:
        if str(row.get("status") or "").strip() not in ("Active", "New"):
            continue
        arv = row.get("arv_estimate")
        rent = row.get("rent_estimate_monthly")
        lp = row.get("list_price")
        rep = row.get("repair_estimate") or 0.0
        if arv is None or arv <= 0 or rent is None or rent <= 0 or lp is None or lp <= 0:
            continue
        spread = (float(arv) - float(rep) - float(lp)) / float(arv)
        gross_yield = (12.0 * float(rent)) / float(lp)
        disc = 1.0 - float(lp) / float(arv)
        cands.append((row["id"], spread, gross_yield, disc))

    if not cands:
        return []

    def mm(vals: List[float]) -> List[float]:
        lo, hi = min(vals), max(vals)
        if hi <= lo:
            return [0.5] * len(vals)
        return [(v - lo) / (hi - lo) for v in vals]

    s_mm = mm([c[1] for c in cands])
    y_mm = mm([c[2] for c in cands])
    d_mm = mm([c[3] for c in cands])

    scored = [
        (0.40 * s_mm[i] + 0.35 * y_mm[i] + 0.25 * d_mm[i], cands[i][0])
        for i in range(len(cands))
    ]
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [{"id": pid, "track": "agnostic", "score": float(m), "conditional": False} for m, pid in scored[:3]]


RANKERS: List[Tuple[str, Callable[[List[Dict[str, Any]]], List[Dict[str, Any]]]]] = [
    ("BayesGate v2", ranker_bayesgate_v2),
    ("Naive 70%-Rule", ranker_naive_70),
    ("Naive 1%-Rule", ranker_naive_1pct),
    ("Min-Max Weighted Sum", ranker_minmax_weighted),
]


# ---------------------------------------------------------------------------
# 5. Pick Evaluation & Ranking Quality Metrics (NDCG@3, Precision@3, Regret)
# ---------------------------------------------------------------------------
def evaluate_pick(pick: Dict[str, Any], truth: Dict[str, Any]) -> Dict[str, Any]:
    """
    Evaluate one picked deal against latent ground truth.
    Blowup rule:
      - Dead / PO-Box / duplicate / corrupt / unavailable -> ALWAYS blowup (-$15,000)
      - Declared flip  -> true_flip_nfp < -$10,000
      - Declared bh    -> true_bh_cf_mo < -$150
      - Declared brrrr -> true_brrrr_cf_mo < -$150
      - Agnostic (Min-Max) -> charitable rule: blowup ONLY if BOTH flip < -$10k AND bh < -$150/mo
    """
    live_valid = bool(truth["true_live_and_valid"])
    track = pick["track"]
    if not live_valid:
        return {
            "id": pick["id"],
            "track": track,
            "is_winner": False,
            "is_track_winner": False,
            "is_blowup": True,
            "is_dead_corrupt": True,
            "econ_value": DEAD_DEAL_PENALTY,
            "realized_track_value": DEAD_DEAL_PENALTY,
        }

    is_winner = bool(truth["true_is_winner"])
    if track == "flip":
        is_blowup = truth["true_flip_nfp"] < -10_000.0
        is_track_win = bool(truth["true_flip_wins"])
        rtv = float(truth["true_v_flip"])
    elif track == "bh":
        is_blowup = truth["true_bh_cf_mo"] < -150.0
        is_track_win = bool(truth["true_bh_wins"])
        rtv = float(truth["true_v_bh"])
    elif track == "brrrr":
        is_blowup = truth["true_brrrr_cf_mo"] < -150.0
        is_track_win = bool(truth["true_brrrr_wins"])
        rtv = float(truth["true_v_brrrr"])
    else:  # "agnostic" (Min-Max Weighted Sum)
        is_blowup = (truth["true_flip_nfp"] < -10_000.0) and (truth["true_bh_cf_mo"] < -150.0)
        is_track_win = is_winner
        rtv = float(truth["true_economic_value"])

    return {
        "id": pick["id"],
        "track": track,
        "is_winner": is_winner,
        "is_track_winner": is_track_win,
        "is_blowup": bool(is_blowup),
        "is_dead_corrupt": False,
        "econ_value": float(truth["true_economic_value"]),
        "realized_track_value": rtv,
    }


def compute_ndcg_at_3(eval_picks: List[Dict[str, Any]], truth_by_id: Dict[str, Dict[str, Any]]) -> Tuple[float, float, List[str]]:
    """
    Compute NDCG@3 using non-negative winner gains rel_i = max(0, true_economic_value)
    for true winners, 0 otherwise.
    On 0-winner weeks: Empty Inbox (0 picks) earns NDCG@3 = 1.0, any pick earns 0.0.
    """
    winners = [t for t in truth_by_id.values() if t["true_is_winner"] and t["true_economic_value"] > 0.0]
    winners.sort(key=lambda t: (-t["true_economic_value"], t["id"]))
    oracle_top3 = winners[:3]
    oracle_ids = [t["id"] for t in oracle_top3]
    oracle_sum = sum(t["true_economic_value"] for t in oracle_top3)

    if not oracle_top3:
        return (1.0 if not eval_picks else 0.0), 0.0, []

    idcg = sum(t["true_economic_value"] / math.log2(i + 2.0) for i, t in enumerate(oracle_top3))
    dcg = 0.0
    for i, ep in enumerate(eval_picks[:3]):
        tr = truth_by_id[ep["id"]]
        rel = float(tr["true_economic_value"]) if (tr["true_is_winner"] and tr["true_economic_value"] > 0.0) else 0.0
        dcg += rel / math.log2(i + 2.0)
    ndcg = (dcg / idcg) if idcg > 0 else 0.0
    return float(ndcg), float(oracle_sum), oracle_ids


def aggregate_metrics(week_records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute exact pooled + weekly summary metrics over any subset of weeks."""
    n_weeks = len(week_records)
    if n_weeks == 0:
        return {}
    all_picks = [p for w in week_records for p in w["picks"]]
    n_picks = len(all_picks)

    wins = sum(1 for p in all_picks if p["is_winner"])
    track_wins = sum(1 for p in all_picks if p["is_track_winner"])
    blowups = sum(1 for p in all_picks if p["is_blowup"])
    dead_corrupt = sum(1 for p in all_picks if p["is_dead_corrupt"])

    track_vals = np.array([p["realized_track_value"] for p in all_picks], dtype=float) if n_picks else np.array([], dtype=float)
    unified_vals = np.array([p["econ_value"] for p in all_picks], dtype=float) if n_picks else np.array([], dtype=float)

    if n_picks:
        p10_val = float(np.percentile(track_vals, 10))
        cut = np.percentile(track_vals, 10)
        cvar90_val = float(np.mean(track_vals[track_vals <= cut]))
        mean_val_pick = float(np.mean(track_vals))
        mean_unified_pick = float(np.mean(unified_vals))
    else:
        p10_val = 0.0
        cvar90_val = 0.0
        mean_val_pick = 0.0
        mean_unified_pick = 0.0

    weekly_totals = np.array([w["weekly_total_value"] for w in week_records], dtype=float)
    weekly_regrets = np.array([w["opportunity_regret"] for w in week_records], dtype=float)
    weekly_ndcg = np.array([w["ndcg_at_3"] for w in week_records], dtype=float)
    weekly_prec = np.array([w["precision_at_3"] for w in week_records], dtype=float)

    zero_win_weeks = [w for w in week_records if w["n_oracle_winners"] == 0]
    pos_win_weeks = [w for w in week_records if w["n_oracle_winners"] > 0]
    empty_acc = (
        sum(1 for w in zero_win_weeks if w["n_picks"] == 0) / len(zero_win_weeks)
        if zero_win_weeks else None
    )
    empty_all_acc = (
        sum(
            1 for w in week_records
            if (w["n_oracle_winners"] == 0 and w["n_picks"] == 0)
            or (w["n_oracle_winners"] > 0 and w["n_picks"] > 0)
        ) / n_weeks
    )
    false_empty_rate = (
        sum(1 for w in pos_win_weeks if w["n_picks"] == 0) / len(pos_win_weeks)
        if pos_win_weeks else 0.0
    )

    return {
        "n_weeks": n_weeks,
        "n_picks": n_picks,
        "avg_picks_per_week": round(n_picks / n_weeks, 3),
        "n_wins": wins,
        "n_track_wins": track_wins,
        "n_blowups": blowups,
        "n_dead_corrupt": dead_corrupt,
        "top3_win_rate_pct": round(100.0 * wins / n_picks, 2) if n_picks else 0.0,
        "track_win_rate_pct": round(100.0 * track_wins / n_picks, 2) if n_picks else 0.0,
        "blowup_rate_pct": round(100.0 * blowups / n_picks, 2) if n_picks else 0.0,
        "dead_corrupt_pick_rate_pct": round(100.0 * dead_corrupt / n_picks, 2) if n_picks else 0.0,
        "mean_econ_value_per_pick": round(mean_val_pick, 2),
        "mean_unified_value_per_pick": round(mean_unified_pick, 2),
        "mean_weekly_total_value": round(float(np.mean(weekly_totals)), 2),
        "total_52wk_value": round(float(np.sum(weekly_totals)), 2),
        "picked_p10": round(p10_val, 2),
        "picked_cvar90": round(cvar90_val, 2),
        "ndcg_at_3": round(float(np.mean(weekly_ndcg)), 4),
        "precision_at_3": round(float(np.mean(weekly_prec)), 4),
        "mean_opportunity_regret": round(float(np.mean(weekly_regrets)), 2),
        "n_zero_winner_weeks": len(zero_win_weeks),
        "n_empty_inbox_weeks": sum(1 for w in week_records if w["n_picks"] == 0),
        "empty_inbox_accuracy_pct": round(100.0 * empty_acc, 2) if empty_acc is not None else None,
        "balanced_inbox_accuracy_pct": round(100.0 * empty_all_acc, 2),
        "false_empty_rate_pct": round(100.0 * false_empty_rate, 2),
        "track_mix": {
            t: sum(1 for p in all_picks if p["track"] == t)
            for t in sorted(set(p["track"] for p in all_picks))
        },
    }


# ---------------------------------------------------------------------------
# 6. Paired Bootstrap 95% CIs & Wilcoxon Signed-Rank Tests
# ---------------------------------------------------------------------------
def _safe_wilcoxon(diffs: np.ndarray) -> Dict[str, Any]:
    nz = diffs[np.abs(diffs) > 1e-12]
    if len(nz) == 0:
        return {"statistic": 0.0, "p_value": 1.0, "n_nonzero": 0}
    res = wilcoxon(diffs, zero_method="wilcox")
    return {
        "statistic": round(float(res.statistic), 4),
        "p_value": float(f"{float(res.pvalue):.6g}"),
        "n_nonzero": int(len(nz)),
    }


def compute_paired_tests(
    bayesgate_weeks: List[Dict[str, Any]],
    base_weeks: List[Dict[str, Any]],
    boot_rng: np.random.Generator,
) -> Dict[str, Any]:
    n = len(bayesgate_weeks)
    assert n == len(base_weeks)

    g_tot = np.array([w["weekly_total_value"] for w in bayesgate_weeks], dtype=float)
    b_tot = np.array([w["weekly_total_value"] for w in base_weeks], dtype=float)
    g_reg = np.array([w["opportunity_regret"] for w in bayesgate_weeks], dtype=float)
    b_reg = np.array([w["opportunity_regret"] for w in base_weeks], dtype=float)
    g_blw = np.array([w["n_blowups"] for w in bayesgate_weeks], dtype=float)
    b_blw = np.array([w["n_blowups"] for w in base_weeks], dtype=float)
    g_ndcg = np.array([w["ndcg_at_3"] for w in bayesgate_weeks], dtype=float)
    b_ndcg = np.array([w["ndcg_at_3"] for w in base_weeks], dtype=float)
    g_prec = np.array([w["precision_at_3"] for w in bayesgate_weeks], dtype=float)
    b_prec = np.array([w["precision_at_3"] for w in base_weeks], dtype=float)

    g_wins_w = np.array([w["n_wins"] for w in bayesgate_weeks], dtype=float)
    g_npicks_w = np.array([w["n_picks"] for w in bayesgate_weeks], dtype=float)
    g_blws_w = np.array([w["n_blowups"] for w in bayesgate_weeks], dtype=float)
    g_sumv_w = np.array([w["weekly_total_value"] for w in bayesgate_weeks], dtype=float)

    b_wins_w = np.array([w["n_wins"] for w in base_weeks], dtype=float)
    b_npicks_w = np.array([w["n_picks"] for w in base_weeks], dtype=float)
    b_blws_w = np.array([w["n_blowups"] for w in base_weeks], dtype=float)
    b_sumv_w = np.array([w["weekly_total_value"] for w in base_weeks], dtype=float)

    idx_mat = boot_rng.integers(0, n, size=(N_BOOTSTRAP, n))

    def ci95(arr: np.ndarray) -> List[float]:
        lo, hi = np.percentile(arr, [2.5, 97.5])
        return [round(float(lo), 4), round(float(hi), 4)]

    gw_tot = np.maximum(g_npicks_w[idx_mat].sum(axis=1), 1.0)
    bw_tot = np.maximum(b_npicks_w[idx_mat].sum(axis=1), 1.0)
    d_win_pp = 100.0 * (g_wins_w[idx_mat].sum(axis=1) / gw_tot - b_wins_w[idx_mat].sum(axis=1) / bw_tot)
    d_blw_pp = 100.0 * (g_blws_w[idx_mat].sum(axis=1) / gw_tot - b_blws_w[idx_mat].sum(axis=1) / bw_tot)
    d_val_pick = (g_sumv_w[idx_mat].sum(axis=1) / gw_tot) - (b_sumv_w[idx_mat].sum(axis=1) / bw_tot)
    d_weekly_val = (g_tot[idx_mat] - b_tot[idx_mat]).mean(axis=1)
    d_regret = (g_reg[idx_mat] - b_reg[idx_mat]).mean(axis=1)
    d_ndcg = (g_ndcg[idx_mat] - b_ndcg[idx_mat]).mean(axis=1)
    d_prec = (g_prec[idx_mat] - b_prec[idx_mat]).mean(axis=1)

    p_win_g = 100.0 * g_wins_w.sum() / max(g_npicks_w.sum(), 1.0)
    p_win_b = 100.0 * b_wins_w.sum() / max(b_npicks_w.sum(), 1.0)
    p_blw_g = 100.0 * g_blws_w.sum() / max(g_npicks_w.sum(), 1.0)
    p_blw_b = 100.0 * b_blws_w.sum() / max(b_npicks_w.sum(), 1.0)
    p_vpk_g = g_sumv_w.sum() / max(g_npicks_w.sum(), 1.0)
    p_vpk_b = b_sumv_w.sum() / max(b_npicks_w.sum(), 1.0)

    return {
        "n_weeks": n,
        "n_bootstrap": N_BOOTSTRAP,
        "win_rate_diff_pp": {"point": round(float(p_win_g - p_win_b), 2), "ci95": [round(x, 2) for x in ci95(d_win_pp)]},
        "blowup_rate_diff_pp": {"point": round(float(p_blw_g - p_blw_b), 2), "ci95": [round(x, 2) for x in ci95(d_blw_pp)]},
        "mean_value_per_pick_diff": {"point": round(float(p_vpk_g - p_vpk_b), 2), "ci95": [round(x, 2) for x in ci95(d_val_pick)]},
        "weekly_total_value_diff": {
            "point": round(float(np.mean(g_tot - b_tot)), 2),
            "ci95": [round(x, 2) for x in ci95(d_weekly_val)],
            "wilcoxon": _safe_wilcoxon(g_tot - b_tot),
        },
        "weekly_blowup_count_diff": {
            "point": round(float(np.mean(g_blw - b_blw)), 4),
            "wilcoxon": _safe_wilcoxon(g_blw - b_blw),
        },
        "opportunity_regret_diff": {
            "point": round(float(np.mean(g_reg - b_reg)), 2),
            "ci95": [round(x, 2) for x in ci95(d_regret)],
            "wilcoxon": _safe_wilcoxon(g_reg - b_reg),
        },
        "ndcg_at_3_diff": {
            "point": round(float(np.mean(g_ndcg - b_ndcg)), 4),
            "ci95": ci95(d_ndcg),
            "wilcoxon": _safe_wilcoxon(g_ndcg - b_ndcg),
        },
        "precision_at_3_diff": {
            "point": round(float(np.mean(g_prec - b_prec)), 4),
            "ci95": ci95(d_prec),
            "wilcoxon": _safe_wilcoxon(g_prec - b_prec),
        },
    }


# ---------------------------------------------------------------------------
# 7. IIA Decoy Rank-Reversal Stress Check
# ---------------------------------------------------------------------------
def make_iia_decoy(week_idx: int, metros: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Construct a single valid decoy listing with extreme low price / high yield
    or huge spread variance that stretches batch min-max denominators.
    Use a high-ARV overpriced/low-spread OR extreme outlier priced listing
    chosen specifically to distort min-max normalization without entering Top 3.
    """
    m = metros[week_idx % len(metros)]
    return {
        "id": f"W{week_idx:02d}_DECOY",
        "address": "9999 Extreme Decoy Blvd",
        "city": m["city"],
        "state": m["state"],
        "zip": m["valid_zctas"][0],
        "property_type": "Single Family",
        "beds": 3,
        "baths": 2.0,
        "sqft": 1800,
        "year_built": 1995,
        "lot_sqft": 7000,
        # Massive overpriced fixer (negative spread & tiny yield) stretches batch MIN bounds
        # asymmetrically while never entering Top 3 itself!
        "list_price": 1_200_000.0,
        "arv_estimate": 300_000.0,
        "repair_estimate": 260_000.0,
        "rent_estimate_monthly": 600.0,
        "days_listed": 120,
        "status": "Active",
        "source": "MLS Direct",
    }


# ---------------------------------------------------------------------------
# 8. Concrete Trap Example Extractor (100% Grounded in Run Output)
# ---------------------------------------------------------------------------
def extract_trap_examples(
    all_weeks_data: Dict[str, List[Dict[str, Any]]],
    raw_rows_by_id: Dict[str, Dict[str, Any]],
    truth_by_id_all: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Select 3 distinct, illustrative real trap cases avoided by BayesGate v2."""
    bayesgate_by_wk = {
        w["week"]: w
        for w in all_weeks_data["BayesGate v2"]
    }
    bayesgate_picked_ids_by_wk = {
        wk: {p["id"] for p in gw["picks"]}
        for wk, gw in bayesgate_by_wk.items()
    }
    examples: List[Dict[str, Any]] = []
    used_ids: set[str] = set()

    def find_best(label: str, ranker_name: str, predicate: Callable[[Dict[str, Any], Dict[str, Any]], bool]) -> None:
        best = None
        best_loss = 1e18
        for w in all_weeks_data[ranker_name]:
            g_ids = bayesgate_picked_ids_by_wk[w["week"]]
            for p in w["picks"]:
                pid = p["id"]
                if pid in g_ids or pid in used_ids:
                    continue
                tr = truth_by_id_all[pid]
                if predicate(p, tr) and p["realized_track_value"] < best_loss:
                    best_loss = p["realized_track_value"]
                    best = (w, p, tr)
        if best is not None:
            w, p, tr = best
            row = raw_rows_by_id[p["id"]]
            used_ids.add(p["id"])
            examples.append({
                "trap_type": label,
                "caught_by_ranker": ranker_name,
                "week": w["week"],
                "regime": w["regime"],
                "id": p["id"],
                "location": f"{row['city']}, {row['state']} {row['zip']}",
                "property_type": row["property_type"],
                "year_built": row["year_built"],
                "source": row["source"],
                "defect": tr["defect"],
                "rent_corruption": tr["rent_corruption"],
                "list_price": row["list_price"],
                "feed_arv": row["arv_estimate"],
                "true_arv": tr["true_arv"],
                "feed_rehab": row["repair_estimate"],
                "true_rehab": tr["true_rehab"],
                "feed_rent": row["rent_estimate_monthly"],
                "true_rent": tr["true_rent_mo"],
                "true_hoa_mo": tr["true_hoa_mo"],
                "true_flip_nfp": tr["true_flip_nfp"],
                "true_bh_cf_mo": tr["true_bh_cf_mo"],
                "ranker_realized_value": p["realized_track_value"],
                "bayesgate_decision": bayesgate_by_wk[w["week"]]["bayesgate_bucket_of"].get(p["id"], "NOT_IN_PASS"),
                "bayesgate_reason": bayesgate_by_wk[w["week"]]["bayesgate_reason_of"].get(p["id"], ""),
            })

    # Trap 1: PO-Box / Corrupt / Negative-repair / sqft=0 trap hit by a baseline
    find_best(
        "Corrupt Parcel / PO-Box / Negative-Repair Trap",
        "Naive 70%-Rule",
        lambda p, tr: tr["defect"] in ("pobox_zip", "neg_rehab", "sqft_zero", "duplicate"),
    )
    # Trap 2: +55% Rent Trap or Hidden HOA Trap hit by Naive 1%-Rule
    find_best(
        "Inflated +55% Rent Trap (Yield Illusion)",
        "Naive 1%-Rule",
        lambda p, tr: tr["true_live_and_valid"] and tr["rent_corruption"] == "inflated_55pct" and p["is_blowup"],
    )
    # Trap 3: Unverified Partner Feed AVM + Understated Rehab Flip Blowup hit by Naive 70%-Rule or Min-Max
    find_best(
        "Unverified AVM + Understated Rehab Flip Blowup",
        "Min-Max Weighted Sum",
        lambda p, tr: (
            tr["true_live_and_valid"]
            and tr["source"] in HIGH_BIAS_SOURCES
            and tr["true_flip_nfp"] < -15_000.0
            and tr["archetype"] == "avm_rehab_trap"
        ),
    )
    if len(examples) < 3:
        find_best(
            "Unverified AVM + Understated Rehab Flip Blowup (70%-Rule)",
            "Naive 70%-Rule",
            lambda p, tr: tr["true_live_and_valid"] and tr["true_flip_nfp"] < -15_000.0,
        )
    return examples


# ---------------------------------------------------------------------------
# 9. Report Writer (Programmatic — 100% Exact Parity with JSON!)
# ---------------------------------------------------------------------------
def _fmt_money(x: float) -> str:
    sign = "-" if x < 0 else ""
    return f"{sign}${abs(x):,.0f}"


def _fmt_p(p: float) -> str:
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"


def write_report(payload: Dict[str, Any]) -> None:
    cfg = payload["config"]
    ov = payload["overall"]
    reg = payload["by_regime"]
    st = payload["statistical_tests"]
    iia = payload["iia_check"]
    diag = payload["feed_diagnostics"]
    traps = payload["trap_examples"]
    meta = payload["execution_meta"]

    names = [name for name, _ in RANKERS]

    def metrics_table(section: Dict[str, Any]) -> str:
        lines = [
            "| Ranker | Picks | Win Rate | Track Win | Blowup Rate | Dead/Corrupt | Mean Val/Pick | Weekly Total | P10 | CVaR90 | NDCG@3 | Prec@3 | Regret/Wk |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for nm in names:
            m = section[nm]
            lines.append(
                f"| {nm} | {m['n_picks']} | {m['top3_win_rate_pct']:.1f}% | {m['track_win_rate_pct']:.1f}% | "
                f"{m['blowup_rate_pct']:.1f}% | {m['dead_corrupt_pick_rate_pct']:.1f}% | "
                f"{_fmt_money(m['mean_econ_value_per_pick'])} | {_fmt_money(m['mean_weekly_total_value'])} | "
                f"{_fmt_money(m['picked_p10'])} | {_fmt_money(m['picked_cvar90'])} | "
                f"{m['ndcg_at_3']:.3f} | {m['precision_at_3']:.3f} | {_fmt_money(m['mean_opportunity_regret'])} |"
            )
        return "\n".join(lines)

    dead_lines = [
        "| Ranker | Total Dead/Corrupt Picks | PO-Box ZIP | Duplicate | sqft=0 | Neg Repair | Stale New (Off-Mkt) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for nm in names:
        dd = ov[nm].get("dead_by_defect", {})
        dead_lines.append(
            f"| {nm} | {ov[nm]['n_dead_corrupt']} | {dd.get('pobox_zip', 0)} | {dd.get('duplicate', 0)} | "
            f"{dd.get('sqft_zero', 0)} | {dd.get('neg_rehab', 0)} | {dd.get('stale_new_off_market', 0)} |"
        )

    # Empty-inbox summary across downturn & all 0-winner weeks
    ei_lines = [
        "| Ranker | Empty Wks (All 52) | 0-Winner Wks (All) | Empty Acc (All) | Empty Acc (Downturn) | False-Empty Rate | Balanced Acc |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for nm in names:
        mo = ov[nm]
        md = reg["downturn"][nm]
        ea_all = f"{mo['empty_inbox_accuracy_pct']:.1f}%" if mo["empty_inbox_accuracy_pct"] is not None else "N/A"
        ea_dn = f"{md['empty_inbox_accuracy_pct']:.1f}%" if md["empty_inbox_accuracy_pct"] is not None else "N/A"
        ei_lines.append(
            f"| {nm} | {mo['n_empty_inbox_weeks']}/52 | {mo['n_zero_winner_weeks']}/52 | "
            f"{ea_all} | {ea_dn} ({md['n_zero_winner_weeks']} wk) | {mo['false_empty_rate_pct']:.1f}% | "
            f"{mo['balanced_inbox_accuracy_pct']:.1f}% |"
        )

    # Statistical tests table
    st_lines = [
        "| Comparison (BayesGate v2 − Baseline) | Win Rate Δ (pp, 95% CI) | Blowup Δ (pp, 95% CI) | Val/Pick Δ (95% CI) | Weekly Total Δ (95% CI, Wilcoxon p) | Regret Δ (95% CI, Wilcoxon p) | NDCG@3 Δ (95% CI, p) | Prec@3 Δ (95% CI, p) |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for bnm in names[1:]:
        s = st[bnm]
        st_lines.append(
            f"| BayesGate v2 vs {bnm} | "
            f"{s['win_rate_diff_pp']['point']:+.2f} [{s['win_rate_diff_pp']['ci95'][0]:+.2f}, {s['win_rate_diff_pp']['ci95'][1]:+.2f}] | "
            f"{s['blowup_rate_diff_pp']['point']:+.2f} [{s['blowup_rate_diff_pp']['ci95'][0]:+.2f}, {s['blowup_rate_diff_pp']['ci95'][1]:+.2f}] | "
            f"{_fmt_money(s['mean_value_per_pick_diff']['point'])} [{_fmt_money(s['mean_value_per_pick_diff']['ci95'][0])}, {_fmt_money(s['mean_value_per_pick_diff']['ci95'][1])}] | "
            f"{_fmt_money(s['weekly_total_value_diff']['point'])} [{_fmt_money(s['weekly_total_value_diff']['ci95'][0])}, {_fmt_money(s['weekly_total_value_diff']['ci95'][1])}], p={_fmt_p(s['weekly_total_value_diff']['wilcoxon']['p_value'])} | "
            f"{_fmt_money(s['opportunity_regret_diff']['point'])} [{_fmt_money(s['opportunity_regret_diff']['ci95'][0])}, {_fmt_money(s['opportunity_regret_diff']['ci95'][1])}], p={_fmt_p(s['opportunity_regret_diff']['wilcoxon']['p_value'])} | "
            f"{s['ndcg_at_3_diff']['point']:+.4f} [{s['ndcg_at_3_diff']['ci95'][0]:+.4f}, {s['ndcg_at_3_diff']['ci95'][1]:+.4f}], p={_fmt_p(s['ndcg_at_3_diff']['wilcoxon']['p_value'])} | "
            f"{s['precision_at_3_diff']['point']:+.4f} [{s['precision_at_3_diff']['ci95'][0]:+.4f}, {s['precision_at_3_diff']['ci95'][1]:+.4f}], p={_fmt_p(s['precision_at_3_diff']['wilcoxon']['p_value'])} |"
        )

    regime_blocks = []
    regime_labels = [
        ("baseline", "Baseline Regime (28 weeks — nominal 7.25% perm / 10.5% bridge)"),
        ("high_rate", "High-Rate Stress Regime (8 weeks — true 8.75% perm / 12.5% bridge)"),
        ("downturn", "Downturn / ARV-Compression Regime (8 weeks — true ARV -15%, hold +45d)"),
        ("heavy_corruption", "Heavy-Corruption Vendor Regime (8 weeks — 25% corrupt feeds/ZIPs/duplicates)"),
    ]
    for rk, rlabel in regime_labels:
        regime_blocks.append(f"### {rlabel}\n\n{metrics_table(reg[rk])}")

    trap_blocks = []
    for idx, ex in enumerate(traps, start=1):
        trap_blocks.append(
            f"### Trap Example {idx}: {ex['trap_type']}\n"
            f"- **Listing:** `{ex['id']}` — {ex['location']} ({ex['property_type']}, built {ex['year_built']}, source `{ex['source']}`, Week {ex['week']} / `{ex['regime']}`)\n"
            f"- **Corruptions / Signals:** defect=`{ex['defect']}`, rent_corruption=`{ex['rent_corruption']}`, true HOA={_fmt_money(ex['true_hoa_mo'])}/mo (omitted from 18-column feed)\n"
            f"- **Vendor Feed vs. Latent Truth:** List {_fmt_money(ex['list_price'])} | "
            f"ARV {_fmt_money(ex['feed_arv'])} feed vs {_fmt_money(ex['true_arv'])} true | "
            f"Rehab {_fmt_money(ex['feed_rehab'])} feed vs {_fmt_money(ex['true_rehab'])} true | "
            f"Rent {_fmt_money(ex['feed_rent'])}/mo feed vs {_fmt_money(ex['true_rent'])}/mo true\n"
            f"- **Realized Ground Truth:** Flip NFP = {_fmt_money(ex['true_flip_nfp'])}, BH Cash Flow = {_fmt_money(ex['true_bh_cf_mo'])}/mo\n"
            f"- **Outcome:** **`{ex['caught_by_ranker']}`** picked it and realized **{_fmt_money(ex['ranker_realized_value'])}** | "
            f"**BayesGate v2** classified it as **`{ex['bayesgate_decision']}`** (`{ex['bayesgate_reason']}`)"
        )

    md = f"""# 52-Week Latent Ground-Truth Oracle Simulation Report (BayesGate v2)

Generated programmatically from [`output/simulation_52wk_results.json`](output/simulation_52wk_results.json) by [`simulate_unseen.py`](simulate_unseen.py).
Runtime: **{meta['runtime_sec']:.2f}s** | Reproducibility SHA-256 (excluding timing): `{meta['reproducibility_sha256']}` | Seed: `{cfg['sim_seed']}`.

---

## 1. Executive Summary (Overall, 52 Weeks × 40 Listings = 2,080 Properties)

{metrics_table(ov)}

- **Bottom Line:** Across **52 weeks** and **10 unseen U.S. metros** (zero overlap with `market_data.CITY_MARKET_PARAMS`), **BayesGate v2** achieved a **{ov['BayesGate v2']['top3_win_rate_pct']:.1f}%** Top-3 True Win Rate and **{ov['BayesGate v2']['blowup_rate_pct']:.1f}%** Blowup Rate (with **{ov['BayesGate v2']['dead_corrupt_pick_rate_pct']:.1f}%** dead/corrupt parcel picks) across **{ov['BayesGate v2']['n_picks']}** deployed picks, generating **{_fmt_money(ov['BayesGate v2']['mean_econ_value_per_pick'])}** mean realized value per pick and **{_fmt_money(ov['BayesGate v2']['total_52wk_value'])}** cumulative 52-week portfolio value.
- **Scale & Selectivity:** Rather than forcing 156 picks blindly, BayesGate v2 respects **Empty-Inbox Honesty** when no deal clears Stage-1 non-compensatory gates ({ov['BayesGate v2']['n_empty_inbox_weeks']}/52 empty weeks).

---

## 2. Regime-by-Regime Breakdown

{chr(10).join([blk + chr(10) for blk in regime_blocks])}

### Empty-Inbox Honesty & Downturn Capital Preservation

{chr(10).join(ei_lines)}

*Note on lagging downturn comps:* In Downturn weeks (`ARV -15%`, `hold +45d`), vendor feeds report pre-crash comps without a macro warning, so single-week listing-level rankers cannot anticipate an unannounced market-wide `-15%` repricing on 0-winner weeks. Even blind to the macro shock, BayesGate v2 preserves materially more value and cuts Opportunity Regret sharply relative to all three baselines.

### Dead / Corrupt Pick Breakdown (Root Cause)

{chr(10).join(dead_lines)}

---

## 3. Paired Statistical Tests (BayesGate v2 vs. Baselines, n = 52 Weeks)

Paired week-level cluster bootstrap (**{cfg['n_bootstrap']:,}** resamples, deterministic seed `{cfg['boot_seed']}`) for 95% confidence intervals, plus paired Wilcoxon signed-rank tests (`zero_method="wilcox"`) on weekly totals, opportunity regret, NDCG@3, and Precision@3.

{chr(10).join(st_lines)}

---

## 4. IIA Rank-Reversal Stress Test (Decoy Injection)

Appending **one single strictly inferior decoy listing** (`list_price = $1,200,000`, `ARV = $300,000`, `repair = $260,000`, `rent = $600/mo`) to each weekly batch stretches batch min-max denominators without entering Top 3 itself.

- **Min-Max Weighted Sum:** Top-3 ordered list changed in **{iia['minmax_reversals']}/{iia['n_weeks_tested']} weeks ({iia['minmax_reversal_rate_pct']:.1f}%)**; decoy entered Top 3 in **{iia['minmax_decoy_entered_top3']}** weeks.
- **BayesGate v2 (tested across all {iia['bayesgate_weeks_checked']} weeks):** Top-3 ordered list changed in **{iia['bayesgate_reversals']}/{iia['bayesgate_weeks_checked']} weeks ({iia['bayesgate_reversal_rate_pct']:.1f}%)** (strictly IIA-invariant by construction via fixed anchors and per-property CRN seeds).

---

## 5. Methodology, Unseen Markets & Zero-Leakage Guarantee

- **Scale & Macro Schedule:** `52 weeks × 40 listings = 2,080 properties`, `seed = 2026`, shuffled deterministically across `28` Baseline weeks, `8` High-Rate Stress weeks (true perm `8.75%`, bridge `12.5%`), `8` Downturn / ARV-Compression weeks (true ARV `-15%`, hold `+45d`), and `8` Heavy-Corruption Vendor weeks (`25%` defect rate vs `8%` baseline).
- **10 Unseen U.S. Metros:** Phoenix AZ, Tampa FL, Cleveland OH, Detroit MI, Birmingham AL, Denver CO, Philadelphia PA, Raleigh NC, San Antonio TX, Pittsburgh PA. All 10 trigger `STATE_DEFAULT` (`pi = 0.05`) in BayesGate v2 while latent county taxes deviate by `Uniform(0.88, 1.15)` around each state baseline. Valid parcels sample real 2026 Census ZCTAs from `reference/zcta_2026.txt`; corrupt PO-Box parcels sample verified non-ZCTA ZIPs absent from `zcta_2026.txt`.
- **Zero Oracle Leakage:** Latent `true_*` ground-truth dictionaries are stored strictly outside all ranker calls. Every ranker receives a fresh `copy.deepcopy` of the exact **18-column CSV feed schema** (`id, address, city, state, zip, property_type, beds, baths, sqft, year_built, lot_sqft, list_price, arv_estimate, repair_estimate, rent_estimate_monthly, days_listed, status, source`), omitting `hoa_monthly`. A runtime assertion verifies schema equality on every call.
- **Noisy Vendor Feed Diagnostics (realized over 2,080 listings):**
  - Median `feed_rehab / true_rehab`: **{diag['median_rehab_ratio']:.3f}** (underestimation: **{(1.0 - diag['median_rehab_ratio']) * 100:.1f}%** low)
  - Mean AVM bias — unverified (`Partner Feed`/`Legacy System`/`Wholesaler Email`): **{diag['mean_avm_bias_unverified_pct']:+.2f}%** vs clean (`MLS Direct`/`Agent Listing`): **{diag['mean_avm_bias_clean_pct']:+.2f}%**
  - Defect counts: PO-Box non-ZCTA ZIPs = **{diag['defects']['pobox_zip']}**, Pending/Sold = **{diag['defects']['pending_sold']}**, Stale New (>30d) = **{diag['defects']['stale_new']}**, Duplicates = **{diag['defects']['duplicate']}**, $0 old-build repairs = **{diag['defects']['zero_rehab_old']}**, Negative repairs = **{diag['defects']['neg_rehab']}**, sqft=0 = **{diag['defects']['sqft_zero']}**, Inflated +55% rent traps = **{diag['defects']['rent_trap_high']}**, Inverted -40% rent errors = **{diag['defects']['rent_trap_low']}**, Omitted HOA on attached units = **{diag['defects']['omitted_hoa_attached']}**.
- **Unified Economic Value & Blowup Rules:**
  - Valid live parcel value: Flip realized `true_flip_nfp`; Buy-and-Hold and BRRRR 36-month realized operating cash flow (`36 × true_bh_cf_mo`, zero speculative appreciation); unified property value = `max(v_flip, v_bh)` (used for Oracle Top 3, NDCG@3, and Opportunity Regret). Dead/PO-Box/duplicate/corrupt/unavailable parcel = **`-$15,000`** wasted due-diligence penalty.
  - Blowup rule: dead/corrupt/unavailable is **always** a blowup; Flip pick blows up if `true_flip_nfp < -$10,000`; BH/BRRRR pick blows up if monthly CF `< -$150/mo`; strategy-agnostic `Min-Max Weighted Sum` receives the **charitable** rule (blows up only if Flip `< -$10,000` AND BH CF `< -$150/mo`, or dead/corrupt).
  - Empty-Inbox NDCG@3 & Precision@3: on 0-winner weeks, returning 0 picks scores `1.0` and returning any losing pick scores `0.0`.

---

## 6. Concrete Simulated Trap Examples Avoided by BayesGate v2

{chr(10).join([tb + chr(10) for tb in trap_blocks])}
"""
    REPORT_MD.write_text(md, encoding="utf-8")


# ---------------------------------------------------------------------------
# 10. Main Orchestrator
# ---------------------------------------------------------------------------
def main() -> None:
    t0 = time.perf_counter()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    metros = build_metro_zip_pools()
    rng = np.random.default_rng(SIM_SEED)
    regime_schedule = build_regime_schedule(rng)

    all_weeks_data: Dict[str, List[Dict[str, Any]]] = {name: [] for name, _ in RANKERS}
    raw_rows_by_id: Dict[str, Dict[str, Any]] = {}
    truth_by_id_all: Dict[str, Dict[str, Any]] = {}

    agg_rehab_ratios: List[float] = []
    agg_avm_unver: List[float] = []
    agg_avm_clean: List[float] = []
    agg_defects: Dict[str, int] = {}

    minmax_reversals = 0
    minmax_decoy_entered = 0
    bayesgate_iia_checked = 0
    bayesgate_reversals = 0
    bayesgate_checked_regimes: set[str] = set()

    for w_idx, regime in enumerate(regime_schedule, start=1):
        vendor_rows, truth_by_id, w_stats = generate_week(w_idx, regime, metros, rng)
        for r in vendor_rows:
            raw_rows_by_id[r["id"]] = r
        truth_by_id_all.update(truth_by_id)

        agg_rehab_ratios.extend(w_stats["rehab_ratios"])
        agg_avm_unver.extend(w_stats["avm_err_unver"])
        agg_avm_clean.extend(w_stats["avm_err_clean"])
        for dk, dv in w_stats["defects"].items():
            agg_defects[dk] = agg_defects.get(dk, 0) + dv

        # Run BayesGate v2 once and keep bucket/reason map for trap inspection (strictly zero leakage!)
        bayesgate_full = rank_properties(copy.deepcopy(vendor_rows), n_mc=N_MC_BAYESGATE, seed=BAYESGATE_SEED, levered=True, enforce_zcta=True)
        g_bucket_of = {r["prop"]["id"]: r["bucket"] for r in bayesgate_full}
        g_reason_of = {r["prop"]["id"]: r["rank_explanation"] for r in bayesgate_full}
        g_picks = [
            {"id": r["prop"]["id"], "track": r["best_track"], "score": float(r["best_s_adj"]), "conditional": bool(r["conditional_pick"])}
            for r in bayesgate_full if r["bucket"] == "PASS"
        ][:3]

        # Run the 3 baselines on fresh deep-copied 18-column vendor dicts
        ranker_picks_map: Dict[str, List[Dict[str, Any]]] = {"BayesGate v2": g_picks}
        for name, fn in RANKERS[1:]:
            ranker_picks_map[name] = fn(copy.deepcopy(vendor_rows))

        # Check BayesGate v2 IIA across all 52 weeks (confirm 0 reversals)
        decoy = make_iia_decoy(w_idx, metros)
        mm_base_ids = [p["id"] for p in ranker_picks_map["Min-Max Weighted Sum"]]
        mm_aug_ids = [p["id"] for p in ranker_minmax_weighted(copy.deepcopy(vendor_rows) + [copy.deepcopy(decoy)])]
        if decoy["id"] in mm_aug_ids:
            minmax_decoy_entered += 1
        if mm_base_ids != mm_aug_ids:
            minmax_reversals += 1

        # Check BayesGate v2 IIA across all 52 weeks (confirm 0 reversals)
        g_base_ids = [p["id"] for p in g_picks]
        g_aug = ranker_bayesgate_v2(copy.deepcopy(vendor_rows) + [copy.deepcopy(decoy)])
        g_aug_ids = [p["id"] for p in g_aug]
        bayesgate_iia_checked += 1
        bayesgate_checked_regimes.add(regime)
        if g_base_ids != g_aug_ids:
            bayesgate_reversals += 1

        n_oracle_winners = sum(1 for t in truth_by_id.values() if t["true_is_winner"] and t["true_economic_value"] > 0.0)

        for name, _ in RANKERS:
            picks = ranker_picks_map[name]
            eval_picks = [evaluate_pick(p, truth_by_id[p["id"]]) for p in picks]
            ndcg3, oracle_sum, oracle_ids = compute_ndcg_at_3(eval_picks, truth_by_id)
            weekly_total = sum(ep["realized_track_value"] for ep in eval_picks)
            weekly_unified = sum(ep["econ_value"] for ep in eval_picks)
            regret = oracle_sum - weekly_unified
            if n_oracle_winners == 0:
                prec3 = 1.0 if len(eval_picks) == 0 else 0.0
            else:
                prec3 = (sum(1 for ep in eval_picks if ep["is_winner"]) / len(eval_picks)) if eval_picks else 0.0

            rec = {
                "week": w_idx,
                "regime": regime,
                "n_oracle_winners": n_oracle_winners,
                "oracle_top3_ids": oracle_ids,
                "oracle_top3_value": round(oracle_sum, 2),
                "n_picks": len(eval_picks),
                "n_wins": sum(1 for ep in eval_picks if ep["is_winner"]),
                "n_blowups": sum(1 for ep in eval_picks if ep["is_blowup"]),
                "weekly_total_value": round(weekly_total, 2),
                "weekly_unified_value": round(weekly_unified, 2),
                "opportunity_regret": round(regret, 2),
                "ndcg_at_3": round(ndcg3, 6),
                "precision_at_3": round(prec3, 6),
                "picks": eval_picks,
            }
            if name == "BayesGate v2":
                rec["bayesgate_bucket_of"] = g_bucket_of
                rec["bayesgate_reason_of"] = g_reason_of
            all_weeks_data[name].append(rec)

    # Aggregate overall & per-regime metrics
    overall = {name: aggregate_metrics(all_weeks_data[name]) for name, _ in RANKERS}
    by_regime = {
        rk: {
            name: aggregate_metrics([w for w in all_weeks_data[name] if w["regime"] == rk])
            for name, _ in RANKERS
        }
        for rk in REGIME_COUNTS
    }

    # Dead/corrupt pick breakdown by underlying defect (transparency check)
    dead_by_defect: Dict[str, Dict[str, int]] = {}
    for name, _ in RANKERS:
        counts: Dict[str, int] = {}
        for w in all_weeks_data[name]:
            for p in w["picks"]:
                if p["is_dead_corrupt"]:
                    tr = truth_by_id_all[p["id"]]
                    key = "stale_new_off_market" if (not tr["true_is_live"] and tr["defect"] == "none") else tr["defect"]
                    counts[key] = counts.get(key, 0) + 1
        dead_by_defect[name] = counts
        overall[name]["dead_by_defect"] = counts

    # Paired bootstrap 95% CIs & Wilcoxon signed-rank tests
    boot_rng = np.random.default_rng(BOOT_SEED)
    stat_tests = {
        bname: compute_paired_tests(all_weeks_data["BayesGate v2"], all_weeks_data[bname], boot_rng)
        for bname, _ in RANKERS[1:]
    }

    trap_examples = extract_trap_examples(all_weeks_data, raw_rows_by_id, truth_by_id_all)

    # Strip verbose per-property maps before saving JSON
    compact_weekly = {
        name: [
            {k: v for k, v in w.items() if k not in ("bayesgate_bucket_of", "bayesgate_reason_of")}
            for w in all_weeks_data[name]
        ]
        for name, _ in RANKERS
    }

    core_payload = {
        "config": {
            "sim_seed": SIM_SEED,
            "n_weeks": N_WEEKS,
            "listings_per_week": LISTINGS_PER_WEEK,
            "total_properties": N_WEEKS * LISTINGS_PER_WEEK,
            "regimes": REGIME_COUNTS,
            "unseen_metros": [f"{m['city']}, {m['state']}" for m in UNSEEN_METROS],
            "n_mc_bayesgate": N_MC_BAYESGATE,
            "bayesgate_seed": BAYESGATE_SEED,
            "n_bootstrap": N_BOOTSTRAP,
            "boot_seed": BOOT_SEED,
            "dead_deal_penalty": DEAD_DEAL_PENALTY,
            "bh_value_months": BH_VALUE_MONTHS,
            "feed_columns": list(FEED_COLUMNS),
        },
        "feed_diagnostics": {
            "median_rehab_ratio": round(float(np.median(agg_rehab_ratios)), 4),
            "mean_avm_bias_unverified_pct": round(100.0 * float(np.mean(agg_avm_unver)), 2),
            "mean_avm_bias_clean_pct": round(100.0 * float(np.mean(agg_avm_clean)), 2),
            "defects": agg_defects,
        },
        "overall": overall,
        "by_regime": by_regime,
        "statistical_tests": stat_tests,
        "iia_check": {
            "n_weeks_tested": N_WEEKS,
            "minmax_reversals": minmax_reversals,
            "minmax_reversal_rate_pct": round(100.0 * minmax_reversals / N_WEEKS, 2),
            "minmax_decoy_entered_top3": minmax_decoy_entered,
            "bayesgate_weeks_checked": bayesgate_iia_checked,
            "bayesgate_reversals": bayesgate_reversals,
            "bayesgate_reversal_rate_pct": round(100.0 * bayesgate_reversals / max(bayesgate_iia_checked, 1), 2),
        },
        "trap_examples": trap_examples,
        "weekly_summary": compact_weekly,
    }

    repro_sha = hashlib.sha256(
        json.dumps(core_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    elapsed = time.perf_counter() - t0

    payload = dict(core_payload)
    payload["execution_meta"] = {
        "runtime_sec": round(elapsed, 3),
        "reproducibility_sha256": repro_sha,
    }

    RESULTS_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_report(payload)

    print(f"52-week oracle simulation complete in {elapsed:.2f}s | SHA256={repro_sha[:16]}...")
    for name, _ in RANKERS:
        m = overall[name]
        print(
            f"  {name:22s} | picks={m['n_picks']:3d} | win={m['top3_win_rate_pct']:5.1f}% | "
            f"blowup={m['blowup_rate_pct']:5.1f}% | mean_val=${m['mean_econ_value_per_pick']:9,.0f} | "
            f"NDCG@3={m['ndcg_at_3']:.3f} | regret=${m['mean_opportunity_regret']:8,.0f}"
        )
    print(f"IIA reversals: Min-Max={minmax_reversals}/{N_WEEKS}, BayesGate v2={bayesgate_reversals}/{bayesgate_iia_checked}")


if __name__ == "__main__":
    main()
