"""
db.py — Persistent storage layer for DealLens (Maya's Investor Deal Ranker).

Uses Neon Postgres (via psycopg v3) whenever DATABASE_URL / POSTGRES_URL is set,
with per-operation autocommit connections so Vercel Fluid Compute never holds
stale closed SSL sockets.

Allows an isolated SQLite database strictly via TEST_SQLITE_PATH for hermetic
unit tests; fails loudly if neither is configured.
"""

from __future__ import annotations

import json
import math
import os
import sqlite3
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import psycopg
from psycopg.rows import dict_row

from engine import rank_properties
from rank_properties import load_csv_listings

API_DIR = Path(__file__).resolve().parent
SEED_CSV_PATH = API_DIR / "data" / "properties.csv"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "levered": True,
    "enforce_zcta": True,
    "n_mc": 2000,
    "seed": 42,
}

LISTING_COLUMNS: Tuple[str, ...] = (
    "id",
    "address",
    "city",
    "state",
    "zip",
    "property_type",
    "beds",
    "baths",
    "sqft",
    "year_built",
    "lot_sqft",
    "list_price",
    "arv_estimate",
    "repair_estimate",
    "rent_estimate_monthly",
    "days_listed",
    "status",
    "source",
    "hoa_monthly",
    "verified_arv",
    "verified_rent",
    "is_shortlisted",
    "notes",
)

_INIT_LOCK = threading.Lock()
_INITIALIZED_KEY: Optional[str] = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize_json(obj: Any) -> Any:
    """Recursively convert NaN/Inf floats to None and normalize numpy scalars."""
    if obj is None or isinstance(obj, (bool, str, int)):
        return obj
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if hasattr(obj, "item") and callable(obj.item):
        return sanitize_json(obj.item())
    if isinstance(obj, dict):
        return {str(k): sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_json(v) for v in obj]
    if isinstance(obj, set):
        return sorted(sanitize_json(v) for v in obj)
    return str(obj)


def get_backend_mode() -> Tuple[str, str]:
    """Return ('postgres', conninfo) or ('sqlite', path). Fail loudly if unconfigured."""
    pg_url = (
        os.environ.get("DATABASE_URL")
        or os.environ.get("DATABASE_URL_POOLED")
        or os.environ.get("POSTGRES_URL")
        or ""
    ).strip()
    if pg_url:
        return "postgres", pg_url

    sqlite_path = os.environ.get("TEST_SQLITE_PATH", "").strip()
    if sqlite_path:
        return "sqlite", sqlite_path

    raise RuntimeError(
        "DATABASE_URL is not set. Configure Neon Postgres DATABASE_URL "
        "(or TEST_SQLITE_PATH strictly for local pytest runs)."
    )


def _pg_connect(conninfo: str):
    return psycopg.connect(conninfo, autocommit=True, connect_timeout=10, row_factory=dict_row)


def _sqlite_connect(path: str):
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.isolation_level = None  # autocommit
    return conn


def _clean_num(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        f = float(val)
        return None if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return None


def _clean_int(val: Any) -> Optional[int]:
    f = _clean_num(val)
    return int(round(f)) if f is not None else None


def _load_seed_rows() -> List[Dict[str, Any]]:
    raw = load_csv_listings(SEED_CSV_PATH)
    rows: List[Dict[str, Any]] = []
    for p in raw:
        rows.append(
            {
                "id": str(p.get("id") or "").strip(),
                "address": str(p.get("address") or "").strip(),
                "city": str(p.get("city") or "").strip(),
                "state": str(p.get("state") or "").strip(),
                "zip": str(p.get("zip") or "").strip(),
                "property_type": str(p.get("property_type") or "Single Family").strip(),
                "beds": _clean_num(p.get("beds")),
                "baths": _clean_num(p.get("baths")),
                "sqft": _clean_num(p.get("sqft")),
                "year_built": _clean_int(p.get("year_built")),
                "lot_sqft": _clean_num(p.get("lot_sqft")),
                "list_price": _clean_num(p.get("list_price")),
                "arv_estimate": _clean_num(p.get("arv_estimate")),
                "repair_estimate": _clean_num(p.get("repair_estimate")),
                "rent_estimate_monthly": _clean_num(p.get("rent_estimate_monthly")),
                "days_listed": _clean_int(p.get("days_listed")) or 0,
                "status": str(p.get("status") or "Active").strip(),
                "source": str(p.get("source") or "Partner Feed").strip(),
                "hoa_monthly": _clean_num(p.get("hoa_monthly")),
                "verified_arv": _clean_num(p.get("verified_arv")),
                "verified_rent": _clean_num(p.get("verified_rent")),
                "is_shortlisted": False,
                "notes": "",
            }
        )
    return rows


def ensure_initialized(force: bool = False) -> str:
    """Create tables idempotently and seed 30 synthetic listings if empty."""
    global _INITIALIZED_KEY
    mode, target = get_backend_mode()
    init_key = f"{mode}:{target}"
    if not force and _INITIALIZED_KEY == init_key:
        return mode

    with _INIT_LOCK:
        if not force and _INITIALIZED_KEY == init_key:
            return mode

        if mode == "postgres":
            with _pg_connect(target) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS listings (
                            id TEXT PRIMARY KEY,
                            address TEXT NOT NULL DEFAULT '',
                            city TEXT NOT NULL DEFAULT '',
                            state TEXT NOT NULL DEFAULT '',
                            zip TEXT NOT NULL DEFAULT '',
                            property_type TEXT NOT NULL DEFAULT 'Single Family',
                            beds DOUBLE PRECISION,
                            baths DOUBLE PRECISION,
                            sqft DOUBLE PRECISION,
                            year_built INTEGER,
                            lot_sqft DOUBLE PRECISION,
                            list_price DOUBLE PRECISION,
                            arv_estimate DOUBLE PRECISION,
                            repair_estimate DOUBLE PRECISION,
                            rent_estimate_monthly DOUBLE PRECISION,
                            days_listed INTEGER DEFAULT 0,
                            status TEXT NOT NULL DEFAULT 'Active',
                            source TEXT NOT NULL DEFAULT 'Partner Feed',
                            hoa_monthly DOUBLE PRECISION,
                            verified_arv DOUBLE PRECISION,
                            verified_rent DOUBLE PRECISION,
                            is_shortlisted BOOLEAN NOT NULL DEFAULT FALSE,
                            notes TEXT NOT NULL DEFAULT '',
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                        """
                    )
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS app_settings (
                            key TEXT PRIMARY KEY,
                            value_json TEXT NOT NULL,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                        """
                    )
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS ranking_cache (
                            id INTEGER PRIMARY KEY,
                            cache_key TEXT NOT NULL,
                            payload_json TEXT NOT NULL,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                        """
                    )
                    cur.execute("SELECT COUNT(*) AS cnt FROM listings")
                    cnt = int(cur.fetchone()["cnt"])
                    if cnt == 0:
                        _insert_seed_pg(cur, _load_seed_rows())
                    cur.execute(
                        """
                        INSERT INTO app_settings (key, value_json, updated_at)
                        VALUES (%s, %s, NOW())
                        ON CONFLICT (key) DO NOTHING
                        """,
                        ("global", json.dumps(DEFAULT_SETTINGS)),
                    )
        else:
            Path(target).parent.mkdir(parents=True, exist_ok=True)
            conn = _sqlite_connect(target)
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS listings (
                        id TEXT PRIMARY KEY,
                        address TEXT NOT NULL DEFAULT '',
                        city TEXT NOT NULL DEFAULT '',
                        state TEXT NOT NULL DEFAULT '',
                        zip TEXT NOT NULL DEFAULT '',
                        property_type TEXT NOT NULL DEFAULT 'Single Family',
                        beds REAL,
                        baths REAL,
                        sqft REAL,
                        year_built INTEGER,
                        lot_sqft REAL,
                        list_price REAL,
                        arv_estimate REAL,
                        repair_estimate REAL,
                        rent_estimate_monthly REAL,
                        days_listed INTEGER DEFAULT 0,
                        status TEXT NOT NULL DEFAULT 'Active',
                        source TEXT NOT NULL DEFAULT 'Partner Feed',
                        hoa_monthly REAL,
                        verified_arv REAL,
                        verified_rent REAL,
                        is_shortlisted INTEGER NOT NULL DEFAULT 0,
                        notes TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS app_settings (
                        key TEXT PRIMARY KEY,
                        value_json TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS ranking_cache (
                        id INTEGER PRIMARY KEY,
                        cache_key TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                cnt = int(conn.execute("SELECT COUNT(*) AS cnt FROM listings").fetchone()["cnt"])
                if cnt == 0:
                    _insert_seed_sqlite(conn, _load_seed_rows())
                conn.execute(
                    "INSERT OR IGNORE INTO app_settings (key, value_json, updated_at) VALUES (?, ?, ?)",
                    ("global", json.dumps(DEFAULT_SETTINGS), _now_iso()),
                )
            finally:
                conn.close()

        _INITIALIZED_KEY = init_key
    return mode


def _insert_seed_pg(cur, rows: List[Dict[str, Any]]) -> None:
    cols = ", ".join(LISTING_COLUMNS)
    placeholders = ", ".join(["%s"] * len(LISTING_COLUMNS))
    sql = f"INSERT INTO listings ({cols}) VALUES ({placeholders}) ON CONFLICT (id) DO NOTHING"
    for r in rows:
        cur.execute(sql, tuple(r[c] for c in LISTING_COLUMNS))


def _insert_seed_sqlite(conn, rows: List[Dict[str, Any]]) -> None:
    now = _now_iso()
    cols = ", ".join(LISTING_COLUMNS) + ", created_at, updated_at"
    placeholders = ", ".join(["?"] * (len(LISTING_COLUMNS) + 2))
    sql = f"INSERT OR IGNORE INTO listings ({cols}) VALUES ({placeholders})"
    for r in rows:
        vals = [int(r[c]) if c == "is_shortlisted" else r[c] for c in LISTING_COLUMNS]
        vals.extend([now, now])
        conn.execute(sql, tuple(vals))


def _row_to_dict(row: Any) -> Dict[str, Any]:
    d = dict(row)
    d["is_shortlisted"] = bool(d.get("is_shortlisted"))
    d["notes"] = str(d.get("notes") or "")
    for dt_col in ("created_at", "updated_at"):
        if dt_col in d and d[dt_col] is not None:
            d[dt_col] = str(d[dt_col])
    return d


def invalidate_cache() -> None:
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
    else:
        conn = _sqlite_connect(target)
        try:
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        finally:
            conn.close()


def count_listings() -> int:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) AS cnt FROM listings")
                return int(cur.fetchone()["cnt"])
    conn = _sqlite_connect(target)
    try:
        return int(conn.execute("SELECT COUNT(*) AS cnt FROM listings").fetchone()["cnt"])
    finally:
        conn.close()


def list_raw_listings() -> List[Dict[str, Any]]:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM listings ORDER BY id ASC")
                return [_row_to_dict(r) for r in cur.fetchall()]
    conn = _sqlite_connect(target)
    try:
        cur = conn.execute("SELECT * FROM listings ORDER BY id ASC")
        return [_row_to_dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def get_raw_listing(listing_id: str) -> Optional[Dict[str, Any]]:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM listings WHERE id = %s", (listing_id,))
                row = cur.fetchone()
                return _row_to_dict(row) if row else None
    conn = _sqlite_connect(target)
    try:
        row = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        return _row_to_dict(row) if row else None
    finally:
        conn.close()


def upsert_listing(data: Dict[str, Any]) -> Dict[str, Any]:
    ensure_initialized()
    mode, target = get_backend_mode()
    lid = str(data.get("id") or "").strip()
    if not lid:
        raise ValueError("Listing id is required")

    row = {
        "id": lid,
        "address": str(data.get("address") or "").strip(),
        "city": str(data.get("city") or "").strip(),
        "state": str(data.get("state") or "").strip(),
        "zip": str(data.get("zip") or "").strip(),
        "property_type": str(data.get("property_type") or "Single Family").strip(),
        "beds": _clean_num(data.get("beds")),
        "baths": _clean_num(data.get("baths")),
        "sqft": _clean_num(data.get("sqft")),
        "year_built": _clean_int(data.get("year_built")),
        "lot_sqft": _clean_num(data.get("lot_sqft")),
        "list_price": _clean_num(data.get("list_price")),
        "arv_estimate": _clean_num(data.get("arv_estimate")),
        "repair_estimate": _clean_num(data.get("repair_estimate")),
        "rent_estimate_monthly": _clean_num(data.get("rent_estimate_monthly")),
        "days_listed": _clean_int(data.get("days_listed")) or 0,
        "status": str(data.get("status") or "Active").strip(),
        "source": str(data.get("source") or "Partner Feed").strip(),
        "hoa_monthly": _clean_num(data.get("hoa_monthly")),
        "verified_arv": _clean_num(data.get("verified_arv")),
        "verified_rent": _clean_num(data.get("verified_rent")),
        "is_shortlisted": bool(data.get("is_shortlisted", False)),
        "notes": str(data.get("notes") or ""),
    }

    if mode == "postgres":
        cols = ", ".join(LISTING_COLUMNS)
        placeholders = ", ".join(["%s"] * len(LISTING_COLUMNS))
        updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in LISTING_COLUMNS if c != "id")
        sql = (
            f"INSERT INTO listings ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO UPDATE SET {updates}, updated_at = NOW()"
        )
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(row[c] for c in LISTING_COLUMNS))
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
    else:
        now = _now_iso()
        cols = ", ".join(LISTING_COLUMNS) + ", created_at, updated_at"
        placeholders = ", ".join(["?"] * (len(LISTING_COLUMNS) + 2))
        updates = ", ".join(f"{c} = excluded.{c}" for c in LISTING_COLUMNS if c != "id")
        sql = (
            f"INSERT INTO listings ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT(id) DO UPDATE SET {updates}, updated_at = excluded.updated_at"
        )
        vals = [int(row[c]) if c == "is_shortlisted" else row[c] for c in LISTING_COLUMNS]
        vals.extend([now, now])
        conn = _sqlite_connect(target)
        try:
            conn.execute(sql, tuple(vals))
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        finally:
            conn.close()
    return row


def bulk_upsert_listings(rows: List[Dict[str, Any]], mode_op: str = "append") -> int:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode_op not in ("append", "replace"):
        raise ValueError("mode must be 'append' or 'replace'")

    cleaned: List[Dict[str, Any]] = []
    for idx, data in enumerate(rows, start=1):
        lid = str(data.get("id") or "").strip() or f"IMP{int(time.time()) % 100000}_{idx}"
        cleaned.append(
            {
                "id": lid,
                "address": str(data.get("address") or "").strip(),
                "city": str(data.get("city") or "").strip(),
                "state": str(data.get("state") or "").strip(),
                "zip": str(data.get("zip") or "").strip(),
                "property_type": str(data.get("property_type") or "Single Family").strip(),
                "beds": _clean_num(data.get("beds")),
                "baths": _clean_num(data.get("baths")),
                "sqft": _clean_num(data.get("sqft")),
                "year_built": _clean_int(data.get("year_built")),
                "lot_sqft": _clean_num(data.get("lot_sqft")),
                "list_price": _clean_num(data.get("list_price")),
                "arv_estimate": _clean_num(data.get("arv_estimate")),
                "repair_estimate": _clean_num(data.get("repair_estimate")),
                "rent_estimate_monthly": _clean_num(data.get("rent_estimate_monthly")),
                "days_listed": _clean_int(data.get("days_listed")) or 0,
                "status": str(data.get("status") or "Active").strip(),
                "source": str(data.get("source") or "Partner Feed").strip(),
                "hoa_monthly": _clean_num(data.get("hoa_monthly")),
                "verified_arv": _clean_num(data.get("verified_arv")),
                "verified_rent": _clean_num(data.get("verified_rent")),
                "is_shortlisted": bool(data.get("is_shortlisted", False)),
                "notes": str(data.get("notes") or ""),
            }
        )

    if mode == "postgres":
        cols = ", ".join(LISTING_COLUMNS)
        placeholders = ", ".join(["%s"] * len(LISTING_COLUMNS))
        updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in LISTING_COLUMNS if c != "id")
        sql = (
            f"INSERT INTO listings ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO UPDATE SET {updates}, updated_at = NOW()"
        )
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                if mode_op == "replace":
                    cur.execute("DELETE FROM listings")
                for row in cleaned:
                    cur.execute(sql, tuple(row[c] for c in LISTING_COLUMNS))
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
    else:
        now = _now_iso()
        cols = ", ".join(LISTING_COLUMNS) + ", created_at, updated_at"
        placeholders = ", ".join(["?"] * (len(LISTING_COLUMNS) + 2))
        updates = ", ".join(f"{c} = excluded.{c}" for c in LISTING_COLUMNS if c != "id")
        sql = (
            f"INSERT INTO listings ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT(id) DO UPDATE SET {updates}, updated_at = excluded.updated_at"
        )
        conn = _sqlite_connect(target)
        try:
            if mode_op == "replace":
                conn.execute("DELETE FROM listings")
            for row in cleaned:
                vals = [int(row[c]) if c == "is_shortlisted" else row[c] for c in LISTING_COLUMNS]
                vals.extend([now, now])
                conn.execute(sql, tuple(vals))
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        finally:
            conn.close()
    return len(cleaned)


def delete_listing(listing_id: str) -> bool:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM listings WHERE id = %s", (listing_id,))
                deleted = cur.rowcount > 0
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
                return deleted
    conn = _sqlite_connect(target)
    try:
        cur = conn.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
        deleted = cur.rowcount > 0
        conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        return deleted
    finally:
        conn.close()


def set_shortlist(listing_id: str, is_shortlisted: bool) -> bool:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE listings SET is_shortlisted = %s, updated_at = NOW() WHERE id = %s",
                    (bool(is_shortlisted), listing_id),
                )
                updated = cur.rowcount > 0
                if updated:
                    cur.execute("DELETE FROM ranking_cache WHERE id = 1")
                return updated
    conn = _sqlite_connect(target)
    try:
        cur = conn.execute(
            "UPDATE listings SET is_shortlisted = ?, updated_at = ? WHERE id = ?",
            (1 if is_shortlisted else 0, _now_iso(), listing_id),
        )
        updated = cur.rowcount > 0
        if updated:
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        return updated
    finally:
        conn.close()


def update_notes(listing_id: str, notes: str) -> bool:
    ensure_initialized()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE listings SET notes = %s, updated_at = NOW() WHERE id = %s",
                    (notes, listing_id),
                )
                updated = cur.rowcount > 0
                if updated:
                    cur.execute("DELETE FROM ranking_cache WHERE id = 1")
                return updated
    conn = _sqlite_connect(target)
    try:
        cur = conn.execute(
            "UPDATE listings SET notes = ?, updated_at = ? WHERE id = ?",
            (notes, _now_iso(), listing_id),
        )
        updated = cur.rowcount > 0
        if updated:
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        return updated
    finally:
        conn.close()


def update_verified_overrides(
    listing_id: str,
    *,
    verified_arv: Optional[float],
    verified_rent: Optional[float],
    hoa_monthly: Optional[float],
    update_arv: bool = True,
    update_rent: bool = True,
    update_hoa: bool = True,
) -> bool:
    ensure_initialized()
    current = get_raw_listing(listing_id)
    if current is None:
        return False

    new_arv = _clean_num(verified_arv) if update_arv else current.get("verified_arv")
    new_rent = _clean_num(verified_rent) if update_rent else current.get("verified_rent")
    new_hoa = _clean_num(hoa_monthly) if update_hoa else current.get("hoa_monthly")

    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE listings
                    SET verified_arv = %s, verified_rent = %s, hoa_monthly = %s, updated_at = NOW()
                    WHERE id = %s
                    """,
                    (new_arv, new_rent, new_hoa, listing_id),
                )
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
    else:
        conn = _sqlite_connect(target)
        try:
            conn.execute(
                """
                UPDATE listings
                SET verified_arv = ?, verified_rent = ?, hoa_monthly = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_arv, new_rent, new_hoa, _now_iso(), listing_id),
            )
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        finally:
            conn.close()
    return True


def get_settings() -> Dict[str, Any]:
    ensure_initialized()
    mode, target = get_backend_mode()
    raw_json: Optional[str] = None
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT value_json FROM app_settings WHERE key = 'global'")
                row = cur.fetchone()
                raw_json = row["value_json"] if row else None
    else:
        conn = _sqlite_connect(target)
        try:
            row = conn.execute("SELECT value_json FROM app_settings WHERE key = 'global'").fetchone()
            raw_json = row["value_json"] if row else None
        finally:
            conn.close()

    settings = dict(DEFAULT_SETTINGS)
    if raw_json:
        try:
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                settings.update(parsed)
        except json.JSONDecodeError:
            pass
    settings["levered"] = bool(settings.get("levered", True))
    settings["enforce_zcta"] = bool(settings.get("enforce_zcta", True))
    settings["n_mc"] = max(500, min(10000, int(settings.get("n_mc", 2000))))
    settings["seed"] = int(settings.get("seed", 42))
    return settings


def update_settings(patch: Dict[str, Any]) -> Dict[str, Any]:
    ensure_initialized()
    current = get_settings()
    if "levered" in patch and patch["levered"] is not None:
        current["levered"] = bool(patch["levered"])
    if "enforce_zcta" in patch and patch["enforce_zcta"] is not None:
        current["enforce_zcta"] = bool(patch["enforce_zcta"])
    if "n_mc" in patch and patch["n_mc"] is not None:
        current["n_mc"] = max(500, min(10000, int(patch["n_mc"])))
    if "seed" in patch and patch["seed"] is not None:
        current["seed"] = int(patch["seed"])

    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO app_settings (key, value_json, updated_at)
                    VALUES ('global', %s, NOW())
                    ON CONFLICT (key) DO UPDATE SET value_json = EXCLUDED.value_json, updated_at = NOW()
                    """,
                    (json.dumps(current),),
                )
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
    else:
        conn = _sqlite_connect(target)
        try:
            conn.execute(
                """
                INSERT INTO app_settings (key, value_json, updated_at)
                VALUES ('global', ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
                """,
                (json.dumps(current), _now_iso()),
            )
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        finally:
            conn.close()
    return current


def reset_to_seed() -> Dict[str, Any]:
    ensure_initialized()
    seed_rows = _load_seed_rows()
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM listings")
                _insert_seed_pg(cur, seed_rows)
                cur.execute(
                    """
                    INSERT INTO app_settings (key, value_json, updated_at)
                    VALUES ('global', %s, NOW())
                    ON CONFLICT (key) DO UPDATE SET value_json = EXCLUDED.value_json, updated_at = NOW()
                    """,
                    (json.dumps(DEFAULT_SETTINGS),),
                )
                cur.execute("DELETE FROM ranking_cache WHERE id = 1")
    else:
        conn = _sqlite_connect(target)
        try:
            conn.execute("DELETE FROM listings")
            _insert_seed_sqlite(conn, seed_rows)
            conn.execute(
                """
                INSERT INTO app_settings (key, value_json, updated_at)
                VALUES ('global', ?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json, updated_at = excluded.updated_at
                """,
                (json.dumps(DEFAULT_SETTINGS), _now_iso()),
            )
            conn.execute("DELETE FROM ranking_cache WHERE id = 1")
        finally:
            conn.close()
    return get_or_compute_ranking(force_recompute=True)


def serialize_ranked_record(rec: Dict[str, Any], raw_meta: Dict[str, Any]) -> Dict[str, Any]:
    prop = dict(rec.get("prop") or {})
    # Keep original input snapshot alongside user overrides/metadata
    out = {
        "id": str(raw_meta.get("id") or prop.get("id") or ""),
        "rank_overall": rec.get("rank_overall"),
        "eligible_rank": rec.get("eligible_rank"),
        "decision_bucket": rec.get("bucket"),
        "is_top_3": bool(rec.get("is_top_3")),
        "conditional_pick": bool(rec.get("conditional_pick")),
        "recommended_strategy": rec.get("recommended_strategy"),
        "best_track": rec.get("best_track"),
        "passing_tracks": list(rec.get("passing_tracks") or []),
        "final_score": rec.get("final_score"),
        "raw_strategy_score": rec.get("raw_strategy_score"),
        "diag_track": rec.get("diag_track"),
        "diag_score": rec.get("diag_score"),
        "score_breakdown": rec.get("score_breakdown") or "",
        "rank_explanation": rec.get("rank_explanation") or "",
        "market_lookup_tier": rec.get("market_lookup_tier") or "",
        "tax_rate_used": rec.get("tax_rate_used"),
        "hoa_used": rec.get("hoa_used"),
        "hoa_imputed": bool(rec.get("hoa_imputed")),
        "is_shortlisted": bool(raw_meta.get("is_shortlisted")),
        "notes": str(raw_meta.get("notes") or ""),
        "verified_arv": raw_meta.get("verified_arv"),
        "verified_rent": raw_meta.get("verified_rent"),
        "hoa_monthly_override": raw_meta.get("hoa_monthly"),
        "updated_at": raw_meta.get("updated_at"),
        "prop": {
            "id": raw_meta.get("id"),
            "address": raw_meta.get("address"),
            "city": raw_meta.get("city"),
            "state": raw_meta.get("state"),
            "zip": raw_meta.get("zip"),
            "property_type": raw_meta.get("property_type"),
            "beds": raw_meta.get("beds"),
            "baths": raw_meta.get("baths"),
            "sqft": raw_meta.get("sqft"),
            "year_built": raw_meta.get("year_built"),
            "lot_sqft": raw_meta.get("lot_sqft"),
            "list_price": raw_meta.get("list_price"),
            "arv_estimate": raw_meta.get("arv_estimate"),
            "repair_estimate": raw_meta.get("repair_estimate"),
            "rent_estimate_monthly": raw_meta.get("rent_estimate_monthly"),
            "days_listed": raw_meta.get("days_listed"),
            "status": raw_meta.get("status"),
            "source": raw_meta.get("source"),
            "hoa_monthly": raw_meta.get("hoa_monthly"),
            "verified_arv": raw_meta.get("verified_arv"),
            "verified_rent": raw_meta.get("verified_rent"),
        },
        "market": rec.get("market"),
        "dq": rec.get("dq"),
        "gates": rec.get("gates"),
        "scores": rec.get("scores"),
        "flip": rec.get("flip"),
        "flip_cash": rec.get("flip_cash"),
        "bh": rec.get("bh"),
        "brrrr": rec.get("brrrr"),
        "mc": rec.get("mc"),
        "breakevens": rec.get("breakevens"),
    }
    return sanitize_json(out)


def _build_cache_key(raw_rows: List[Dict[str, Any]], settings: Dict[str, Any]) -> str:
    stamp_parts = [
        f"{r['id']}|{r.get('updated_at','')}|{int(bool(r.get('is_shortlisted')))}|{r.get('verified_arv')}|{r.get('verified_rent')}|{r.get('hoa_monthly')}"
        for r in raw_rows
    ]
    return f"bayesgate-v2|{settings['levered']}|{settings['enforce_zcta']}|{settings['n_mc']}|{settings['seed']}|{len(raw_rows)}|{'~'.join(stamp_parts)}"


def compute_ranked_records(raw_rows: List[Dict[str, Any]], settings: Dict[str, Any]) -> List[Dict[str, Any]]:
    engine_inputs: List[Dict[str, Any]] = []
    for r in raw_rows:
        item = {k: r.get(k) for k in LISTING_COLUMNS if k not in ("is_shortlisted", "notes")}
        engine_inputs.append(item)
    return rank_properties(
        engine_inputs,
        n_mc=settings["n_mc"],
        seed=settings["seed"],
        levered=settings["levered"],
        enforce_zcta=settings["enforce_zcta"],
    )


def get_or_compute_ranking(force_recompute: bool = False) -> Dict[str, Any]:
    ensure_initialized()
    settings = get_settings()
    raw_rows = list_raw_listings()
    cache_key = _build_cache_key(raw_rows, settings)

    if not force_recompute:
        mode, target = get_backend_mode()
        cached_row: Optional[Any] = None
        if mode == "postgres":
            with _pg_connect(target) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT cache_key, payload_json FROM ranking_cache WHERE id = 1")
                    cached_row = cur.fetchone()
        else:
            conn = _sqlite_connect(target)
            try:
                cached_row = conn.execute("SELECT cache_key, payload_json FROM ranking_cache WHERE id = 1").fetchone()
            finally:
                conn.close()

        if cached_row and cached_row["cache_key"] == cache_key:
            try:
                return json.loads(cached_row["payload_json"])
            except json.JSONDecodeError:
                pass

    t0 = time.perf_counter()
    raw_by_id = {str(r["id"]): r for r in raw_rows}
    ranked_recs = compute_ranked_records(raw_rows, settings)
    items = [
        serialize_ranked_record(rec, raw_by_id.get(str(rec["prop"].get("id")), {}))
        for rec in ranked_recs
    ]
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    bucket_counts = {"PASS": 0, "WATCHLIST": 0, "REJECTED": 0, "QUARANTINED": 0}
    strategy_counts = {"flip": 0, "bh": 0, "brrrr": 0}
    non_zcta_count = 0
    shortlisted_count = 0
    for item in items:
        b = item.get("decision_bucket")
        if b in bucket_counts:
            bucket_counts[b] += 1
        bt = item.get("best_track")
        if b == "PASS" and bt in strategy_counts:
            strategy_counts[bt] += 1
        q_reasons = (item.get("dq") or {}).get("quarantine_reasons") or []
        f_codes = (item.get("dq") or {}).get("flag_codes") or []
        if any("NON_ZCTA_ZIP" in str(x) for x in q_reasons) or any("NON_ZCTA_ZIP" in str(x) for x in f_codes):
            non_zcta_count += 1
        if item.get("is_shortlisted"):
            shortlisted_count += 1

    top_3 = [item for item in items if item.get("is_top_3")]
    payload = sanitize_json(
        {
            "engine_version": "bayesgate-v2",
            "computed_at": _now_iso(),
            "compute_ms": elapsed_ms,
            "settings": settings,
            "summary": {
                "total": len(items),
                "pass": bucket_counts["PASS"],
                "watchlist": bucket_counts["WATCHLIST"],
                "rejected": bucket_counts["REJECTED"],
                "quarantined": bucket_counts["QUARANTINED"],
                "shortlisted": shortlisted_count,
                "non_zcta_count": non_zcta_count,
                "non_zcta_quarantined": sum(
                    1
                    for item in items
                    if any("NON_ZCTA_ZIP" in str(x) for x in ((item.get("dq") or {}).get("quarantine_reasons") or []))
                ),
                "by_strategy": strategy_counts,
            },
            "top_3_ids": [x["id"] for x in top_3],
            "top_3": top_3,
            "listings": items,
        }
    )

    payload_json = json.dumps(payload, allow_nan=False)
    mode, target = get_backend_mode()
    if mode == "postgres":
        with _pg_connect(target) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO ranking_cache (id, cache_key, payload_json, updated_at)
                    VALUES (1, %s, %s, NOW())
                    ON CONFLICT (id) DO UPDATE
                    SET cache_key = EXCLUDED.cache_key, payload_json = EXCLUDED.payload_json, updated_at = NOW()
                    """,
                    (cache_key, payload_json),
                )
    else:
        conn = _sqlite_connect(target)
        try:
            conn.execute(
                """
                INSERT INTO ranking_cache (id, cache_key, payload_json, updated_at)
                VALUES (1, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE
                SET cache_key = excluded.cache_key, payload_json = excluded.payload_json, updated_at = excluded.updated_at
                """,
                (cache_key, payload_json, _now_iso()),
            )
        finally:
            conn.close()

    return payload
