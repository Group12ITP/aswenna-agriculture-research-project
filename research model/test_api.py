"""
Test suite for SO2 Model Selection, /models endpoint, and API Latency Benchmark.
Tests:
  1. GET /health and GET /metadata endpoints
  2. GET /models endpoint schema, model registry, and test metrics
  3. POST /simulate with model selectors: "tree", "dl", "ensemble"
  4. Slider quantity overrides with ml_default vs user_override labelling
  5. 90% budget range integrity across all models
  6. Invalid model selector error handling (HTTP 422)
  7. High-throughput Latency Benchmark (100 requests per model family; target < 500 ms p50/p95)

Run:
  python test_api.py
  python -m pytest test_api.py -v
"""
import time
import numpy as np
import pytest
from fastapi import HTTPException

from app import (
    app,
    get_models,
    health,
    metadata,
    predict_requirements,
    simulate,
    RequirementRequest,
    SimulateRequest,
)


# -----------------------------------------------------------------------------
# 1. Health & Metadata Tests
# -----------------------------------------------------------------------------
def test_health_endpoint():
    res = health()
    assert res["status"] == "ok"
    assert "scopes_loaded" in res
    assert "paddy" in res["scopes_loaded"]
    assert res["dl_loaded"] is True
    assert res["ensemble_members"] == 5


def test_metadata_endpoint():
    meta = metadata()
    assert "paddy" in meta
    assert "targets" in meta["paddy"]
    assert "Seed_kg_ac" in meta["paddy"]["targets"]
    assert "crop_counts" in meta["paddy"]["targets"]["Seed_kg_ac"]
    assert "pooled" in meta
    assert "crop_counts" in meta["pooled"]["targets"]["Urea_kg_ac"]


def test_metadata_crop_counts_and_coverage_tiers():
    """Verify tier computation strictly from /metadata crop_counts without hard-coded tables."""
    meta = metadata()
    pooled_targets = meta["pooled"]["targets"]
    req_targets = ["Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac", "Wage_rate"]

    def compute_tier(crop: str) -> int:
        if crop.strip().lower() == "paddy":
            return 1
        counts = [pooled_targets[t]["crop_counts"].get(crop, 0) for t in req_targets]
        if all(cnt >= 10 for cnt in counts):
            return 2
        return 3

    def compute_missing(crop: str):
        target_labels = [
            ("Urea_kg_ac", "Urea"),
            ("TSP_kg_ac", "TSP"),
            ("MOP_kg_ac", "MOP"),
            ("Labour_days_ac", "Labour"),
            ("Wage_rate", "Wage"),
        ]
        return [lbl for t, lbl in target_labels if pooled_targets[t]["crop_counts"].get(crop, 0) < 10]

    assert compute_tier("Paddy") == 1
    assert compute_tier("Maize") == 2
    assert compute_tier("Brinjal") == 2
    assert compute_tier("Tomato") == 3
    assert compute_tier("Manioc") == 3
    assert compute_tier("Red Onion") == 3

    assert compute_missing("Tomato") == ["TSP", "MOP"]
    assert compute_missing("Red Onion") == ["MOP"]
    manioc_missing = compute_missing("Manioc")
    assert "Urea" in manioc_missing
    assert "TSP" in manioc_missing
    assert "MOP" in manioc_missing


def test_paddy_simulate_output_identical():
    """Verify that Paddy /simulate point estimate, interval, and components remain 100% identical."""
    req = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
    )
    res = simulate(req)
    assert res["pricing"]["inputs_expenditure_total_rs"] == 179999
    assert res["pricing"]["expenditure_range_rs"]["low"] == 132704
    assert res["pricing"]["expenditure_range_rs"]["high"] == 227294
    assert res["pricing"]["range_method"] == "quadrature"
    assert res["pricing"]["bulk_discount_saving_rs"] == 0
    assert res["applied_quantities"]["seed_kg"]["value"] == 100.0
    assert res["applied_quantities"]["urea_kg"]["value"] == 159.8
    assert res["applied_quantities"]["tsp_kg"]["value"] == 53.8
    assert res["applied_quantities"]["mop_kg"]["value"] == 35.2
    assert res["applied_quantities"]["labour_days"]["value"] == 33.3
    assert res["applied_quantities"]["wage_rate"]["value"] == 3340
    assert res["model_used"] == "tree"
    assert res["labour_share"]["value"] == 0.41



# -----------------------------------------------------------------------------
# 2. GET /models Endpoint Tests
# -----------------------------------------------------------------------------
def test_get_models_structure():
    res = get_models()
    assert res["status"] == "ok"
    assert res["default"] == "tree"
    assert set(res["available_selectors"]) == {"tree", "dl", "ensemble"}

    models = res["models"]
    assert "tree" in models
    assert "dl" in models
    assert "ensemble" in models

    # Check tree model info
    tree_m = models["tree"]
    assert tree_m["loaded"] is True
    # "random_test" no longer exists because the random split was replaced by year and district CV.
    assert "year_cv" in tree_m["test_metrics"]
    assert "district_cv" in tree_m["test_metrics"]
    assert "Seed_kg_ac" in tree_m["test_metrics"]["year_cv"]
    assert "n_folds" in tree_m["test_metrics"]["year_cv"]["Seed_kg_ac"]
    assert "baseline_name" in tree_m["test_metrics"]["year_cv"]["Seed_kg_ac"]
    assert "skill" in tree_m["test_metrics"]["year_cv"]["Seed_kg_ac"]

    # Check DL model info
    dl_m = models["dl"]
    assert dl_m["loaded"] is True

    # Check Ensemble model info
    ens_m = models["ensemble"]
    assert ens_m["loaded"] is True
    assert ens_m["num_members"] == 5


# -----------------------------------------------------------------------------
# 3. Model Selector & /simulate Integration Tests
# -----------------------------------------------------------------------------
def test_simulate_default_is_tree():
    """Default request without specifying 'model' must use the tree model."""
    req = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
    )
    res = simulate(req)
    assert res["prediction"]["request"]["model"] == "tree"
    assert res["prediction"]["model_used"] == "tree"
    assert "applied_quantities" in res

    # Verify ml_default labelling on all applied quantities
    for item in ["seed_kg", "urea_kg", "tsp_kg", "mop_kg", "labour_days", "wage_rate"]:
        assert res["applied_quantities"][item]["source"] == "ml_default"
        assert res["applied_quantities"][item]["value"] > 0

    # Verify budget range
    rng = res["pricing"]["expenditure_range_rs"]
    assert rng["low"] > 0
    assert rng["high"] >= rng["low"]


def test_simulate_tree_explicit():
    req = SimulateRequest(
        crop="Paddy",
        district="Kurunegala",
        season="Yala",
        irrigation="Rainfed",
        area_acres=1.5,
        model="tree",
    )
    res = simulate(req)
    assert res["prediction"]["request"]["model"] == "tree"
    assert res["prediction"]["model_used"] == "tree"
    assert res["pricing"]["inputs_expenditure_total_rs"] > 0


def test_simulate_dl_selector():
    req = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
        model="dl",
    )
    res = simulate(req)
    assert res["prediction"]["request"]["model"] == "dl"
    assert res["prediction"]["model_used"] == "dl"

    # Quantities must be positive
    applied = res["applied_quantities"]
    assert applied["seed_kg"]["value"] > 0
    assert applied["urea_kg"]["value"] > 0
    assert applied["tsp_kg"]["value"] > 0
    assert applied["mop_kg"]["value"] > 0
    assert applied["labour_days"]["value"] > 0
    assert applied["wage_rate"]["value"] > 0

    # 90% budget range
    rng = res["pricing"]["expenditure_range_rs"]
    assert rng["low"] > 0
    assert rng["high"] >= rng["low"]
    assert "ML 90% ranges" in rng["basis"]


def test_simulate_ensemble_selector():
    req = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
        model="ensemble",
    )
    res = simulate(req)
    assert res["prediction"]["request"]["model"] == "ensemble"
    assert res["prediction"]["model_used"] == "ensemble"

    applied = res["applied_quantities"]
    assert applied["seed_kg"]["value"] > 0
    assert applied["urea_kg"]["value"] > 0

    rng = res["pricing"]["expenditure_range_rs"]
    assert rng["low"] > 0
    assert rng["high"] >= rng["low"]


def test_simulate_slider_override_labelling():
    """Overriding specific quantities must label them user_override, while others stay ml_default."""
    req = SimulateRequest(
        crop="Paddy",
        district="Polonnaruwa",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.5,
        model="dl",
        seed_kg_total=110.0,
        urea_kg_total=175.0,
        wage_rate=3000.0,
    )
    res = simulate(req)
    applied = res["applied_quantities"]

    # Overridden quantities
    assert applied["seed_kg"]["value"] == 110.0
    assert applied["seed_kg"]["source"] == "user_override"

    assert applied["urea_kg"]["value"] == 175.0
    assert applied["urea_kg"]["source"] == "user_override"

    assert applied["wage_rate"]["value"] == 3000.0
    assert applied["wage_rate"]["source"] == "user_override"

    # Non-overridden quantities remain ml_default
    assert applied["tsp_kg"]["source"] == "ml_default"
    assert applied["mop_kg"]["source"] == "ml_default"
    assert applied["labour_days"]["source"] == "ml_default"

    # Budget range still valid
    rng = res["pricing"]["expenditure_range_rs"]
    assert rng["low"] > 0
    assert rng["high"] >= rng["low"]


def test_simulate_invalid_model_selector():
    """An unsupported model selector must raise HTTP 422 with an error message."""
    req = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        model="non_existent_model",
    )
    with pytest.raises(HTTPException) as exc_info:
        simulate(req)
    assert exc_info.value.status_code == 422
    assert "Unknown model" in str(exc_info.value.detail)


# -----------------------------------------------------------------------------
# 4. Latency Benchmark (< 500 ms per request target, reporting p50 and p95)
# -----------------------------------------------------------------------------
def benchmark_model(model_name: str, num_requests: int = 100):
    """Benchmark end-to-end simulate request latency over num_requests iterations."""
    latencies_ms = []
    req = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0,
        model=model_name,
    )

    # Warmup pass
    simulate(req)

    for _ in range(num_requests):
        t0 = time.perf_counter()
        simulate(req)
        dt = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(dt)

    latencies_ms = np.array(latencies_ms)
    p50 = float(np.percentile(latencies_ms, 50))
    p95 = float(np.percentile(latencies_ms, 95))
    p99 = float(np.percentile(latencies_ms, 99))
    mean = float(np.mean(latencies_ms))
    min_lat = float(np.min(latencies_ms))
    max_lat = float(np.max(latencies_ms))

    return {
        "model": model_name,
        "n": num_requests,
        "p50_ms": p50,
        "p95_ms": p95,
        "p99_ms": p99,
        "mean_ms": mean,
        "min_ms": min_lat,
        "max_ms": max_lat,
    }


def test_simulate_latency_benchmarks():
    """Assert p50 < 500 ms and p95 < 500 ms for tree, dl, and ensemble models."""
    models_to_test = ["tree", "dl", "ensemble"]
    results = []

    print("\n" + "=" * 78)
    print("               /simulate LATENCY BENCHMARK REPORT (TARGET: < 500 ms)   ")
    print("=" * 78)
    print(f"{'Model':<12} | {'p50 (ms)':<10} | {'p95 (ms)':<10} | {'Mean (ms)':<10} | {'Min (ms)':<10} | {'Max (ms)':<10}")
    print("-" * 78)

    for m in models_to_test:
        bench = benchmark_model(m, num_requests=100)
        results.append(bench)
        print(
            f"{bench['model']:<12} | {bench['p50_ms']:>8.2f} ms | {bench['p95_ms']:>8.2f} ms | "
            f"{bench['mean_ms']:>8.2f} ms | {bench['min_ms']:>8.2f} ms | {bench['max_ms']:>8.2f} ms"
        )

        # Enforce performance requirements
        assert bench["p50_ms"] < 500.0, f"{m} p50 latency {bench['p50_ms']:.2f} ms exceeded 500 ms target"
        assert bench["p95_ms"] < 500.0, f"{m} p95 latency {bench['p95_ms']:.2f} ms exceeded 500 ms target"

    print("=" * 78 + "\n")


if __name__ == "__main__":
    print("Running API test suite...")
    test_health_endpoint()
    print("  [PASS] test_health_endpoint passed")
    test_metadata_endpoint()
    print("  [PASS] test_metadata_endpoint passed")
    test_get_models_structure()
    print("  [PASS] test_get_models_structure passed")
    test_simulate_default_is_tree()
    print("  [PASS] test_simulate_default_is_tree passed")
    test_simulate_tree_explicit()
    print("  [PASS] test_simulate_tree_explicit passed")
    test_simulate_dl_selector()
    print("  [PASS] test_simulate_dl_selector passed")
    test_simulate_ensemble_selector()
    print("  [PASS] test_simulate_ensemble_selector passed")
    test_simulate_slider_override_labelling()
    print("  [PASS] test_simulate_slider_override_labelling passed")
    test_simulate_invalid_model_selector()
    print("  [PASS] test_simulate_invalid_model_selector passed")

    print("\nRunning Latency Benchmark Suite (100 runs each)...")
    test_simulate_latency_benchmarks()
    print("All API tests and latency benchmarks passed successfully!")
