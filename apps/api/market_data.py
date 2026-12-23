"""
market_data.py — Non-homestead market tax, transfer, mortgage/intangible tax,
DP-3 insurance, closing costs, FY2026 HUD FMR/SAFMR benchmarks, and USPS
non-residential ZIP registry for Maya's real estate deal-ranking algorithm.

Resolution ladder (zero silent KeyErrors):
  1. CITY_LOOKUP      (pi = 0.00) — exact statutory city/county stacks
  2. STATE_DEFAULT    (pi = 0.05) — all 50 US states + DC non-homestead defaults
  3. NATIONAL_DEFAULT (pi = 0.08) — safe fallback for unknown/missing states
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

REFERENCE_DIR = Path(__file__).resolve().parent / "reference"
ZCTA_FILE = REFERENCE_DIR / "zcta_2026.txt"
ZCTA_META_FILE = REFERENCE_DIR / "zcta_metadata.json"

_ZCTA_CACHE: Optional[Tuple[frozenset[str], Dict[str, Any]]] = None

# Known USPS PO-Box / Unique / institutional / no-ZCTA ZIPs verified in audit
NON_RESIDENTIAL_ZIPS: Dict[str, str] = {
    "30353": "Atlanta GA PO-Box / unique lockbox ZIP (no Census ZCTA; inside 30354)",
    "76147": "Fort Worth TX PO-Box / institutional ZIP (no Census ZCTA; near 76107)",
    "75221": "Dallas TX PO-Box-only ZIP (no Census ZCTA; downtown PO Box facility)",
}

# Verified non-homestead market parameters (exact statutory parity with verify_ranking.py)
CITY_MARKET_PARAMS: Dict[Tuple[str, str], Dict[str, Any]] = {
    ("fort worth", "TX"): {
        "county": "Tarrant / FWISD",
        "tax_rate": 0.02227049,
        "xfer_sell_pct": 0.0,           # TX Const. Art. VIII § 29 prohibits transfer tax
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": True,           # TDI Mar 1, 2026 Order No. 2025-9697
        "buy_fixed": 1200.0,
        "buy_pct": 0.0060,
        "sell_fixed": 700.0,
        "ins_rate_sfr": 0.0070,
        "ins_min_sfr": 1500.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 2273.0,              # FY2026 FW-Arlington metro FMR
        "zip_safmr": {"76114": {2: 1450.0, 3: 1910.0}},  # FWHS 2026 SAFMR
        "min_arv_psf": 90.0,
    },
    ("dallas", "TX"): {
        "county": "Dallas / DISD (pre-fix)",
        "tax_rate": 0.0215,
        "xfer_sell_pct": 0.0,
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": True,
        "buy_fixed": 1200.0,
        "buy_pct": 0.0060,
        "sell_fixed": 700.0,
        "ins_rate_sfr": 0.0070,
        "ins_min_sfr": 1500.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 2273.0,
        "zip_safmr": {},
        "min_arv_psf": 100.0,
    },
    ("atlanta", "GA"): {
        "county": "Fulton / CoA / APS",
        "tax_rate": 0.0163636,          # 40.909 mills x 40% (9.039 Fulton + 11.370 CoA + 20.500 APS)
        "xfer_sell_pct": 0.0010,        # O.C.G.A. § 48-6-1, SELL-SIDE ONLY
        "mort_tax_pct": 0.0030,         # $1.50/$500, O.C.G.A. § 48-6-61
        "mort_tax_min_months": 63,      # GA HB 586 eff. July 1, 2025: >62 mo only (bridge exempt)
        "mort_tax_round_500": True,
        "tdi_tx_title": False,
        "buy_fixed": 1600.0,
        "buy_pct": 0.0065,              # Title/attorney only (no transfer tax on buy)
        "sell_fixed": 800.0,
        "ins_rate_sfr": 0.0055,
        "ins_min_sfr": 1200.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 2150.0,              # FY2026 ATL metro baseline (4BR ~$2,550)
        "fmr_by_beds": {4: 2550.0},
        "zip_safmr": {},
        "min_arv_psf": 110.0,
    },
    ("charlotte", "NC"): {
        "county": "Mecklenburg / CoC",
        "tax_rate": 0.007857,           # $0.4927 county + $0.2930 city per $100
        "xfer_sell_pct": 0.0020,        # N.C.G.S. § 105-228.30 excise tax ($1/$500, seller)
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": False,
        "buy_fixed": 1400.0,
        "buy_pct": 0.0060,
        "sell_fixed": 750.0,
        "ins_rate_sfr": 0.0050,
        "ins_min_sfr": 1200.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 2179.0,              # FY2026 HUD FMR
        "zip_safmr": {},
        "min_arv_psf": 110.0,
    },
    ("columbus", "OH"): {
        "county": "Franklin / CCS",
        "tax_rate": 0.0185,             # Non-homestead effective mid (1.48%-1.93%, no 2.5% rollback)
        "xfer_sell_pct": 0.0040,        # $3 county + $1 state per $1,000 conveyance fee
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": False,
        "buy_fixed": 1300.0,
        "buy_pct": 0.0060,
        "sell_fixed": 750.0,
        "ins_rate_sfr": 0.0055,
        "ins_min_sfr": 1200.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 1715.0,              # FY2026 HUD FMR
        "zip_safmr": {},
        "min_arv_psf": 85.0,
    },
    ("indianapolis", "IN"): {
        "county": "Marion (2% cap)",
        "tax_rate": 0.0200,             # IN Art. 10 § 1 constitutional 2% rental cap
        "xfer_sell_pct": 0.0,           # No IN real estate transfer tax
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": False,
        "buy_fixed": 1300.0,
        "buy_pct": 0.0060,
        "sell_fixed": 750.0,
        "ins_rate_sfr": 0.0055,
        "ins_min_sfr": 1200.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 1867.0,              # FY2026 HUD FMR baseline
        "zip_safmr": {},
        "min_arv_psf": 80.0,
    },
    ("jacksonville", "FL"): {
        "county": "Duval (Urban)",
        "tax_rate": 0.0174,             # ~17.4 mills non-homestead
        "xfer_sell_pct": 0.0070,        # FL deed doc stamp $0.70/$100
        "mort_tax_pct": 0.0055,         # FL $0.35/$100 note stamp + 0.20% intangible (ALL mortgages)
        "mort_tax_min_months": 1,
        "tdi_tx_title": False,
        "buy_fixed": 1500.0,
        "buy_pct": 0.0065,
        "sell_fixed": 800.0,
        "ins_rate_sfr": 0.0095,         # FL wind/roof market
        "ins_min_sfr": 1800.0,
        "ins_rate_th": 0.0055,
        "ins_min_th": 1100.0,
        "fmr_3br": 2043.0,              # FY2026 HUD FMR
        "zip_safmr": {},
        "min_arv_psf": 95.0,
    },
    ("houston", "TX"): {
        "county": "Harris / HISD",
        "tax_rate": 0.0218,             # Non-homestead effective rate
        "xfer_sell_pct": 0.0,           # TX Const. Art. VIII § 29 prohibits transfer tax
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": True,           # TDI Mar 1, 2026 Order No. 2025-9697
        "buy_fixed": 1200.0,
        "buy_pct": 0.0060,
        "sell_fixed": 700.0,
        "ins_rate_sfr": 0.0075,
        "ins_min_sfr": 1600.0,
        "ins_rate_th": 0.0045,
        "ins_min_th": 950.0,
        "fmr_3br": 1960.0,
        "zip_safmr": {},
        "min_arv_psf": 95.0,
    },
    ("memphis", "TN"): {
        "county": "Shelby / Memphis",
        "tax_rate": 0.015225,           # 25% res. assessment x ~6.09 combined rate
        "xfer_sell_pct": 0.0037,        # TN deed transfer tax
        "mort_tax_pct": 0.00115,        # TN mortgage recordation tax
        "mort_tax_min_months": 1,
        "tdi_tx_title": False,
        "buy_fixed": 1300.0,
        "buy_pct": 0.0060,
        "sell_fixed": 750.0,
        "ins_rate_sfr": 0.0065,
        "ins_min_sfr": 1300.0,
        "ins_rate_th": 0.0040,
        "ins_min_th": 900.0,
        "fmr_3br": 1630.0,
        "zip_safmr": {},
        "min_arv_psf": 75.0,
    },
    ("kansas city", "MO"): {
        "county": "Jackson / KC",
        "tax_rate": 0.0160,             # 19% res. assessment x ~8.4% combined rate
        "xfer_sell_pct": 0.0,           # No MO transfer tax
        "mort_tax_pct": 0.0,
        "mort_tax_min_months": 9999,
        "tdi_tx_title": False,
        "buy_fixed": 1300.0,
        "buy_pct": 0.0060,
        "sell_fixed": 750.0,
        "ins_rate_sfr": 0.0070,
        "ins_min_sfr": 1400.0,
        "ins_rate_th": 0.0045,
        "ins_min_th": 950.0,
        "fmr_3br": 1780.0,
        "zip_safmr": {},
        "min_arv_psf": 85.0,
    },
}

BED_FMR_MULT: Dict[int, float] = {1: 0.78, 2: 0.87, 3: 1.00, 4: 1.16, 5: 1.30}


def _st(
    state_name: str,
    tax_rate: float,
    xfer_sell_pct: float,
    ins_rate_sfr: float,
    fmr_3br: float,
    min_arv_psf: float = 90.0,
    *,
    mort_tax_pct: float = 0.0,
    mort_tax_min_months: int = 9999,
    mort_tax_round_500: bool = False,
    tdi_tx_title: bool = False,
    buy_fixed: float = 1400.0,
    buy_pct: float = 0.0060,
    sell_fixed: float = 750.0,
    ins_min_sfr: float = 1300.0,
    ins_rate_th: float = 0.0040,
    ins_min_th: float = 950.0,
) -> Dict[str, Any]:
    return {
        "county": f"{state_name} (state non-homestead default)",
        "tax_rate": tax_rate,
        "xfer_sell_pct": xfer_sell_pct,
        "mort_tax_pct": mort_tax_pct,
        "mort_tax_min_months": mort_tax_min_months,
        "mort_tax_round_500": mort_tax_round_500,
        "tdi_tx_title": tdi_tx_title,
        "buy_fixed": buy_fixed,
        "buy_pct": buy_pct,
        "sell_fixed": sell_fixed,
        "ins_rate_sfr": ins_rate_sfr,
        "ins_min_sfr": ins_min_sfr,
        "ins_rate_th": ins_rate_th,
        "ins_min_th": ins_min_th,
        "fmr_3br": fmr_3br,
        "zip_safmr": {},
        "min_arv_psf": min_arv_psf,
    }


# All 50 U.S. states + DC non-homestead effective baseline defaults
STATE_FALLBACK_PARAMS: Dict[str, Dict[str, Any]] = {
    "AL": _st("Alabama", 0.0082, 0.0010, 0.0070, 1550.0, 80.0, mort_tax_pct=0.0015, mort_tax_min_months=1),
    "AK": _st("Alaska", 0.0125, 0.0000, 0.0055, 2200.0, 110.0),
    "AZ": _st("Arizona", 0.0075, 0.0000, 0.0050, 2250.0, 130.0),
    "AR": _st("Arkansas", 0.0072, 0.0033, 0.0075, 1450.0, 75.0),
    "CA": _st("California", 0.0115, 0.0011, 0.0055, 3150.0, 220.0, buy_fixed=1800.0, sell_fixed=1000.0),
    "CO": _st("Colorado", 0.0068, 0.0001, 0.0065, 2550.0, 150.0),
    "CT": _st("Connecticut", 0.0205, 0.0075, 0.0055, 2350.0, 130.0, buy_fixed=1800.0, buy_pct=0.0070),
    "DE": _st("Delaware", 0.0065, 0.0200, 0.0050, 2050.0, 120.0, buy_fixed=1600.0),
    "DC": _st("District of Columbia", 0.0085, 0.0145, 0.0050, 3050.0, 210.0, buy_fixed=2000.0, buy_pct=0.0075),
    "FL": _st("Florida", 0.0165, 0.0070, 0.0095, 2200.0, 110.0, mort_tax_pct=0.0055, mort_tax_min_months=1, buy_fixed=1500.0, buy_pct=0.0065, ins_min_sfr=1800.0, ins_rate_th=0.0055, ins_min_th=1100.0),
    "GA": _st("Georgia", 0.0140, 0.0010, 0.0055, 2050.0, 100.0, mort_tax_pct=0.0030, mort_tax_min_months=63, mort_tax_round_500=True, buy_fixed=1600.0, buy_pct=0.0065),
    "HI": _st("Hawaii", 0.0090, 0.0015, 0.0045, 3250.0, 280.0, buy_fixed=1800.0),
    "ID": _st("Idaho", 0.0085, 0.0000, 0.0045, 1950.0, 130.0),
    "IL": _st("Illinois", 0.0235, 0.0015, 0.0055, 2000.0, 95.0, buy_fixed=1600.0, buy_pct=0.0065),
    "IN": _st("Indiana", 0.0200, 0.0000, 0.0055, 1700.0, 80.0),
    "IA": _st("Iowa", 0.0175, 0.0016, 0.0065, 1550.0, 80.0),
    "KS": _st("Kansas", 0.0155, 0.0000, 0.0080, 1600.0, 80.0, ins_min_sfr=1500.0),
    "KY": _st("Kentucky", 0.0095, 0.0010, 0.0060, 1600.0, 80.0),
    "LA": _st("Louisiana", 0.0090, 0.0000, 0.0095, 1700.0, 85.0, ins_min_sfr=1800.0),
    "ME": _st("Maine", 0.0140, 0.0022, 0.0048, 1950.0, 110.0),
    "MD": _st("Maryland", 0.0120, 0.0050, 0.0050, 2350.0, 125.0, mort_tax_pct=0.0050, mort_tax_min_months=1, buy_fixed=1600.0, buy_pct=0.0065),
    "MA": _st("Massachusetts", 0.0135, 0.00456, 0.0050, 3050.0, 190.0, buy_fixed=1800.0, buy_pct=0.0065, sell_fixed=900.0),
    "MI": _st("Michigan", 0.0200, 0.0086, 0.0060, 1750.0, 80.0),
    "MN": _st("Minnesota", 0.0135, 0.0033, 0.0060, 2000.0, 110.0, mort_tax_pct=0.0023, mort_tax_min_months=1),
    "MS": _st("Mississippi", 0.0110, 0.0000, 0.0075, 1500.0, 75.0, ins_min_sfr=1500.0),
    "MO": _st("Missouri", 0.0110, 0.0000, 0.0070, 1650.0, 85.0, ins_min_sfr=1400.0),
    "MT": _st("Montana", 0.0090, 0.0000, 0.0055, 1900.0, 125.0),
    "NE": _st("Nebraska", 0.0185, 0.00225, 0.0075, 1650.0, 85.0, ins_min_sfr=1500.0),
    "NV": _st("Nevada", 0.0075, 0.0039, 0.0048, 2250.0, 140.0),
    "NH": _st("New Hampshire", 0.0205, 0.0075, 0.0045, 2200.0, 130.0),
    "NJ": _st("New Jersey", 0.0245, 0.0080, 0.0050, 2650.0, 150.0, buy_fixed=1800.0, buy_pct=0.0070),
    "NM": _st("New Mexico", 0.0085, 0.0000, 0.0055, 1750.0, 100.0),
    "NY": _st("New York", 0.0195, 0.0040, 0.0055, 2550.0, 140.0, mort_tax_pct=0.0100, mort_tax_min_months=1, buy_fixed=2000.0, buy_pct=0.0075, sell_fixed=1000.0),
    "NC": _st("North Carolina", 0.0088, 0.0020, 0.0050, 1950.0, 100.0),
    "ND": _st("North Dakota", 0.0110, 0.0000, 0.0065, 1550.0, 85.0),
    "OH": _st("Ohio", 0.0175, 0.0040, 0.0055, 1650.0, 80.0),
    "OK": _st("Oklahoma", 0.0105, 0.0015, 0.0095, 1600.0, 80.0, mort_tax_pct=0.0010, mort_tax_min_months=1, ins_min_sfr=1700.0),
    "OR": _st("Oregon", 0.0110, 0.0000, 0.0045, 2300.0, 145.0),
    "PA": _st("Pennsylvania", 0.0165, 0.0100, 0.0050, 1900.0, 95.0, buy_fixed=1600.0, buy_pct=0.0065),
    "RI": _st("Rhode Island", 0.0160, 0.0046, 0.0050, 2250.0, 140.0),
    "SC": _st("South Carolina", 0.0115, 0.0037, 0.0065, 1850.0, 95.0),
    "SD": _st("South Dakota", 0.0130, 0.0010, 0.0070, 1550.0, 85.0),
    "TN": _st("Tennessee", 0.0085, 0.0037, 0.0060, 1850.0, 95.0, mort_tax_pct=0.00115, mort_tax_min_months=1),
    "TX": _st("Texas", 0.0210, 0.0000, 0.0070, 2100.0, 90.0, tdi_tx_title=True, buy_fixed=1200.0, sell_fixed=700.0, ins_min_sfr=1500.0),
    "UT": _st("Utah", 0.0095, 0.0000, 0.0045, 2150.0, 140.0),
    "VT": _st("Vermont", 0.0200, 0.0125, 0.0048, 2100.0, 125.0),
    "VA": _st("Virginia", 0.0095, 0.0035, 0.0050, 2250.0, 115.0, mort_tax_pct=0.0025, mort_tax_min_months=1),
    "WA": _st("Washington", 0.0105, 0.0128, 0.0048, 2650.0, 165.0),
    "WV": _st("West Virginia", 0.0095, 0.0033, 0.0055, 1400.0, 70.0),
    "WI": _st("Wisconsin", 0.0185, 0.0030, 0.0050, 1700.0, 90.0),
    "WY": _st("Wyoming", 0.0065, 0.0000, 0.0055, 1650.0, 100.0),
}

NATIONAL_FALLBACK: Dict[str, Any] = _st(
    "U.S.",
    tax_rate=0.0150,
    xfer_sell_pct=0.0020,
    ins_rate_sfr=0.0060,
    fmr_3br=1950.0,
    min_arv_psf=85.0,
    ins_min_sfr=1400.0,
)


def resolve_market(prop: Dict[str, Any]) -> Tuple[Dict[str, Any], str]:
    """
    Resolve non-homestead market parameters for any U.S. property record.
    Returns (market_dict, lookup_tier) — never raises KeyError.
    """
    city = str(prop.get("city") or "").strip().lower()
    state = str(prop.get("state") or "").strip().upper()
    if (city, state) in CITY_MARKET_PARAMS:
        return CITY_MARKET_PARAMS[(city, state)], "CITY_LOOKUP"
    if state in STATE_FALLBACK_PARAMS:
        return STATE_FALLBACK_PARAMS[state], "STATE_DEFAULT"
    return NATIONAL_FALLBACK, "NATIONAL_DEFAULT"


def load_valid_zctas() -> Tuple[frozenset[str], Dict[str, Any]]:
    """Load and cache the offline 2026 U.S. Census ZCTA master list."""
    global _ZCTA_CACHE
    if _ZCTA_CACHE is not None:
        return _ZCTA_CACHE
    if not ZCTA_FILE.is_file():
        _ZCTA_CACHE = (frozenset(), {"loaded": False, "count": 0})
        return _ZCTA_CACHE
    codes = frozenset(
        ln.strip()
        for ln in ZCTA_FILE.read_text(encoding="utf-8").splitlines()
        if len(ln.strip()) == 5 and ln.strip().isdigit()
    )
    meta: Dict[str, Any] = {"loaded": bool(codes), "count": len(codes)}
    if ZCTA_META_FILE.is_file():
        try:
            meta.update(json.loads(ZCTA_META_FILE.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            pass
    _ZCTA_CACHE = (codes, meta)
    return _ZCTA_CACHE


def validate_residential_zip(zip_code: str, enforce_zcta: bool = True) -> Tuple[bool, Optional[str], bool]:
    """
    Validate a ZIP code against format checks, audited PO-Box registry, and the
    full U.S. Census ZCTA master list.

    Returns (is_valid, quarantine_reason, zcta_master_loaded).
    """
    z = str(zip_code or "").strip()
    valid_zctas, meta = load_valid_zctas()
    master_loaded = bool(meta.get("loaded"))

    if not re.fullmatch(r"\d{5}", z) or z == "00000":
        return False, f"INVALID_ZIP:{z or 'Blank'}", master_loaded
    if z in NON_RESIDENTIAL_ZIPS:
        return False, f"NON_RESIDENTIAL_ZIP:{z}", master_loaded
    if enforce_zcta and master_loaded and z not in valid_zctas:
        return False, f"NON_ZCTA_ZIP:{z}", master_loaded
    return True, None, master_loaded
