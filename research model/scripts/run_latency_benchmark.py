import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from test_api import benchmark_model

def run_3_times():
    print("=" * 80)
    print("               /simulate LATENCY BENCHMARK: 3 CONSECUTIVE RUNS        ")
    print("=" * 80)
    for run in range(1, 4):
        print(f"\n--- RUN {run} (100 requests each, warmup included) ---")
        print(f"{'Model':<12} | {'p50 (ms)':<10} | {'p95 (ms)':<10} | {'Mean (ms)':<10} | {'Min (ms)':<10} | {'Max (ms)':<10}")
        print("-" * 75)
        for m in ["tree", "dl", "ensemble"]:
            b = benchmark_model(m, num_requests=100)
            print(
                f"{b['model']:<12} | {b['p50_ms']:>8.2f} ms | {b['p95_ms']:>8.2f} ms | "
                f"{b['mean_ms']:>8.2f} ms | {b['min_ms']:>8.2f} ms | {b['max_ms']:>8.2f} ms"
            )

if __name__ == "__main__":
    run_3_times()
