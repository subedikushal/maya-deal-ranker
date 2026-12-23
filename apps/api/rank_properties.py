#!/usr/bin/env python3
"""
rank_properties.py — Production CLI for Maya's Real Estate Deal-Ranking Algorithm.

Usage:
    python3 rank_properties.py <input.csv> [output.csv]
    python3 rank_properties.py -i data/sample_input_40.csv -o output/ranked_sample_40.csv
    python3 rank_properties.py data/sample_input_3.csv --all-cash --mc-trials 10000
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from engine import DEFAULT_N_MC, DEFAULT_SEED, rank_properties

NULL_TOKENS = {"", "null", "none", "na", "n/a", "nan", "-", "--"}

CSV_COLUMNS: List[str] = [
    # Summary & Ranking
    "rank_overall", "eligible_rank", "decision_bucket", "is_top_3", "conditional_pick",
    "id", "address", "city", "state", "zip", "property_type",
    "recommended_strategy", "passing_tracks", "final_score", "raw_strategy_score",
    "confidence_score", "confidence_multiplier",
    # Input Snapshot
    "beds", "baths", "sqft", "year_built", "lot_sqft",
    "list_price", "arv_estimate", "repair_estimate", "rent_estimate_monthly",
    "days_listed", "status", "source",
    # Flip Metrics
    "flip_passed", "flip_score_adj", "flip_net_profit", "flip_margin_arv_pct",
    "flip_peak_cash", "flip_coc_pct", "flip_ear_30d_pct", "flip_xirr_pct",
    "flip_all_cash_nfp", "flip_mao", "flip_req_discount_pct", "flip_hold_days",
    "flip_rehab_total", "flip_p10_nfp", "flip_p_loss_pct", "flip_cvar95_nfp",
    "flip_p_clear_hurdle_pct", "flip_p10_margin_arv_pct", "flip_arv_shrunk",
    "flip_be_arv", "flip_be_arv_cushion_pct", "flip_be_rehab_headroom",
    # Buy-and-Hold Metrics
    "bh_passed", "bh_score_adj", "bh_noi_econ", "bh_monthly_cf", "bh_coc_pct",
    "bh_cap_rate_all_in_pct", "bh_dscr_econ", "bh_dscr_lender", "bh_cash_needed",
    "bh_ber_pct", "bh_irr_5yr_pct", "bh_p10_monthly_cf", "bh_p10_dscr_econ",
    "bh_p_cf_neg_pct", "bh_cvar95_monthly_cf", "bh_be_rent", "bh_be_rent_cushion_pct",
    "bh_be_rate_pct",
    # BRRRR Metrics
    "brrrr_passed", "brrrr_score_adj", "brrrr_status_badge", "brrrr_uncon_75_badge",
    "brrrr_auto_ltv_pct", "brrrr_clid", "brrrr_surplus_cash_out", "brrrr_cap_recov_pct",
    "brrrr_monthly_cf", "brrrr_dscr_econ", "brrrr_dscr_lender", "brrrr_irr_5yr_pct",
    "brrrr_p10_monthly_cf", "brrrr_be_arv_clid0",
    # Provenance & Explainability
    "market_lookup_tier", "market_county", "tax_rate_pct", "hoa_monthly_used",
    "hoa_imputed", "fmr_benchmark_monthly", "rent_vs_fmr_pct",
    "quarantine_reasons", "data_flags", "score_breakdown", "rank_explanation",
]


def _parse_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip()
    if s.lower() in NULL_TOKENS:
        return None
    s = s.replace("$", "").replace(",", "").replace("%", "").strip()
    if s.lower() in NULL_TOKENS:
        return None
    try:
        x = float(s)
        return None if (math.isnan(x) or math.isinf(x)) else x
    except ValueError:
        return None


def _parse_int(val: Any) -> Optional[int]:
    f = _parse_float(val)
    return int(round(f)) if f is not None else None


def _normalize_zip(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if s.lower() in NULL_TOKENS:
        return ""
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    if re.fullmatch(r"\d{1,4}", s):
        s = s.zfill(5)
    return s


def _clean_str(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    return "" if s.lower() in ("null", "none", "nan") else s


def load_csv_listings(path: Path) -> List[Dict[str, Any]]:
    """Load any property CSV robustly (BOM-safe, formatted currency/NA-safe, leading-zero ZIP safe)."""
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f"Empty or headerless CSV: {path}")
        for idx, raw in enumerate(reader, start=1):
            norm = {str(k).strip().lower(): v for k, v in raw.items() if k is not None}
            prop: Dict[str, Any] = {
                "id": _clean_str(norm.get("id")) or f"ROW_{idx:03d}",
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
                "days_listed": _parse_int(norm.get("days_listed")),
                "status": _clean_str(norm.get("status")),
                "source": _clean_str(norm.get("source")),
            }
            # Optional enrichment & verified-comp override columns honored directly when present
            for opt_col in ("hoa_monthly", "taxes_annual", "insurance_annual", "verified_arv", "verified_rent"):
                if opt_col in norm:
                    v = _parse_float(norm.get(opt_col))
                    if v is not None:
                        prop[opt_col] = v
            if prop.get("verified_arv") is not None and prop["verified_arv"] > 0:
                prop["arv_estimate"] = prop["verified_arv"]
            if prop.get("verified_rent") is not None and prop["verified_rent"] > 0:
                prop["rent_estimate_monthly"] = prop["verified_rent"]
            rows.append(prop)
    return rows


def _fmt_num(val: Optional[float], digits: int = 2) -> Any:
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return ""
    return round(float(val), digits)


def _fmt_pct(val: Optional[float], digits: int = 2) -> Any:
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        return ""
    return round(float(val) * 100.0, digits)


def _record_to_row(r: Dict[str, Any]) -> Dict[str, Any]:
    p = r["prop"]
    dq = r["dq"]
    mc = r["mc"]
    fl = r["flip"]
    fc = r["flip_cash"]
    bh = r["bh"]
    br = r["brrrr"]
    be = r["breakevens"]
    m_fl = mc.get("flip") if mc else None
    m_bh = mc.get("bh") if mc else None
    m_br = mc.get("brrrr") if mc else None

    return {
        "rank_overall": r["rank_overall"],
        "eligible_rank": "" if r["eligible_rank"] is None else r["eligible_rank"],
        "decision_bucket": r["bucket"],
        "is_top_3": r["is_top_3"],
        "conditional_pick": r["conditional_pick"],
        "id": p.get("id", ""),
        "address": p.get("address", ""),
        "city": p.get("city", ""),
        "state": p.get("state", ""),
        "zip": p.get("zip", ""),
        "property_type": p.get("property_type", ""),
        "recommended_strategy": r["recommended_strategy"],
        "passing_tracks": "|".join(r["passing_tracks"]),
        "final_score": _fmt_num(r["final_score"], 2),
        "raw_strategy_score": _fmt_num(r["raw_strategy_score"], 2),
        "confidence_score": _fmt_num(dq["confidence_C"], 3),
        "confidence_multiplier": _fmt_num(dq["gamma"], 3),
        # Input Snapshot
        "beds": "" if p.get("beds") is None else (int(p["beds"]) if float(p["beds"]).is_integer() else p["beds"]),
        "baths": "" if p.get("baths") is None else (int(p["baths"]) if float(p["baths"]).is_integer() else p["baths"]),
        "sqft": _fmt_num(p.get("sqft"), 0),
        "year_built": "" if p.get("year_built") is None else p["year_built"],
        "lot_sqft": _fmt_num(p.get("lot_sqft"), 0),
        "list_price": _fmt_num(p.get("list_price"), 2),
        "arv_estimate": _fmt_num(p.get("arv_estimate"), 2),
        "repair_estimate": _fmt_num(p.get("repair_estimate"), 2),
        "rent_estimate_monthly": _fmt_num(p.get("rent_estimate_monthly"), 2),
        "days_listed": "" if p.get("days_listed") is None else p["days_listed"],
        "status": p.get("status", ""),
        "source": p.get("source", ""),
        # Flip
        "flip_passed": r["gates"]["flip"]["passed"] if "flip" in r["gates"] else "",
        "flip_score_adj": _fmt_num(r["scores"]["flip"]["s_adj"], 2) if "flip" in r["scores"] else "",
        "flip_net_profit": _fmt_num(fl["nfp"], 2) if fl else "",
        "flip_margin_arv_pct": _fmt_pct(fl["margin_arv"], 2) if fl else "",
        "flip_peak_cash": _fmt_num(fl["peak_cash"], 2) if fl else "",
        "flip_coc_pct": _fmt_pct(fl["coc"], 2) if fl else "",
        "flip_ear_30d_pct": _fmt_pct(fl["ear_30d"], 2) if fl else "",
        "flip_xirr_pct": _fmt_pct(fl["xirr"], 2) if fl else "",
        "flip_all_cash_nfp": _fmt_num(fc["nfp"], 2) if fc else "",
        "flip_mao": _fmt_num(fl["mao"], 2) if fl else "",
        "flip_req_discount_pct": _fmt_pct(fl["req_discount_pct"], 2) if fl else "",
        "flip_hold_days": _fmt_num(fl["d_hold"], 0) if fl else "",
        "flip_rehab_total": _fmt_num(fl["r_tot"], 2) if fl else "",
        "flip_p10_nfp": _fmt_num(m_fl["nfp_p10"], 2) if m_fl else "",
        "flip_p_loss_pct": _fmt_pct(m_fl["p_loss"], 2) if m_fl else "",
        "flip_cvar95_nfp": _fmt_num(m_fl["cvar95"], 2) if m_fl else "",
        "flip_p_clear_hurdle_pct": _fmt_pct(m_fl["p_clear_hurdle"], 2) if m_fl else "",
        "flip_p10_margin_arv_pct": _fmt_pct(m_fl["p10_margin_arv"], 2) if m_fl else "",
        "flip_arv_shrunk": _fmt_num(m_fl["arv_post_shrinkage"], 2) if m_fl else "",
        "flip_be_arv": _fmt_num(be["flip_be_arv"], 2),
        "flip_be_arv_cushion_pct": _fmt_pct(be["flip_be_arv_cushion_pct"], 2),
        "flip_be_rehab_headroom": _fmt_num(be["flip_be_rehab_headroom"], 2),
        # Buy-and-Hold
        "bh_passed": r["gates"]["bh"]["passed"] if "bh" in r["gates"] else "",
        "bh_score_adj": _fmt_num(r["scores"]["bh"]["s_adj"], 2) if "bh" in r["scores"] else "",
        "bh_noi_econ": _fmt_num(bh["opex"]["noi_econ"], 2) if bh else "",
        "bh_monthly_cf": _fmt_num(bh["cf_mo"], 2) if bh else "",
        "bh_coc_pct": _fmt_pct(bh["coc"], 2) if bh else "",
        "bh_cap_rate_all_in_pct": _fmt_pct(bh["cap_all_in"], 2) if bh else "",
        "bh_dscr_econ": _fmt_num(bh["dscr_econ"], 2) if bh else "",
        "bh_dscr_lender": _fmt_num(bh["dscr_lender"], 2) if bh else "",
        "bh_cash_needed": _fmt_num(bh["e0"], 2) if bh else "",
        "bh_ber_pct": _fmt_pct(bh["ber_exact"], 2) if bh else "",
        "bh_irr_5yr_pct": _fmt_pct(bh["irr_5yr"], 2) if bh else "",
        "bh_p10_monthly_cf": _fmt_num(m_bh["cf_mo_p10"], 2) if m_bh else "",
        "bh_p10_dscr_econ": _fmt_num(m_bh["dscr_econ_p10"], 2) if m_bh else "",
        "bh_p_cf_neg_pct": _fmt_pct(m_bh["p_cf_neg"], 2) if m_bh else "",
        "bh_cvar95_monthly_cf": _fmt_num(m_bh["cvar95_cf_mo"], 2) if m_bh else "",
        "bh_be_rent": _fmt_num(be["bh_be_rent"], 2),
        "bh_be_rent_cushion_pct": _fmt_pct(be["bh_be_rent_cushion_pct"], 2),
        "bh_be_rate_pct": _fmt_pct(be["bh_be_rate_pct"], 2),
        # BRRRR
        "brrrr_passed": r["gates"]["brrrr"]["passed"] if "brrrr" in r["gates"] else "",
        "brrrr_score_adj": _fmt_num(r["scores"]["brrrr"]["s_adj"], 2) if "brrrr" in r["scores"] else "",
        "brrrr_status_badge": br["status_badge"] if br else "",
        "brrrr_uncon_75_badge": br["unconstrained_75"]["status_badge"] if br else "",
        "brrrr_auto_ltv_pct": _fmt_pct(br["ltv_actual"], 2) if br else "",
        "brrrr_clid": _fmt_num(br["clid"], 2) if br else "",
        "brrrr_surplus_cash_out": _fmt_num(br["surplus"], 2) if br else "",
        "brrrr_cap_recov_pct": _fmt_pct(br["cap_recov_pct"], 2) if br else "",
        "brrrr_monthly_cf": _fmt_num(br["cf_mo"], 2) if br else "",
        "brrrr_dscr_econ": _fmt_num(br["dscr_econ"], 2) if br else "",
        "brrrr_dscr_lender": _fmt_num(br["dscr_lender"], 2) if br else "",
        "brrrr_irr_5yr_pct": _fmt_pct(br["irr_5yr"], 2) if br else "",
        "brrrr_p10_monthly_cf": _fmt_num(m_br["cf_mo_p10"], 2) if m_br else "",
        "brrrr_be_arv_clid0": _fmt_num(be["brrrr_be_arv_clid0"], 2),
        # Provenance & Explainability
        "market_lookup_tier": r["market_lookup_tier"],
        "market_county": r["market"]["county"],
        "tax_rate_pct": _fmt_pct(r["tax_rate_used"], 4),
        "hoa_monthly_used": _fmt_num(r["hoa_used"], 2),
        "hoa_imputed": r["hoa_imputed"],
        "fmr_benchmark_monthly": _fmt_num(dq["fmr_benchmark"], 2),
        "rent_vs_fmr_pct": _fmt_pct(dq["rent_vs_fmr_ratio"] - 1.0, 2) if dq["rent_vs_fmr_ratio"] is not None else "",
        "quarantine_reasons": "|".join(dq["quarantine_reasons"]),
        "data_flags": "|".join(dq["flag_codes"]),
        "score_breakdown": r["score_breakdown"],
        "rank_explanation": r["rank_explanation"],
    }


def write_ranked_csv(records: List[Dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for r in records:
            writer.writerow(_record_to_row(r))


def build_summary(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    counts = {"PASS": 0, "WATCHLIST": 0, "REJECTED": 0, "QUARANTINED": 0}
    for r in records:
        counts[r["bucket"]] += 1
    top3 = [
        {
            "rank": r["eligible_rank"],
            "id": r["prop"]["id"],
            "city": f"{r['prop']['city']}, {r['prop']['state']}",
            "strategy": r["recommended_strategy"],
            "score": round(r["final_score"], 2),
            "confidence": round(r["dq"]["confidence_C"], 3),
            "conditional": r["conditional_pick"],
            "explanation": r["rank_explanation"],
        }
        for r in records
        if r["is_top_3"]
    ]
    return {"total": len(records), "buckets": counts, "top_3": top3}


def print_summary(records: List[Dict[str, Any]], output_path: Path, levered: bool) -> None:
    s = build_summary(records)
    b = s["buckets"]
    basis = "Levered (85% P bridge / 75% LTV 30-yr @ 7.25%)" if levered else "All-Cash (Unlevered)"
    print(f"Maya Deal Ranker — {basis}")
    print(
        f"Funnel: {s['total']} in -> {b['PASS']} PASS | {b['WATCHLIST']} WATCHLIST | "
        f"{b['REJECTED']} REJECTED | {b['QUARANTINED']} QUARANTINED"
    )
    print(f"Output: {output_path}")
    if s["top_3"]:
        print("\nTop Picks:")
        for t in s["top_3"]:
            cond = " [CONDITIONAL]" if t["conditional"] else ""
            print(
                f"  #{t['rank']} {t['id']} ({t['city']}) | {t['strategy'].upper():<5} | "
                f"Score {t['score']:6.2f} | C={t['confidence']:.3f}{cond}"
            )
    else:
        print("\nTop Picks: None cleared Stage-1 gates (Empty-Inbox Honesty).")
    watch = [r for r in records if r["bucket"] == "WATCHLIST"]
    if watch:
        print("\nWatchlist (Stale DOM, Near MAO):")
        for r in watch:
            disc = (r["flip"]["req_discount_pct"] or 0.0) * 100.0 if r["flip"] else 0.0
            print(f"  - {r['prop']['id']} ({r['prop']['city']}, {r['prop']['state']}): DOM {r['prop']['days_listed']}d, {disc:.1f}% off MAO")
    quar = [r for r in records if r["bucket"] == "QUARANTINED"]
    if quar:
        print("\nQuarantined (Fix Input to Re-Score):")
        for r in quar:
            print(f"  - {r['prop']['id']}: {', '.join(r['dq']['quarantine_reasons'])}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Rank real estate investment CSV listings for Maya.")
    parser.add_argument("input_pos", nargs="?", help="Path to input CSV file")
    parser.add_argument("output_pos", nargs="?", help="Path to ranked output CSV file")
    parser.add_argument("-i", "--input", dest="input_flag", help="Path to input CSV file")
    parser.add_argument("-o", "--output", dest="output_flag", help="Path to ranked output CSV file")
    parser.add_argument("--mc-trials", type=int, default=DEFAULT_N_MC, help=f"Monte Carlo trials per property (default: {DEFAULT_N_MC})")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"RNG seed for deterministic CRN (default: {DEFAULT_SEED})")
    parser.add_argument("--all-cash", action="store_true", help="Evaluate on All-Cash (unlevered) basis instead of Levered default")
    parser.add_argument("--no-zcta-quarantine", action="store_true", help="Disable full Census ZCTA check (keeps format & audited PO-Box checks)")
    parser.add_argument("--summary-json", help="Optional path to save funnel/Top-3 summary JSON")
    parser.add_argument("--quiet", action="store_true", help="Suppress terminal summary output")
    args = parser.parse_args()

    input_str = args.input_flag or args.input_pos
    if not input_str:
        parser.error("Input CSV path is required (positional or -i/--input).")
    input_path = Path(input_str).expanduser().resolve()
    if not input_path.is_file():
        parser.error(f"Input CSV not found: {input_path}")

    output_str = args.output_flag or args.output_pos
    if output_str:
        output_path = Path(output_str).expanduser().resolve()
    else:
        output_path = input_path.with_name(f"{input_path.stem}_ranked.csv")

    listings = load_csv_listings(input_path)
    records = rank_properties(
        listings,
        n_mc=args.mc_trials,
        seed=args.seed,
        levered=(not args.all_cash),
        enforce_zcta=(not args.no_zcta_quarantine),
    )
    write_ranked_csv(records, output_path)

    if args.summary_json:
        sj_path = Path(args.summary_json).expanduser().resolve()
        sj_path.parent.mkdir(parents=True, exist_ok=True)
        sj_path.write_text(json.dumps(build_summary(records), indent=2), encoding="utf-8")

    if not args.quiet:
        print_summary(records, output_path, levered=(not args.all_cash))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
