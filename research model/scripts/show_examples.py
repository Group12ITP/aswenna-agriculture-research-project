import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app
from app import simulate, SimulateRequest, predict_requirements, RequirementRequest

def dump_example(title, req_sim, req_pred):
    res = simulate(req_sim)
    pred = predict_requirements(req_pred)
    print("="*75)
    print(title)
    print("="*75)
    print("Total Expenditure Range:", res["pricing"]["expenditure_range_rs"])
    print("Applied Quantities:")
    for k, v in res["applied_quantities"].items():
        val_str = f"{v['value']:8.1f}" if v['value'] is not None else "    None"
        print(f"  {k:15s}: {val_str} ({v['source']})")
    print("Predicted Components (total for field):")
    if pred["seed"]:
        st = pred["seed"]["total"]
        print(f"  Seed:        point={st['value']:6.1f} [{st['low']:6.1f}, {st['high']:6.1f}] kg")
    for f in ["urea", "tsp", "mop"]:
        b = pred["fertilizer"].get(f)
        if b:
            ft = b["total"]
            print(f"  {f.upper():10s}:  point={ft['value']:6.1f} [{ft['low']:6.1f}, {ft['high']:6.1f}] kg")
    if pred["labour"]:
        ld = pred["labour"]["total_labour_days"]["total"]
        print(f"  Labour Days: point={ld['value']:6.1f} [{ld['low']:6.1f}, {ld['high']:6.1f}] days")
        if "wage_rate_rs_per_day" in pred["labour"]:
            wg = pred["labour"]["wage_rate_rs_per_day"]
            print(f"  Wage Rate:   point={wg['value']:6.1f} [{wg['low']:6.1f}, {wg['high']:6.1f}] Rs/day")
        if "expected_labour_cost_rs" in pred["labour"]:
            lc = pred["labour"]["expected_labour_cost_rs"]
            print(f"  Labour Cost: point={lc['value']:8d} [{lc['low']:8d}, {lc['high']:8d}] Rs")

if __name__ == "__main__":
    dump_example("1. PADDY (Anuradhapura, Maha, Irrigated, 2.0 acres; seed=100kg, urea=120kg)",
                 SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=2.0, seed_kg_total=100, urea_kg_total=120),
                 RequirementRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=2.0))

    dump_example("2. BIG ONION (Kandy, Maha, Unspecified, 1.0 acre)",
                 SimulateRequest(crop="Big Onion", season="Maha", district="Kandy", irrigation="Unspecified", area_acres=1.0),
                 RequirementRequest(crop="Big Onion", season="Maha", district="Kandy", irrigation="Unspecified", area_acres=1.0))

    dump_example("3. MAIZE (Anuradhapura, Maha, Unspecified, 1.0 acre)",
                 SimulateRequest(crop="Maize", season="Maha", district="Anuradhapura", irrigation="Unspecified", area_acres=1.0),
                 RequirementRequest(crop="Maize", season="Maha", district="Anuradhapura", irrigation="Unspecified", area_acres=1.0))
