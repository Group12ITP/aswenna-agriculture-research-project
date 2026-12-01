"""
benchmark_cold_latency.py
Measures true cold latency across 30 distinct profiles with cache cleared before every request.
Runs 5 consecutive trials for tree, dl, and ensemble models.
"""

import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import app
from app import simulate, SimulateRequest, _predict_profile

PROFILES = [
    # Paddy profiles (15)
    ("Paddy", "Anuradhapura", "Maha", "Irrigated", 2025, 2.0),
    ("Paddy", "Polonnaruwa", "Yala", "Irrigated", 2024, 2.5),
    ("Paddy", "Kurunegala", "Maha", "Rainfed", 2023, 1.5),
    ("Paddy", "Kalutara", "Yala", "Rainfed", 2025, 1.0),
    ("Paddy", "Ampara (East)", "Maha", "Irrigated", 2024, 3.0),
    ("Paddy", "Hambantota", "Yala", "Irrigated", 2023, 2.0),
    ("Paddy", "Kandy", "Maha", "Rainfed", 2025, 1.2),
    ("Paddy", "Batticaloa", "Maha", "Irrigated", 2024, 2.0),
    ("Paddy", "Trincomalee", "Yala", "Irrigated", 2025, 1.8),
    ("Paddy", "Mannar", "Maha", "Irrigated", 2023, 2.5),
    ("Paddy", "Mahaweli System B", "Yala", "Irrigated", 2024, 2.0),
    ("Paddy", "Mahaweli System C", "Maha", "Irrigated", 2025, 2.2),
    ("Paddy", "Mahaweli System H", "Yala", "Irrigated", 2023, 1.5),
    ("Paddy", "Udawalawa", "Maha", "Irrigated", 2024, 2.0),
    ("Paddy", "Gampaha", "Yala", "Rainfed", 2025, 1.0),
    
    # Non-Paddy / Pooled profiles (15)
    ("Big Onion", "Matale", "Yala", "Irrigated", 2024, 1.0),
    ("Maize", "Anuradhapura", "Maha", "Unspecified", 2025, 2.0),
    ("Green Chilli", "Kandy", "Yala", "Irrigated", 2023, 0.5),
    ("Red Onion", "Jaffna", "Maha", "Irrigated", 2025, 1.0),
    ("Potato", "Nuwara Eliya", "Maha", "Irrigated", 2024, 1.5),
    ("Tomato", "Badulla", "Yala", "Irrigated", 2023, 0.8),
    ("Brinjal", "Kurunegala", "Maha", "Unspecified", 2025, 1.0),
    ("Cabbage", "Nuwara Eliya", "Yala", "Irrigated", 2024, 1.0),
    ("Carrot", "Badulla", "Maha", "Irrigated", 2025, 0.75),
    ("Soybean", "Anuradhapura", "Yala", "Irrigated", 2023, 2.0),
    ("Black Gram", "Vavuniya", "Maha", "Rainfed", 2024, 1.5),
    ("Cowpea", "Monaragala", "Yala", "Rainfed", 2025, 1.0),
    ("Kurakkan", "Hambantota", "Maha", "Rainfed", 2023, 1.2),
    ("Groundnut", "Monaragala", "Maha", "Rainfed", 2024, 1.0),
    ("Pumpkin", "Matale", "Yala", "Unspecified", 2025, 1.0),
]

def run_cold_latency_benchmarks():
    print("=" * 85)
    print("       COLD LATENCY BENCHMARK: 30 DIVERSE PROFILES (CACHE CLEARED PER CALL)       ")
    print("=" * 85)
    print(f"Profiles count: {len(PROFILES)} (15 Paddy, 15 Pooled crops)")
    print(f"Profile cache size: 256 entries (@functools.lru_cache(maxsize=256))")
    print(f"Cache key signature: (scope, crop, district, season, irrigation, year, model_choice)")
    print("Includes location, season, irrigation, year, model selector, and prev-wage lookup.\n")

    models = ["tree", "dl", "ensemble"]
    results = {m: [] for m in models}

    for run in range(1, 6):
        print(f"--- TRIAL {run} OF 5 ---")
        print(f"{'Model':<12} | {'p50 (ms)':<10} | {'p95 (ms)':<10} | {'Max (ms)':<10} | {'Mean (ms)':<10} | {'p95 < 500ms?':<12}")
        print("-" * 75)
        
        for m in models:
            times_ms = []
            for crop, dist, season, irr, yr, acres in PROFILES:
                req = SimulateRequest(
                    crop=crop,
                    district=dist,
                    season=season,
                    irrigation=irr,
                    year=yr,
                    area_acres=acres,
                    model=m
                )
                
                # Explicitly invalidate/clear profile cache before each call
                _predict_profile.cache_clear()
                
                t0 = time.perf_counter()
                simulate(req)
                t1 = time.perf_counter()
                
                times_ms.append((t1 - t0) * 1000.0)
                
            arr = np.array(times_ms)
            p50 = float(np.percentile(arr, 50))
            p95 = float(np.percentile(arr, 95))
            max_t = float(np.max(arr))
            mean_t = float(np.mean(arr))
            under_500 = "YES (PASS)" if p95 < 500.0 else "NO (FAIL)"
            
            results[m].append({"p50": p50, "p95": p95, "max": max_t, "mean": mean_t})
            print(f"{m:<12} | {p50:>8.2f} ms | {p95:>8.2f} ms | {max_t:>8.2f} ms | {mean_t:>8.2f} ms | {under_500:<12}")
        print()

if __name__ == "__main__":
    run_cold_latency_benchmarks()
