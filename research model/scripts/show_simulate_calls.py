import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import simulate, SimulateRequest

def test_calls():
    # 1. District WITH history: Anuradhapura, Irrigated
    req_with = SimulateRequest(
        crop="Paddy",
        district="Anuradhapura",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0
    )
    res_with = simulate(req_with)
    print("=" * 80)
    print("1. /simulate CALL: DISTRICT WITH HISTORY (Anuradhapura, Irrigated)")
    print("=" * 80)
    print("model_used:", res_with.get("model_used"))
    print("warnings:")
    for w in res_with.get("prediction", {}).get("warnings", []):
        print(f"  - {w}")
    if not res_with.get("prediction", {}).get("warnings", []):
        print("  (None)")
    print("Wage Rate Applied:", res_with["applied_quantities"]["wage_rate"])

    # 2. District WITHOUT history: Colombo, Irrigated (or Kalutara, Irrigated)
    req_without = SimulateRequest(
        crop="Paddy",
        district="Colombo",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0
    )
    res_without = simulate(req_without)
    print("\n" + "=" * 80)
    print("2. /simulate CALL: DISTRICT WITHOUT HISTORY (Colombo, Irrigated)")
    print("=" * 80)
    print("model_used:", res_without.get("model_used"))
    print("warnings:")
    for w in res_without.get("prediction", {}).get("warnings", []):
        print(f"  - {w}")
    print("Wage Rate Applied:", res_without["applied_quantities"]["wage_rate"])

    # 3. Known district with UNSEEN irrigation history: Kalutara, Irrigated (Kalutara only has Rainfed)
    req_kalutara = SimulateRequest(
        crop="Paddy",
        district="Kalutara",
        season="Maha",
        irrigation="Irrigated",
        area_acres=2.0
    )
    res_kalutara = simulate(req_kalutara)
    print("\n" + "=" * 80)
    print("3. /simulate CALL: SEEN DISTRICT BUT NO HISTORY FOR IRRIGATION (Kalutara, Irrigated)")
    print("=" * 80)
    print("model_used:", res_kalutara.get("model_used"))
    print("warnings:")
    for w in res_kalutara.get("prediction", {}).get("warnings", []):
        print(f"  - {w}")
    print("Wage Rate Applied:", res_kalutara["applied_quantities"]["wage_rate"])

if __name__ == "__main__":
    test_calls()
