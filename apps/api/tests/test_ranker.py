#!/usr/bin/env python3
"""
test_ranker.py — Automated parity, dirty-CSV, unseen-state, IIA invariance,
and output-integrity verification suite for /Users/ksubedi1/maya-ranking/gemini-algorithm.
"""

from __future__ import annotations

import csv
import json
import math
import tempfile
from pathlib import Path

from engine import bayesian_shrink_arv, rank_properties
from market_data import load_valid_zctas, validate_residential_zip
from rank_properties import CSV_COLUMNS, load_csv_listings, write_ranked_csv

ROOT = Path(__file__).resolve().parent.parent
DATA_3 = ROOT / "data" / "sample_input_3.csv"
DATA_40 = ROOT / "data" / "sample_input_40.csv"
DATA_PROPS = ROOT / "data" / "properties.csv"
OUT_3 = ROOT / "output" / "ranked_sample_3.csv"
OUT_40 = ROOT / "output" / "ranked_sample_40.csv"
OUT_PROPS = ROOT / "output" / "properties_ranked.csv"
REF_JSON = Path("/Users/ksubedi1/.gemini/antigravity/scratch/maya-deal-ranker/results/verified_metrics.json")

BAD_CELL_TOKENS = {"none", "nan", "inf", "-inf", "infinity", "-infinity"}


def assert_clean_csv(csv_path: Path, expected_rows: int) -> list[dict[str, str]]:
    assert csv_path.is_file(), f"Missing output CSV: {csv_path}"
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == CSV_COLUMNS, f"Header mismatch in {csv_path}"
        rows = list(reader)
    assert len(rows) == expected_rows, f"Expected {expected_rows} rows, got {len(rows)}"
    for i, row in enumerate(rows, start=1):
        assert int(row["rank_overall"]) == i, f"Bad rank_overall at row {i}: {row['rank_overall']}"
        for col, val in row.items():
            assert val.strip().lower() not in BAD_CELL_TOKENS, f"Bad token {val!r} in {csv_path.name} row {i} col {col}"
    return rows


def test_sample_3_csv() -> None:
    rows = assert_clean_csv(OUT_3, 3)
    assert rows[0]["id"] == "P001"
    assert rows[0]["decision_bucket"] == "PASS"
    assert rows[0]["eligible_rank"] == "1"
    assert rows[0]["conditional_pick"] == "True"
    assert rows[0]["is_top_3"] == "True"
    assert {rows[1]["id"], rows[2]["id"]} == {"P002", "P003"}
    for q_row in rows[1:]:
        assert q_row["decision_bucket"] == "QUARANTINED"
        assert q_row["eligible_rank"] == ""
        assert q_row["is_top_3"] == "False"
        assert "NON_RESIDENTIAL_ZIP" in q_row["quarantine_reasons"]
        # Pre-fix diagnostic metrics must still be populated
        assert q_row["flip_net_profit"] != ""
        assert q_row["bh_monthly_cf"] != ""
    p002 = next(r for r in rows if r["id"] == "P002")
    assert "Hidden upside" in p002["rank_explanation"]
    p003 = next(r for r in rows if r["id"] == "P003")
    assert p003["hoa_imputed"] == "True" and float(p003["hoa_monthly_used"]) == 250.0
    print("[PASS] test_sample_3_csv — P001 #1 PASS [CONDITIONAL], P002/P003 QUARANTINED w/ diagnostics")


def test_sample_40_v2() -> None:
    rows = assert_clean_csv(OUT_40, 40)
    buckets = {"PASS": 0, "WATCHLIST": 0, "REJECTED": 0, "QUARANTINED": 0}
    for r in rows:
        buckets[r["decision_bucket"]] += 1
    assert buckets == {"PASS": 14, "WATCHLIST": 3, "REJECTED": 15, "QUARANTINED": 8}, f"Bucket mismatch: {buckets}"

    # Verify v2 Top 3 + #4 + key tracks + new v2 CSV columns populated cleanly
    by_id = {r["id"]: r for r in rows}
    assert [r["id"] for r in rows[:4]] == ["P010", "P007", "P013", "P012"], [r["id"] for r in rows[:4]]
    assert rows[0]["is_top_3"] == "True" and rows[2]["is_top_3"] == "True" and rows[3]["is_top_3"] == "False"
    assert by_id["P010"]["brrrr_status_badge"] == "FULL_RECOVERY"
    assert by_id["P011"]["brrrr_uncon_75_badge"] == "CASH_OUT_TRAP"
    assert by_id["P011"]["brrrr_passed"] == "False"
    assert by_id["P033"]["passing_tracks"] == "bh"
    assert by_id["P033"]["flip_p_clear_hurdle_pct"] == ""  # missing ARV -> blank, no NaN/None
    assert by_id["P033"]["flip_arv_shrunk"] == ""
    assert by_id["P034"]["passing_tracks"] == "flip"
    assert float(by_id["P012"]["flip_p_clear_hurdle_pct"]) > 0.0
    assert float(by_id["P012"]["flip_arv_shrunk"]) <= float(by_id["P012"]["arv_estimate"])
    assert "Margin " in by_id["P012"]["score_breakdown"] and "P_clear " in by_id["P012"]["score_breakdown"]
    assert [r["id"] for r in rows if r["decision_bucket"] == "WATCHLIST"] == ["P014", "P015", "P016"]

    # Confirm unchanged BH/BRRRR tracks still match v1 reference JSON exactly (if present)
    if REF_JSON.is_file():
        ref = json.loads(REF_JSON.read_text(encoding="utf-8"))
        max_bh_diff = 0.0
        for pid, rp in ref["properties"].items():
            best_t = rp["evaluation"]["best_track"]
            if best_t in ("bh", "brrrr") and not rp["data_quality"]["quarantined"]:
                ref_s = rp["evaluation"]["best_s_adj"]
                got_s = float(by_id[pid][f"{best_t}_score_adj"])
                diff = abs(got_s - ref_s)
                max_bh_diff = max(max_bh_diff, diff)
                assert diff <= 0.01, f"BH/BRRRR drift on {pid} ({best_t}): got {got_s}, ref {ref_s}"
        print(f"[PASS] test_sample_40_v2 — 14|3|15|8 funnel, v2 Top 3 P010/P007/P013, BH/BRRRR max |Δ|={max_bh_diff:.6f}")
    else:
        print("[PASS] test_sample_40_v2 — 14|3|15|8 funnel, v2 Top 3 P010/P007/P013 (ref JSON skipped)")


def test_dirty_csv_and_unseen_states() -> None:
    dirty_csv = (
        "\ufeffid,address,city,state,zip,property_type,beds,baths,sqft,year_built,lot_sqft,"
        "list_price,arv_estimate,repair_estimate,rent_estimate_monthly,days_listed,status,source,hoa_monthly\n"
        'D01,"100 Beacon St",Boston,MA,2108,Condo,2,2,"1,100",1925,,"$420,000","$560,000","$45,000","$3,600",12,Active,MLS Direct,380\n'
        'D02,"200 Camelback Rd",Phoenix,AZ,85016,Single Family,3,2,1650,1995,6200,"$215,000",N/A,"$20,000","$2,400",20,Active,MLS Direct,\n'
        'D03,"300 Colfax Ave",Denver,CO,80203,Townhouse,3,2,1800,2004,3500,"$290,000","$430,000","$35,000",,15,Active,Partner Feed,\n'
        'D04,"400 Pike St",Seattle,WA,98101,Single Family,3,2,1700,,5000,"$500,000","$720,000","$60,000","$3,900",50,Active,Wholesaler Email,\n'
        'D05,"500 Mystery Ln",Nowhere,XX,76114,Single Family,3,2,1500,1985,5500,"$120,000","$210,000","$25,000","$1,850",5,Active,MLS Direct,\n'
        'D06,"600 Bad Zip",Austin,TX,00000,Single Family,3,2,1600,1990,6000,"$200,000","$320,000","$30,000","$2,100",10,Active,MLS Direct,\n'
        'D07,"700 PO Box Boston",Boston,MA,2101,Condo,2,2,1100,1990,0,"$420,000","$560,000","$45,000","$3,600",12,Active,MLS Direct,380\n'
        'D08,"800 Fake Zip",Nowhere,TX,99999,Single Family,3,2,1600,1990,6000,"$200,000","$320,000","$30,000","$2,100",10,Active,MLS Direct,\n'
    )
    with tempfile.TemporaryDirectory() as tmp:
        inp = Path(tmp) / "dirty.csv"
        out = Path(tmp) / "dirty_ranked.csv"
        inp.write_text(dirty_csv, encoding="utf-8")
        listings = load_csv_listings(inp)
        assert listings[0]["zip"] == "02108", f"Leading zero lost: {listings[0]['zip']}"
        assert listings[6]["zip"] == "02101", f"Leading zero lost on PO-Box ZIP: {listings[6]['zip']}"
        assert listings[0]["list_price"] == 420_000.0
        assert listings[1]["arv_estimate"] is None
        assert listings[2]["rent_estimate_monthly"] is None
        assert listings[3]["year_built"] is None
        records = rank_properties(listings, n_mc=1000, seed=42)
        write_ranked_csv(records, out)
        rows = assert_clean_csv(out, 8)
        by_id = {r["id"]: r for r in rows}
        assert by_id["D01"]["market_lookup_tier"] == "STATE_DEFAULT"
        assert by_id["D01"]["decision_bucket"] != "QUARANTINED"
        assert by_id["D01"]["hoa_imputed"] == "False" and float(by_id["D01"]["hoa_monthly_used"]) == 380.0
        assert by_id["D02"]["market_lookup_tier"] == "STATE_DEFAULT"
        assert "ARV_MISSING" in by_id["D02"]["data_flags"]
        assert "RENT_MISSING" in by_id["D03"]["data_flags"]
        assert by_id["D03"]["hoa_imputed"] == "True"
        assert "YEAR_BUILT_MISSING" in by_id["D04"]["data_flags"]
        assert by_id["D05"]["market_lookup_tier"] == "NATIONAL_DEFAULT"
        assert by_id["D05"]["decision_bucket"] != "QUARANTINED"
        assert by_id["D06"]["decision_bucket"] == "QUARANTINED"
        assert "INVALID_ZIP:00000" in by_id["D06"]["quarantine_reasons"]
        assert by_id["D07"]["decision_bucket"] == "QUARANTINED"
        assert "NON_ZCTA_ZIP:02101" in by_id["D07"]["quarantine_reasons"]
        assert by_id["D08"]["decision_bucket"] == "QUARANTINED"
        assert "NON_ZCTA_ZIP:99999" in by_id["D08"]["quarantine_reasons"]
    print("[PASS] test_dirty_csv_and_unseen_states — BOM, currency, N/A, leading-zero ZIP, 50-state/national fallbacks & NON_ZCTA_ZIP")


def test_full_2026_zcta_master() -> None:
    zctas, meta = load_valid_zctas()
    assert meta.get("loaded") is True and len(zctas) == 33_791, f"Bad ZCTA master: {meta}"
    for ok_z in ("76114", "02108", "75236", "30354", "28208"):
        ok, reason, loaded = validate_residential_zip(ok_z)
        assert ok and reason is None and loaded, f"Valid ZCTA rejected: {ok_z} ({reason})"
    for bad_z in ("30353", "76147", "75221", "02101", "30361", "38174", "64148", "46291", "76191", "99999"):
        ok, reason, loaded = validate_residential_zip(bad_z)
        assert (not ok) and reason is not None and loaded, f"Non-residential ZIP slipped through: {bad_z}"
    print(f"[PASS] test_full_2026_zcta_master — {len(zctas):,} official 2026 Census ZCTAs loaded; all PO-Box/non-ZCTA ZIPs blocked")


def test_iia_rank_reversal_invariance() -> None:
    base = load_csv_listings(DATA_40)
    r_base = rank_properties(base, n_mc=1000, seed=42)
    base_scores = {r["prop"]["id"]: r["best_s_adj"] for r in r_base if r["bucket"] == "PASS"}

    outliers = [
        {"id": "OUT1", "address": "1 Billionaire Way", "city": "Charlotte", "state": "NC", "zip": "28205",
         "property_type": "Single Family", "beds": 5, "baths": 5, "sqft": 6000, "year_built": 2022, "lot_sqft": 20000,
         "list_price": 1_000_000.0, "arv_estimate": 3_500_000.0, "repair_estimate": 100_000.0,
         "rent_estimate_monthly": 25_000.0, "days_listed": 1, "status": "Active", "source": "MLS Direct"},
        {"id": "OUT2", "address": "2 Junk Pit", "city": "Fort Worth", "state": "TX", "zip": "76114",
         "property_type": "Single Family", "beds": 2, "baths": 1, "sqft": 900, "year_built": 1950, "lot_sqft": 3000,
         "list_price": 300_000.0, "arv_estimate": 120_000.0, "repair_estimate": 150_000.0,
         "rent_estimate_monthly": 400.0, "days_listed": 200, "status": "Active", "source": "Partner Feed"},
        {"id": "OUT3", "address": "3 Cheap Gem", "city": "Atlanta", "state": "GA", "zip": "30318",
         "property_type": "Single Family", "beds": 3, "baths": 2, "sqft": 1500, "year_built": 2010, "lot_sqft": 5000,
         "list_price": 10_000.0, "arv_estimate": 500_000.0, "repair_estimate": 5_000.0,
         "rent_estimate_monthly": 6_000.0, "days_listed": 2, "status": "Active", "source": "MLS Direct"},
    ]
    r_aug = rank_properties(base + outliers, n_mc=1000, seed=42)
    aug_scores = {r["prop"]["id"]: r["best_s_adj"] for r in r_aug if r["prop"]["id"] in base_scores}
    max_delta = max(abs(aug_scores[pid] - base_scores[pid]) for pid in base_scores)
    assert max_delta == 0.0, f"IIA violation detected! max |ΔS_adj| = {max_delta}"
    print(f"[PASS] test_iia_rank_reversal_invariance — max |ΔS_adj| = {max_delta:.12f} across 3 extreme outliers")


def test_all_cash_mode_no_crash() -> None:
    listings = load_csv_listings(DATA_3)
    recs = rank_properties(listings, n_mc=500, seed=42, levered=False)
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "cash.csv"
        write_ranked_csv(recs, out)
        rows = assert_clean_csv(out, 3)
        p001 = next(r for r in rows if r["id"] == "P001")
        assert p001["bh_dscr_econ"] == "" and p001["bh_dscr_lender"] == ""
        assert float(p001["flip_net_profit"]) == float(p001["flip_all_cash_nfp"])
    print("[PASS] test_all_cash_mode_no_crash — All-cash toggle cleanly disables DSCR & matches unlevered NFP")


def test_v2_bayesian_shrinkage_and_scale_invariance() -> None:
    # Unit checks on one-sided shrinkage helper
    assert bayesian_shrink_arv(200_000, 20_000, 240_000, 0.08) == 240_000.0  # s_obs < 0.17: untouched
    assert bayesian_shrink_arv(200_000, 20_000, 190_000, 0.08) == 190_000.0  # overpriced: untouched
    shrunk_clean = bayesian_shrink_arv(150_000, 20_000, 300_000, 0.08, verified=False)
    shrunk_noisy = bayesian_shrink_arv(150_000, 20_000, 300_000, 0.12, verified=False)
    assert shrunk_noisy < shrunk_clean < 300_000.0
    assert bayesian_shrink_arv(150_000, 20_000, 300_000, 0.05, verified=True) == 300_000.0
    # Monotonicity in ARV
    grid = [bayesian_shrink_arv(150_000, 20_000, a, 0.12) for a in (180_000, 220_000, 280_000, 400_000)]
    assert all(grid[i] < grid[i + 1] for i in range(len(grid) - 1)), f"Non-monotonic shrinkage: {grid}"

    # Self-contained scale-invariance & thin-margin test: high-margin smaller flip beats thin-margin jumbo flip
    synthetic = [
        {"id": "STRONG_SMALL", "address": "10 Oak St", "city": "Dallas", "state": "TX", "zip": "75236",
         "property_type": "Single Family", "beds": 3, "baths": 2, "sqft": 1600, "year_built": 2000, "lot_sqft": 6000,
         "list_price": 150_000.0, "arv_estimate": 260_000.0, "repair_estimate": 20_000.0,
         "rent_estimate_monthly": 1_800.0, "days_listed": 10, "status": "Active", "source": "MLS Direct"},
        {"id": "THIN_JUMBO", "address": "20 Oak St", "city": "Dallas", "state": "TX", "zip": "75236",
         "property_type": "Single Family", "beds": 4, "baths": 3, "sqft": 2400, "year_built": 2000, "lot_sqft": 7000,
         "list_price": 325_000.0, "arv_estimate": 500_000.0, "repair_estimate": 40_000.0,
         "rent_estimate_monthly": 2_800.0, "days_listed": 10, "status": "Active", "source": "MLS Direct"},
    ]
    recs = {r["prop"]["id"]: r for r in rank_properties(synthetic, n_mc=4000, seed=42)}
    assert recs["STRONG_SMALL"]["gates"]["flip"]["passed"] and recs["THIN_JUMBO"]["gates"]["flip"]["passed"]
    assert recs["STRONG_SMALL"]["flip"]["margin_arv"] > recs["THIN_JUMBO"]["flip"]["margin_arv"]
    assert recs["STRONG_SMALL"]["scores"]["flip"]["s_adj"] > recs["THIN_JUMBO"]["scores"]["flip"]["s_adj"], (
        f"Expected STRONG_SMALL ({recs['STRONG_SMALL']['scores']['flip']['s_adj']}) "
        f"> THIN_JUMBO ({recs['THIN_JUMBO']['scores']['flip']['s_adj']})"
    )

    # Also verify exact n_mc == 0 deterministic fallback executes cleanly without NaN
    recs_det = rank_properties(synthetic, n_mc=0, seed=42)
    for r in recs_det:
        assert not math.isnan(r["scores"]["flip"]["s_adj"])
        assert 0.0 <= r["scores"]["flip"]["p_clear_hurdle"] <= 1.0

    # Verify properties.csv (when present): P004 and P011 outrank thin-margin P007 overall AND on Flip track
    if DATA_PROPS.is_file() and OUT_PROPS.is_file():
        prows = assert_clean_csv(OUT_PROPS, 30)
        pby = {r["id"]: r for r in prows}
        for pid in ("P004", "P011"):
            assert int(pby[pid]["eligible_rank"]) < int(pby["P007"]["eligible_rank"]), (
                f"Expected {pid} rank ({pby[pid]['eligible_rank']}) < P007 ({pby['P007']['eligible_rank']})"
            )
            assert float(pby[pid]["flip_score_adj"]) > float(pby["P007"]["flip_score_adj"]), (
                f"Expected {pid} flip_S ({pby[pid]['flip_score_adj']}) > P007 ({pby['P007']['flip_score_adj']})"
            )
        print(
            "[PASS] test_v2_bayesian_shrinkage_and_scale_invariance — "
            f"P004 #{pby['P004']['eligible_rank']} (flip {pby['P004']['flip_score_adj']}) & "
            f"P011 #{pby['P011']['eligible_rank']} (flip {pby['P011']['flip_score_adj']}) "
            f"outrank P007 #{pby['P007']['eligible_rank']} (flip {pby['P007']['flip_score_adj']})"
        )
    else:
        print("[PASS] test_v2_bayesian_shrinkage_and_scale_invariance — synthetic checks passed")


def test_v2_verified_overrides_and_stale_new() -> None:
    # CSV round-trip with optional verified_arv, verified_rent, and New+DOM>30
    csv_text = (
        "id,address,city,state,zip,property_type,beds,baths,sqft,year_built,lot_sqft,"
        "list_price,arv_estimate,repair_estimate,rent_estimate_monthly,days_listed,status,source,"
        "verified_arv,verified_rent\n"
        "V_BASE,100 Main St,Dallas,TX,75236,Single Family,3,2,1800,2000,6000,"
        "170000,290000,25000,3200,45,New,Partner Feed,,\n"
        "V_VER,101 Main St,Dallas,TX,75236,Single Family,3,2,1800,2000,6000,"
        "170000,290000,25000,3200,45,New,Partner Feed,290000,3200\n"
        "V_LOW_ARV,102 Main St,Dallas,TX,75236,Single Family,3,2,3000,2000,6000,"
        "100000,150000,20000,2000,10,New,Partner Feed,150000,\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        inp = Path(tmp) / "verified.csv"
        out = Path(tmp) / "verified_ranked.csv"
        inp.write_text(csv_text, encoding="utf-8")
        listings = load_csv_listings(inp)
        # Ensure identical CRC32 seed for strict uncertainty comparison
        b_prop = dict(listings[0], id="SAME_ID")
        v_prop = dict(listings[1], id="SAME_ID")
        low_prop = listings[2]
        r_base = rank_properties([b_prop], n_mc=4000, seed=42)[0]
        r_ver = rank_properties([v_prop], n_mc=4000, seed=42)[0]
        r_low = rank_properties([low_prop], n_mc=1000, seed=42)[0]

        # NEW_STATUS_STALE triggers when status=='New' and days_listed > 30, not when <= 30
        assert "NEW_STATUS_STALE" in r_base["dq"]["flag_codes"]
        assert "NEW_STATUS_STALE" in r_ver["dq"]["flag_codes"]
        assert "NEW_STATUS_STALE" not in r_low["dq"]["flag_codes"]

        # verified_arv suppresses shrinkage & tightens Flip spread (higher P(clear), tighter P90-P10, higher C)
        assert r_base["mc"]["flip"]["arv_post_shrinkage"] < 290_000.0
        assert r_ver["mc"]["flip"]["arv_post_shrinkage"] == 290_000.0
        assert r_ver["mc"]["flip"]["p_clear_hurdle"] > r_base["mc"]["flip"]["p_clear_hurdle"]
        base_width = r_base["mc"]["flip"]["nfp_p90"] - r_base["mc"]["flip"]["nfp_p10"]
        ver_width = r_ver["mc"]["flip"]["nfp_p90"] - r_ver["mc"]["flip"]["nfp_p10"]
        assert ver_width < base_width, f"Expected verified spread {ver_width} < base {base_width}"

        # verified_rent suppresses RENT_OUTLIER_HIGH & tightens BH CF spread
        assert "RENT_OUTLIER_HIGH" in r_base["dq"]["flag_codes"]
        assert "RENT_OUTLIER_HIGH" not in r_ver["dq"]["flag_codes"]
        base_rw = r_base["mc"]["bh"]["cf_mo_p90"] - r_base["mc"]["bh"]["cf_mo_p10"]
        ver_rw = r_ver["mc"]["bh"]["cf_mo_p90"] - r_ver["mc"]["bh"]["cf_mo_p10"]
        assert ver_rw < base_rw, f"Expected verified rent spread {ver_rw} < base {base_rw}"

        # Source penalty softened & ARV_OUTLIER_LOW suppressed on verified ARV
        assert r_ver["dq"]["confidence_C"] > r_base["dq"]["confidence_C"]
        assert "ARV_OUTLIER_LOW" not in r_low["dq"]["flag_codes"]
        base_src_pi = next(f["pi"] for f in r_base["dq"]["flags"] if f["code"] == "SRC_UNVERIFIED_FEED")
        ver_src_pi = next(f["pi"] for f in r_ver["dq"]["flags"] if f["code"] == "SRC_UNVERIFIED_FEED")
        assert ver_src_pi < base_src_pi

        # Verify output CSV stays leak-free
        write_ranked_csv(rank_properties(listings, n_mc=500, seed=42), out)
        assert_clean_csv(out, 3)

    print(
        "[PASS] test_v2_verified_overrides_and_stale_new — "
        f"P(clear) {r_base['mc']['flip']['p_clear_hurdle']*100:.1f}% -> {r_ver['mc']['flip']['p_clear_hurdle']*100:.1f}%, "
        f"Flip P90-P10 ${base_width:,.0f} -> ${ver_width:,.0f}, Rent CF P90-P10 ${base_rw:,.0f} -> ${ver_rw:,.0f}"
    )


def main() -> int:
    test_full_2026_zcta_master()
    test_sample_3_csv()
    test_sample_40_v2()
    test_dirty_csv_and_unseen_states()
    test_iia_rank_reversal_invariance()
    test_all_cash_mode_no_crash()
    test_v2_bayesian_shrinkage_and_scale_invariance()
    test_v2_verified_overrides_and_stale_new()
    print("\nALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
