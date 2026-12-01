"""Tests for additive labour_share exposure in /simulate."""
import json
from pathlib import Path
import app
from test_regression import test_master_simulate_snapshot_equality


def test_snapshot_equality_still_passes_unchanged():
    """Requirement (a): test_master_simulate_snapshot_equality still passes unchanged."""
    test_master_simulate_snapshot_equality()


def test_labour_share_paddy_anuradhapura_bounds():
    """Requirement (b): For Paddy Anuradhapura Maha Irrigated 2 acres 2025,

    res['labour_share'] exists with 0 <= low <= value <= high <= 1.
    """
    req = app.SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
        year=2025,
    )
    res = app.simulate(req)

    assert "labour_share" in res, "Expected top-level 'labour_share' in /simulate response"
    ls = res["labour_share"]
    assert isinstance(ls, dict), "labour_share should be a dict"
    assert "value" in ls and "low" in ls and "high" in ls

    val = ls["value"]
    low = ls["low"]
    high = ls["high"]

    assert 0 <= low <= val <= high <= 1, f"Expected 0 <= low <= value <= high <= 1, got {low}, {val}, {high}"


def test_existing_blocks_identical_to_snapshot():
    """Requirement (c): Existing pricing, applied_quantities and supplier values

    are identical to the snapshot.
    """
    snap_path = Path("tests/snapshots/master_simulate.json")
    assert snap_path.exists(), "Snapshot file tests/snapshots/master_simulate.json missing"
    with open(snap_path, "r", encoding="utf-8") as f:
        expected = json.load(f)

    req = app.SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        year=2025,
    )
    res = app.simulate(req)

    profile_key = "paddy_Anuradhapura_Maha_Irrigated_2025"
    exp = expected[profile_key]

    assert res["pricing"] == exp["pricing"], "pricing block mismatch against snapshot"
    assert res["applied_quantities"] == exp["applied_quantities"], "applied_quantities block mismatch against snapshot"
    assert res["supplier"] == exp["supplier"], "supplier block mismatch against snapshot"


def test_slider_overrides_do_not_alter_labour_share():
    """Requirement (d): A request with slider overrides (labour_days_total, wage_rate)

    still returns labour_share unchanged by the overrides.
    """
    base_req = app.SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
        year=2025,
    )
    base_res = app.simulate(base_req)
    base_ls = base_res["labour_share"]

    overridden_req = app.SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
        year=2025,
        labour_days_total=60.0,
        wage_rate=4500.0,
    )
    overridden_res = app.simulate(overridden_req)
    overridden_ls = overridden_res["labour_share"]

    assert overridden_ls == base_ls, f"Expected labour_share to remain unchanged by slider overrides, got {overridden_ls} vs {base_ls}"
