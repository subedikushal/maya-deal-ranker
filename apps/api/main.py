"""
main.py — FastAPI backend for DealLens (Maya's Track 1 Investor Marketplace).

All routes are prefixed with /api/ because Vercel Services preserves the
original public request path when forwarding /api/(.*) to the backend service.
"""

from __future__ import annotations

import csv
import io
import math
import time
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from scipy.stats import norm

import db
from engine import (
    BRIDGE_FEE,
    BRIDGE_LTC_P,
    BRIDGE_MAX_ARV,
    BRIDGE_PTS,
    BRIDGE_RATE,
    CAPEX_GSR_PCT,
    COMM_PCT,
    CONC_PCT,
    IMPUTED_TH_HOA,
    LEASE_GSR_PCT,
    MAINT_GSR_PCT,
    PERM_LTV,
    PERM_RATE,
    PERM_TERM_MO,
    PM_EGI_PCT,
    REFI_CC_PCT,
    REF_YEAR,
    SPREAD_PRIOR_MEAN,
    SPREAD_PRIOR_SD,
    VAC_RATE,
    ZERO_REHAB_FLOOR_PSF,
    audit_data_quality,
    bayesian_shrink_arv,
    compute_breakevens,
    effective_hoa_monthly,
    effective_tax_rate,
    linear_utility,
    mc_simulate_property,
    safe_list_price,
    safe_sqft,
    safe_year_built,
    underwrite_bh,
    underwrite_brrrr,
    underwrite_flip,
)
from market_data import resolve_market
from rank_properties import CSV_COLUMNS, _clean_str, _normalize_zip, _parse_float, _parse_int, _record_to_row

app = FastAPI(
    title="DealLens API — BayesGate v2 Property Ranker",
    version="2.0.0",
    description="Track 1 Investor Marketplace backend powered by the formally verified BayesGate v2 engine (Bayesian Gated Multi-Track Underwriting Engine).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------

class ShortlistPatch(BaseModel):
    is_shortlisted: bool


class NotesPatch(BaseModel):
    notes: str = Field(max_length=10000)


class OverridesPatch(BaseModel):
    verified_arv: Optional[float] = Field(default=None, ge=0)
    verified_rent: Optional[float] = Field(default=None, ge=0)
    hoa_monthly: Optional[float] = Field(default=None, ge=0)


class AssumptionsPatch(BaseModel):
    levered: Optional[bool] = None
    enforce_zcta: Optional[bool] = None
    n_mc: Optional[int] = Field(default=None, ge=500, le=10000)


class SimulateRequest(BaseModel):
    repair_shock_pct: float = Field(default=0.0, ge=-0.50, le=1.50)
    arv_shock_pct: float = Field(default=0.0, ge=-0.50, le=0.50)
    rent_shock_pct: float = Field(default=0.0, ge=-0.50, le=0.50)
    rate_shock_bps: float = Field(default=0.0, ge=-400.0, le=600.0)
    hold_delay_days: float = Field(default=0.0, ge=-30.0, le=180.0)
    hoa_override: Optional[float] = Field(default=None, ge=0.0)
    verified_arv: Optional[float] = Field(default=None, ge=0.0)
    verified_rent: Optional[float] = Field(default=None, ge=0.0)
    levered: Optional[bool] = None
    enforce_zcta: Optional[bool] = None
    n_mc: int = Field(default=2000, ge=500, le=5000)


class CreateListingRequest(BaseModel):
    id: str = Field(min_length=1, max_length=64)
    address: str = Field(min_length=1, max_length=200)
    city: str = Field(min_length=1, max_length=100)
    state: str = Field(min_length=2, max_length=20)
    zip: str = Field(min_length=1, max_length=16)
    property_type: str = Field(default="Single Family")
    beds: Optional[float] = Field(default=3, ge=0)
    baths: Optional[float] = Field(default=2, ge=0)
    sqft: Optional[float] = Field(default=None, gt=0)
    year_built: Optional[int] = Field(default=1995, ge=1800, le=2030)
    lot_sqft: Optional[float] = Field(default=6000, ge=0)
    list_price: float = Field(gt=0)
    arv_estimate: Optional[float] = Field(default=None, gt=0)
    repair_estimate: Optional[float] = Field(default=0.0, ge=0)
    rent_estimate_monthly: Optional[float] = Field(default=None, ge=0)
    days_listed: int = Field(default=0, ge=0)
    status: str = Field(default="Active")
    source: str = Field(default="MLS Direct")
    hoa_monthly: Optional[float] = Field(default=None, ge=0)
    verified_arv: Optional[float] = Field(default=None, ge=0)
    verified_rent: Optional[float] = Field(default=None, ge=0)
    notes: str = Field(default="")


class CsvUploadRequest(BaseModel):
    csv_text: str
    mode: str = Field(default="append", pattern="^(append|replace)$")


# ---------------------------------------------------------------------------
# Helpers for Single-Property Live Sensitivity Simulation
# ---------------------------------------------------------------------------

def _evaluate_single(
    raw_prop: Dict[str, Any],
    *,
    levered: bool,
    enforce_zcta: bool,
    n_mc: int,
    seed: int,
    repair_shock_pct: float = 0.0,
    arv_shock_pct: float = 0.0,
    rent_shock_pct: float = 0.0,
    rate_shock_bps: float = 0.0,
    hold_delay_days: float = 0.0,
    hoa_override: Optional[float] = None,
    verified_arv_override: Optional[float] = None,
    verified_rent_override: Optional[float] = None,
) -> Dict[str, Any]:
    prop = dict(raw_prop)
    if verified_arv_override is not None and verified_arv_override > 0:
        prop["verified_arv"] = float(verified_arv_override)
    if verified_rent_override is not None and verified_rent_override > 0:
        prop["verified_rent"] = float(verified_rent_override)
    if hoa_override is not None:
        prop["hoa_monthly"] = float(hoa_override)

    # Apply effective verified comps just like engine.rank_properties
    ver_arv = prop.get("verified_arv")
    ver_rent = prop.get("verified_rent")
    if ver_arv is not None and float(ver_arv) > 0:
        prop["arv_estimate"] = float(ver_arv)
    if ver_rent is not None and float(ver_rent) > 0:
        prop["rent_estimate_monthly"] = float(ver_rent)

    # Apply interactive shocks cleanly to effective inputs
    if prop.get("arv_estimate") is not None and float(prop["arv_estimate"]) > 0 and arv_shock_pct != 0.0:
        prop["arv_estimate"] = round(float(prop["arv_estimate"]) * (1.0 + arv_shock_pct), 2)
        if prop.get("verified_arv") is not None and float(prop["verified_arv"]) > 0:
            prop["verified_arv"] = prop["arv_estimate"]

    if prop.get("rent_estimate_monthly") is not None and float(prop["rent_estimate_monthly"]) > 0 and rent_shock_pct != 0.0:
        prop["rent_estimate_monthly"] = round(float(prop["rent_estimate_monthly"]) * (1.0 + rent_shock_pct), 2)
        if prop.get("verified_rent") is not None and float(prop["verified_rent"]) > 0:
            prop["verified_rent"] = prop["rent_estimate_monthly"]

    base_r0 = max(0.0, float(prop.get("repair_estimate") or 0.0))
    sq = safe_sqft(prop)
    if base_r0 == 0.0 and (REF_YEAR - safe_year_built(prop)) >= 30 and sq > 0:
        base_r0 = ZERO_REHAB_FLOOR_PSF * sq
    r0_eval = max(0.0, base_r0 * (1.0 + repair_shock_pct))
    if repair_shock_pct != 0.0:
        prop["repair_estimate"] = round(r0_eval, 2)

    market, lookup_tier = resolve_market(prop)
    dq = audit_data_quality(prop, market, lookup_tier, is_duplicate=False, enforce_zcta=enforce_zcta)
    gamma = dq["gamma"]

    rate_delta = rate_shock_bps / 10000.0
    perm_rate_eff = max(0.01, PERM_RATE + rate_delta)
    bridge_rate_eff = max(0.01, BRIDGE_RATE + rate_delta)

    mc = mc_simulate_property(prop, market, dq, n_trials=n_mc, seed=seed, levered=levered)

    flip_main = underwrite_flip(
        prop,
        market,
        levered=levered,
        r0_override=r0_eval,
        hold_delay_days=hold_delay_days,
        rate_override=bridge_rate_eff if rate_shock_bps != 0.0 else None,
        hoa_override=hoa_override,
    )
    bh_main = underwrite_bh(
        prop,
        market,
        levered=levered,
        r0_override=r0_eval,
        rate_override=perm_rate_eff if rate_shock_bps != 0.0 else None,
        hoa_override=hoa_override,
    )
    brrrr_main = underwrite_brrrr(
        prop,
        market,
        levered=levered,
        r0_override=r0_eval,
        refi_rate_override=perm_rate_eff if rate_shock_bps != 0.0 else None,
        hoa_override=hoa_override,
        auto_size_ltv=True,
    )

    # Shift MC summary lightly for rate_shock_bps & hold_delay_days so stressed P(clear)/P10 reflects shock directionally
    flip_mc = mc.get("flip")
    bh_mc = mc.get("bh")
    brrrr_mc = mc.get("brrrr")
    if flip_mc and flip_main and (rate_shock_bps != 0.0 or hold_delay_days != 0.0):
        base_flip_unshocked = underwrite_flip(prop, market, levered=levered, r0_override=r0_eval, hoa_override=hoa_override, compute_xirr=False)
        if base_flip_unshocked:
            delta_nfp = flip_main["nfp"] - base_flip_unshocked["nfp"]
            flip_mc = dict(flip_mc)
            flip_mc["nfp_p10"] = flip_mc["nfp_p10"] + delta_nfp
            flip_mc["nfp_p50"] = flip_mc["nfp_p50"] + delta_nfp
            flip_mc["nfp_p90"] = flip_mc["nfp_p90"] + delta_nfp
            flip_mc["cvar95"] = flip_mc["cvar95"] + delta_nfp
            arv_eff = max(flip_main["arv"], 1.0)
            flip_mc["p10_margin_arv"] = flip_mc["nfp_p10"] / arv_eff
            min_prof = max(30_000.0, 0.10 * arv_eff)
            # Re-center hurdle probability around stressed NFP vs base NFP shift
            sigma_nfp = max(0.08 * arv_eff, 10_000.0)
            flip_mc["p_clear_hurdle"] = float(norm.cdf((flip_main["nfp"] - min_prof) / sigma_nfp))

    if bh_mc and bh_main and rate_shock_bps != 0.0:
        base_bh_unshocked = underwrite_bh(prop, market, levered=levered, r0_override=r0_eval, hoa_override=hoa_override, compute_irr=False)
        if base_bh_unshocked:
            delta_cf = bh_main["cf_mo"] - base_bh_unshocked["cf_mo"]
            bh_mc = dict(bh_mc)
            bh_mc["cf_mo_p10"] = bh_mc["cf_mo_p10"] + delta_cf
            if bh_main["ads"] > 0 and base_bh_unshocked["ads"] > 0:
                dscr_ratio = base_bh_unshocked["ads"] / bh_main["ads"]
                bh_mc["dscr_econ_p10"] = bh_mc["dscr_econ_p10"] * dscr_ratio

    gates: Dict[str, Dict[str, Any]] = {}
    scores: Dict[str, Dict[str, Any]] = {}

    if flip_main is not None and "flip" not in dq["partial_blocks"]:
        min_prof = max(30_000.0, 0.10 * flip_main["arv"])
        g_list = {
            "nfp_gte_floor": flip_main["nfp"] >= min_prof,
            "margin_gte_10pct": flip_main["margin_arv"] >= 0.10,
            "arv_gt_list": flip_main["arv"] > flip_main["p"],
        }
        gates["flip"] = {"passed": all(g_list.values()), "checks": g_list}
        flip_p_clear = flip_mc["p_clear_hurdle"] if flip_mc else 0.0
        nfp_p10 = flip_mc["nfp_p10"] if flip_mc else flip_main["nfp"]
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
        }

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
        dscr_p10 = bh_mc["dscr_econ_p10"] if bh_mc else d_e
        cf_p10 = bh_mc["cf_mo_p10"] if bh_mc else bh_main["cf_mo"]
        irr5 = bh_main["irr_5yr"] if bh_main["irr_5yr"] is not None else -1.0
        s_raw = (
            0.35 * linear_utility(bh_main["coc"], 0.04, 0.14)
            + 0.30 * linear_utility(dscr_p10, 0.90, 1.35)
            + 0.35 * linear_utility(irr5, 0.08, 0.22)
        )
        scores["bh"] = {
            "s_raw": round(s_raw, 4),
            "s_adj": round(s_raw * gamma, 4),
            "p10_metric": round(cf_p10, 2),
        }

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
        dscr_p10 = brrrr_mc["dscr_econ_p10"] if brrrr_mc else d_e
        cf_p10 = brrrr_mc["cf_mo_p10"] if brrrr_mc else brrrr_main["cf_mo"]
        irr5 = brrrr_main["irr_5yr"] if brrrr_main["irr_5yr"] is not None else -1.0
        s_raw = (
            0.40 * linear_utility(brrrr_main["cap_recov_pct"], 0.50, 1.00)
            + 0.30 * linear_utility(dscr_p10, 0.90, 1.30)
            + 0.30 * linear_utility(irr5, 0.10, 0.26)
        )
        scores["brrrr"] = {
            "s_raw": round(s_raw, 4),
            "s_adj": round(s_raw * gamma, 4),
            "p10_metric": round(cf_p10, 2),
        }

    passing_tracks = [t for t, g in gates.items() if g["passed"]]
    best_track = max(passing_tracks, key=lambda t: (scores[t]["s_adj"], scores[t]["p10_metric"])) if passing_tracks else None
    final_score = scores[best_track]["s_adj"] if best_track else 0.0
    if dq["quarantined"]:
        bucket = "QUARANTINED"
    elif passing_tracks:
        bucket = "PASS"
    else:
        dom = int(prop.get("days_listed") or 0)
        lp = safe_list_price(prop)
        mao_ref = flip_main["mao"] if flip_main else None
        bucket = "WATCHLIST" if (dom >= 45 and mao_ref is not None and mao_ref > 0 and lp <= 1.25 * mao_ref) else "REJECTED"

    be = compute_breakevens(prop, market, r0_eval, levered=levered)
    return db.sanitize_json(
        {
            "bucket": bucket,
            "best_track": best_track,
            "passing_tracks": passing_tracks,
            "final_score": round(final_score, 2),
            "confidence_C": dq["confidence_C"],
            "gamma": dq["gamma"],
            "flag_codes": dq["flag_codes"],
            "gates": gates,
            "scores": scores,
            "flip": flip_main,
            "bh": bh_main,
            "brrrr": brrrr_main,
            "mc": {"flip": flip_mc, "bh": bh_mc, "brrrr": brrrr_mc},
            "breakevens": be,
            "effective_r0": r0_eval,
            "effective_perm_rate": perm_rate_eff,
            "effective_bridge_rate": bridge_rate_eff,
        }
    )


def _parse_csv_text(csv_text: str) -> List[Dict[str, Any]]:
    text = csv_text.lstrip("\ufeff")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV has no header row.")
    rows: List[Dict[str, Any]] = []
    for idx, raw in enumerate(reader, start=1):
        norm = {str(k).strip().lower(): v for k, v in raw.items() if k is not None}
        if not any(str(v or "").strip() for v in norm.values()):
            continue
        rid = _clean_str(norm.get("id")) or f"CSV{idx:03d}"
        rows.append(
            {
                "id": rid,
                "address": _clean_str(norm.get("address")),
                "city": _clean_str(norm.get("city")),
                "state": _clean_str(norm.get("state")).upper(),
                "zip": _normalize_zip(norm.get("zip")),
                "property_type": _clean_str(norm.get("property_type")) or "Single Family",
                "beds": _parse_float(norm.get("beds")),
                "baths": _parse_float(norm.get("baths")),
                "sqft": _parse_float(norm.get("sqft")),
                "year_built": _parse_int(norm.get("year_built")),
                "lot_sqft": _parse_float(norm.get("lot_sqft")),
                "list_price": _parse_float(norm.get("list_price")),
                "arv_estimate": _parse_float(norm.get("arv_estimate")),
                "repair_estimate": _parse_float(norm.get("repair_estimate")),
                "rent_estimate_monthly": _parse_float(norm.get("rent_estimate_monthly")),
                "days_listed": _parse_int(norm.get("days_listed")) or 0,
                "status": _clean_str(norm.get("status")) or "Active",
                "source": _clean_str(norm.get("source")) or "Partner Feed",
                "hoa_monthly": _parse_float(norm.get("hoa_monthly")),
                "verified_arv": _parse_float(norm.get("verified_arv")),
                "verified_rent": _parse_float(norm.get("verified_rent")),
                "is_shortlisted": False,
                "notes": "",
            }
        )
    if not rows:
        raise HTTPException(status_code=400, detail="No valid property rows found in CSV.")
    return rows


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> Dict[str, Any]:
    mode = db.ensure_initialized()
    cnt = db.count_listings()
    return {
        "status": "ok",
        "db": mode,
        "listing_count": cnt,
        "engine_version": "bayesgate-v2",
    }


@app.get("/api/listings")
def get_listings(
    bucket: Optional[str] = Query(default=None),
    strategy: Optional[str] = Query(default=None),
    shortlisted_only: bool = Query(default=False),
) -> Dict[str, Any]:
    data = db.get_or_compute_ranking()
    items = data["listings"]
    if bucket:
        b_up = bucket.strip().upper()
        items = [x for x in items if x.get("decision_bucket") == b_up]
    if strategy:
        s_low = strategy.strip().lower()
        items = [x for x in items if (x.get("best_track") == s_low or x.get("recommended_strategy") == s_low)]
    if shortlisted_only:
        items = [x for x in items if x.get("is_shortlisted")]
    return {
        **data,
        "filtered_count": len(items),
        "listings": items,
    }


@app.get("/api/listings/{listing_id}")
def get_listing_detail(listing_id: str) -> Dict[str, Any]:
    data = db.get_or_compute_ranking()
    for item in data["listings"]:
        if item["id"] == listing_id:
            return {"settings": data["settings"], "listing": item}
    raise HTTPException(status_code=404, detail=f"Listing '{listing_id}' not found.")


@app.patch("/api/listings/{listing_id}/shortlist")
def patch_shortlist(listing_id: str, body: ShortlistPatch) -> Dict[str, Any]:
    ok = db.set_shortlist(listing_id, body.is_shortlisted)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Listing '{listing_id}' not found.")
    data = db.get_or_compute_ranking()
    item = next((x for x in data["listings"] if x["id"] == listing_id), None)
    return {
        "id": listing_id,
        "is_shortlisted": body.is_shortlisted,
        "shortlisted_count": data["summary"]["shortlisted"],
        "listing": item,
    }


@app.patch("/api/listings/{listing_id}/notes")
def patch_notes(listing_id: str, body: NotesPatch) -> Dict[str, Any]:
    ok = db.update_notes(listing_id, body.notes)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Listing '{listing_id}' not found.")
    data = db.get_or_compute_ranking()
    item = next((x for x in data["listings"] if x["id"] == listing_id), None)
    return {"id": listing_id, "notes": body.notes, "updated_at": item["updated_at"] if item else None}


@app.patch("/api/listings/{listing_id}/overrides")
def patch_overrides(listing_id: str, body: OverridesPatch) -> Dict[str, Any]:
    fields = body.model_fields_set
    ok = db.update_verified_overrides(
        listing_id,
        verified_arv=body.verified_arv,
        verified_rent=body.verified_rent,
        hoa_monthly=body.hoa_monthly,
        update_arv="verified_arv" in fields,
        update_rent="verified_rent" in fields,
        update_hoa="hoa_monthly" in fields,
    )
    if not ok:
        raise HTTPException(status_code=404, detail=f"Listing '{listing_id}' not found.")
    data = db.get_or_compute_ranking(force_recompute=True)
    item = next((x for x in data["listings"] if x["id"] == listing_id), None)
    return {"listing": item, "summary": data["summary"], "top_3": data["top_3"]}


@app.post("/api/listings/{listing_id}/simulate")
def simulate_listing(listing_id: str, body: SimulateRequest) -> Dict[str, Any]:
    raw = db.get_raw_listing(listing_id)
    if raw is None:
        raise HTTPException(status_code=404, detail=f"Listing '{listing_id}' not found.")

    settings = db.get_settings()
    levered = settings["levered"] if body.levered is None else body.levered
    enforce_zcta = settings["enforce_zcta"] if body.enforce_zcta is None else body.enforce_zcta

    t0 = time.perf_counter()
    baseline = _evaluate_single(
        raw,
        levered=settings["levered"],
        enforce_zcta=settings["enforce_zcta"],
        n_mc=body.n_mc,
        seed=settings["seed"],
    )
    stressed = _evaluate_single(
        raw,
        levered=levered,
        enforce_zcta=enforce_zcta,
        n_mc=body.n_mc,
        seed=settings["seed"],
        repair_shock_pct=body.repair_shock_pct,
        arv_shock_pct=body.arv_shock_pct,
        rent_shock_pct=body.rent_shock_pct,
        rate_shock_bps=body.rate_shock_bps,
        hold_delay_days=body.hold_delay_days,
        hoa_override=body.hoa_override,
        verified_arv_override=body.verified_arv,
        verified_rent_override=body.verified_rent,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    def _d(path_a: Optional[float], path_b: Optional[float]) -> Optional[float]:
        if path_a is None or path_b is None:
            return None
        return round(path_b - path_a, 4)

    b_flip = baseline.get("flip") or {}
    s_flip = stressed.get("flip") or {}
    b_bh = baseline.get("bh") or {}
    s_bh = stressed.get("bh") or {}
    b_fmc = (baseline.get("mc") or {}).get("flip") or {}
    s_fmc = (stressed.get("mc") or {}).get("flip") or {}

    return db.sanitize_json(
        {
            "id": listing_id,
            "compute_ms": elapsed_ms,
            "baseline": baseline,
            "stressed": stressed,
            "deltas": {
                "final_score": _d(baseline.get("final_score"), stressed.get("final_score")),
                "flip_nfp": _d(b_flip.get("nfp"), s_flip.get("nfp")),
                "flip_margin_arv": _d(b_flip.get("margin_arv"), s_flip.get("margin_arv")),
                "flip_p_clear_hurdle": _d(b_fmc.get("p_clear_hurdle"), s_fmc.get("p_clear_hurdle")),
                "flip_p10_nfp": _d(b_fmc.get("nfp_p10"), s_fmc.get("nfp_p10")),
                "bh_cf_mo": _d(b_bh.get("cf_mo"), s_bh.get("cf_mo")),
                "bh_dscr_econ": _d(b_bh.get("dscr_econ"), s_bh.get("dscr_econ")),
                "bh_coc": _d(b_bh.get("coc"), s_bh.get("coc")),
                "verdict_changed": (
                    baseline.get("bucket") != stressed.get("bucket")
                    or baseline.get("best_track") != stressed.get("best_track")
                ),
            },
        }
    )


@app.post("/api/listings")
def create_listing(body: CreateListingRequest) -> Dict[str, Any]:
    payload = body.model_dump()
    payload["state"] = payload["state"].strip().upper()
    payload["zip"] = _normalize_zip(payload["zip"])
    db.upsert_listing(payload)
    data = db.get_or_compute_ranking(force_recompute=True)
    item = next((x for x in data["listings"] if x["id"] == payload["id"]), None)
    return {"listing": item, "summary": data["summary"], "top_3": data["top_3"]}


@app.post("/api/listings/upload-csv")
async def upload_csv(body: CsvUploadRequest) -> Dict[str, Any]:
    rows = _parse_csv_text(body.csv_text)
    imported = db.bulk_upsert_listings(rows, mode_op=body.mode)
    data = db.get_or_compute_ranking(force_recompute=True)
    return {
        "imported": imported,
        "total": data["summary"]["total"],
        "summary": data["summary"],
        "top_3": data["top_3"],
    }


@app.post("/api/listings/upload-csv-file")
async def upload_csv_file(
    file: UploadFile = File(...),
    mode: str = Query(default="append", pattern="^(append|replace)$"),
) -> Dict[str, Any]:
    raw_bytes = await file.read()
    try:
        csv_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        csv_text = raw_bytes.decode("latin-1")
    rows = _parse_csv_text(csv_text)
    imported = db.bulk_upsert_listings(rows, mode_op=mode)
    data = db.get_or_compute_ranking(force_recompute=True)
    return {
        "imported": imported,
        "total": data["summary"]["total"],
        "summary": data["summary"],
        "top_3": data["top_3"],
    }


@app.delete("/api/listings/{listing_id}")
def remove_listing(listing_id: str) -> Dict[str, Any]:
    deleted = db.delete_listing(listing_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Listing '{listing_id}' not found.")
    data = db.get_or_compute_ranking(force_recompute=True)
    return {"deleted": listing_id, "summary": data["summary"], "top_3": data["top_3"]}


@app.get("/api/assumptions")
def get_assumptions() -> Dict[str, Any]:
    return {
        "settings": db.get_settings(),
        "constants": {
            "bridge": {
                "ltc_purchase_pct": BRIDGE_LTC_P * 100,
                "max_arv_pct": BRIDGE_MAX_ARV * 100,
                "interest_rate_pct": BRIDGE_RATE * 100,
                "origination_pts_pct": BRIDGE_PTS * 100,
                "admin_fee": BRIDGE_FEE,
            },
            "permanent_loan": {
                "max_ltv_pct": PERM_LTV * 100,
                "interest_rate_pct": PERM_RATE * 100,
                "term_months": PERM_TERM_MO,
                "refi_closing_cost_pct": REFI_CC_PCT * 100,
            },
            "flip_resale": {
                "agent_commission_pct": COMM_PCT * 100,
                "seller_concessions_pct": CONC_PCT * 100,
                "bayesian_spread_prior_mean_pct": SPREAD_PRIOR_MEAN * 100,
                "bayesian_spread_prior_sd_pct": SPREAD_PRIOR_SD * 100,
            },
            "rental_opex": {
                "vacancy_pct": VAC_RATE * 100,
                "property_mgmt_egi_pct": PM_EGI_PCT * 100,
                "maintenance_gsr_pct": MAINT_GSR_PCT * 100,
                "capex_gsr_pct": CAPEX_GSR_PCT * 100,
                "leasing_gsr_pct": round(LEASE_GSR_PCT * 100, 2),
                "imputed_attached_hoa_mo": IMPUTED_TH_HOA,
                "zero_rehab_floor_psf": ZERO_REHAB_FLOOR_PSF,
            },
            "scoring_anchors": {
                "flip": [
                    {"pillar": "Margin / ARV", "lo": "10%", "hi": "26%", "weight": "30%"},
                    {"pillar": "EAR (+30d buffer)", "lo": "25%", "hi": "250%", "weight": "25%"},
                    {"pillar": "P(NFP >= Hurdle)", "lo": "10%", "hi": "85%", "weight": "45%"},
                ],
                "bh": [
                    {"pillar": "Cash-on-Cash", "lo": "4%", "hi": "14%", "weight": "35%"},
                    {"pillar": "P10 Econ DSCR", "lo": "0.90x", "hi": "1.35x", "weight": "30%"},
                    {"pillar": "5-Yr IRR (2% apprec)", "lo": "8%", "hi": "22%", "weight": "35%"},
                ],
                "brrrr": [
                    {"pillar": "Capital Recovery", "lo": "50%", "hi": "100%", "weight": "40%"},
                    {"pillar": "P10 Econ DSCR", "lo": "0.90x", "hi": "1.30x", "weight": "30%"},
                    {"pillar": "5-Yr IRR (2% apprec)", "lo": "10%", "hi": "26%", "weight": "30%"},
                ],
            },
        },
    }


@app.patch("/api/assumptions")
def patch_assumptions(body: AssumptionsPatch) -> Dict[str, Any]:
    db.update_settings(body.model_dump(exclude_none=True))
    return db.get_or_compute_ranking(force_recompute=True)


@app.get("/api/export.csv")
def export_csv() -> StreamingResponse:
    settings = db.get_settings()
    raw_rows = db.list_raw_listings()
    ranked = db.compute_ranked_records(raw_rows, settings)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, extrasaction="ignore")
    writer.writeheader()
    for rec in ranked:
        writer.writerow(_record_to_row(rec))
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="maya_ranked_deals.csv"'},
    )


@app.post("/api/reset-demo")
def reset_demo() -> Dict[str, Any]:
    return db.reset_to_seed()
