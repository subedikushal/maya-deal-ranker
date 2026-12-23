"""
test_api.py — End-to-end FastAPI + persistence + sensitivity tests for DealLens.

Uses an isolated temporary SQLite database via TEST_SQLITE_PATH so production
Neon Postgres is never touched during automated test runs.
"""

from __future__ import annotations

import csv
import io
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parent.parent
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "test_maya.sqlite3"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL_POOLED", raising=False)
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    monkeypatch.setenv("TEST_SQLITE_PATH", str(db_file))

    import db as db_mod
    import main as main_mod

    db_mod._INITIALIZED_KEY = None
    db_mod.ensure_initialized(force=True)
    with TestClient(main_mod.app) as c:
        yield c


def test_health_and_auto_seed(client: TestClient) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["db"] == "sqlite"
    assert body["listing_count"] == 30
    assert body["engine_version"] == "bayesgate-v2"


def test_strict_vs_soft_zcta_funnel(client: TestClient) -> None:
    res = client.get("/api/listings")
    assert res.status_code == 200
    data = res.json()
    s = data["summary"]
    assert (s["pass"], s["watchlist"], s["rejected"], s["quarantined"]) == (8, 1, 6, 15)
    assert data["top_3_ids"][:3] == ["P021", "P004", "P023"]

    # Switch to soft ZIP warning mode
    upd = client.patch("/api/assumptions", json={"enforce_zcta": False})
    assert upd.status_code == 200
    soft_s = upd.json()["summary"]
    assert (soft_s["pass"], soft_s["watchlist"], soft_s["rejected"], soft_s["quarantined"]) == (9, 3, 11, 7)

    # Restore strict
    res2 = client.patch("/api/assumptions", json={"enforce_zcta": True})
    assert res2.status_code == 200
    assert res2.json()["summary"]["pass"] == 8


def test_shortlist_and_notes_persist_across_reload(client: TestClient) -> None:
    import db as db_mod

    r_star = client.patch("/api/listings/P004/shortlist", json={"is_shortlisted": True})
    assert r_star.status_code == 200
    assert r_star.json()["is_shortlisted"] is True
    assert r_star.json()["shortlisted_count"] == 1

    r_note = client.patch("/api/listings/P004/notes", json={"notes": "Walk roof and HVAC Friday"})
    assert r_note.status_code == 200

    # Simulate cold-start / redeploy by forcing cache invalidation & re-init
    db_mod.invalidate_cache()
    db_mod._INITIALIZED_KEY = None

    fetched = client.get("/api/listings?shortlisted_only=true")
    assert fetched.status_code == 200
    items = fetched.json()["listings"]
    assert len(items) == 1
    assert items[0]["id"] == "P004"
    assert items[0]["is_shortlisted"] is True
    assert items[0]["notes"] == "Walk roof and HVAC Friday"


def test_verified_overrides_boost_p_clear_and_persist(client: TestClient) -> None:
    before = client.get("/api/listings/P007").json()["listing"]
    p_clear_before = before["mc"]["flip"]["p_clear_hurdle"]

    upd = client.patch(
        "/api/listings/P007/overrides",
        json={"verified_arv": 540000.0, "verified_rent": 3200.0},
    )
    assert upd.status_code == 200
    after = upd.json()["listing"]
    assert after["verified_arv"] == 540000.0
    assert after["verified_rent"] == 3200.0
    assert after["mc"]["flip"]["p_clear_hurdle"] > p_clear_before


def test_sensitivity_repair_shock_monotonic(client: TestClient) -> None:
    sim = client.post(
        "/api/listings/P021/simulate",
        json={"repair_shock_pct": 0.20, "arv_shock_pct": 0.0, "rate_shock_bps": 0.0},
    )
    assert sim.status_code == 200
    body = sim.json()
    base_nfp = body["baseline"]["flip"]["nfp"]
    stress_nfp = body["stressed"]["flip"]["nfp"]
    assert stress_nfp < base_nfp
    assert body["deltas"]["flip_nfp"] < 0


def test_create_upload_delete_export_and_reset(client: TestClient) -> None:
    add = client.post(
        "/api/listings",
        json={
            "id": "T900",
            "address": "100 Beacon St",
            "city": "Boston",
            "state": "MA",
            "zip": "02108",
            "property_type": "Single Family",
            "beds": 3,
            "baths": 2,
            "sqft": 1800,
            "year_built": 1998,
            "lot_sqft": 4500,
            "list_price": 300000,
            "arv_estimate": 460000,
            "repair_estimate": 40000,
            "rent_estimate_monthly": 3600,
            "days_listed": 5,
            "status": "Active",
            "source": "MLS Direct",
        },
    )
    assert add.status_code == 200
    assert add.json()["summary"]["total"] == 31

    # Upload CSV append
    csv_text = (
        "id,address,city,state,zip,property_type,beds,baths,sqft,year_built,lot_sqft,"
        "list_price,arv_estimate,repair_estimate,rent_estimate_monthly,days_listed,status,source\n"
        "T901,102 Beacon St,Boston,MA,02108,Single Family,3,2,1850,2000,4600,"
        "280000,440000,35000,3500,3,New,MLS Direct\n"
    )
    up = client.post("/api/listings/upload-csv", json={"csv_text": csv_text, "mode": "append"})
    assert up.status_code == 200
    assert up.json()["imported"] == 1
    assert up.json()["total"] == 32

    # Export CSV & verify zero NaN/None leaks
    exp = client.get("/api/export.csv")
    assert exp.status_code == 200
    rows = list(csv.DictReader(io.StringIO(exp.text)))
    assert len(rows) == 32
    bad_tokens = {"none", "nan", "inf", "-inf", "infinity", "-infinity"}
    for r in rows:
        for v in r.values():
            assert v.strip().lower() not in bad_tokens

    # Delete custom row
    d = client.delete("/api/listings/T901")
    assert d.status_code == 200
    assert d.json()["summary"]["total"] == 31

    # Reset demo
    rst = client.post("/api/reset-demo")
    assert rst.status_code == 200
    assert rst.json()["summary"]["total"] == 30
