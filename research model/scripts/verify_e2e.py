import urllib.request
import urllib.parse
import json

def get_json(url):
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode('utf-8'))

def post_json(url, data):
    body = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode('utf-8'))

def run_e2e_checks():
    express_base = "http://127.0.0.1:5000"
    vite_base = "http://localhost:5173"

    print("=" * 80)
    print("                      END-TO-END VERIFICATION CHECKS                 ")
    print("=" * 80)

    # 0. Vite frontend check
    try:
        with urllib.request.urlopen(vite_base) as resp:
            print(f"[1/6] Vite Frontend HTML Load: HTTP {resp.status} (OK)")
    except Exception as e:
        print(f"[1/6] Vite Frontend HTML Load: Failed ({e})")

    # 1. Default Load
    default_payload = {
        "crop": "Paddy",
        "district": "Anuradhapura",
        "season": "Maha",
        "irrigation": "Irrigated",
        "area_acres": 2.0
    }
    res_default = post_json(f"{express_base}/api/simulate", default_payload)
    print("\n[2/6] Default Simulation Load (Anuradhapura, Maha, Irrigated, 2.0 ac):")
    print(f"  Model Used: {res_default.get('model_used')}")
    print(f"  Total Cost Rs: {res_default['pricing']['inputs_expenditure_total_rs']:,} Rs")
    print(f"  Expenditure Range: [{res_default['pricing']['expenditure_range_rs']['low']:,}, {res_default['pricing']['expenditure_range_rs']['high']:,}] Rs")
    print(f"  Applied Seed: {res_default['applied_quantities']['seed_kg']}")
    print(f"  Applied Wage: {res_default['applied_quantities']['wage_rate']}")

    # 2. Slider Move
    slider_payload = dict(default_payload)
    slider_payload["seed_kg_total"] = 100.0
    slider_payload["urea_kg_total"] = 120.0
    res_slider = post_json(f"{express_base}/api/simulate", slider_payload)
    print("\n[3/6] Slider Move (seed=100kg, urea=120kg user overrides):")
    print(f"  Seed Source: {res_slider['applied_quantities']['seed_kg']['source']} (value={res_slider['applied_quantities']['seed_kg']['value']})")
    print(f"  Urea Source: {res_slider['applied_quantities']['urea_kg']['source']} (value={res_slider['applied_quantities']['urea_kg']['value']})")
    print(f"  TSP Source:  {res_slider['applied_quantities']['tsp_kg']['source']} (value={res_slider['applied_quantities']['tsp_kg']['value']})")
    print(f"  Total Cost with Overrides: {res_slider['pricing']['inputs_expenditure_total_rs']:,} Rs")
    print(f"  Expenditure Range: [{res_slider['pricing']['expenditure_range_rs']['low']:,}, {res_slider['pricing']['expenditure_range_rs']['high']:,}] Rs")

    # 3. DL Warning
    dl_payload = dict(default_payload)
    dl_payload["model"] = "dl"
    res_dl = post_json(f"{express_base}/api/simulate", dl_payload)
    print("\n[4/6] DL Model Selector & Warning:")
    print(f"  Model Used: {res_dl.get('model_used')}")
    dl_warns = [w for w in res_dl.get("prediction", {}).get("warnings", []) if "experimental" in w.lower()]
    print(f"  DL Warning Shown: {dl_warns[0] if dl_warns else 'NOT FOUND'}")

    # 4. Year 2026 Warning
    y26_payload = dict(default_payload)
    y26_payload["year"] = 2026
    res_y26 = post_json(f"{express_base}/api/simulate", y26_payload)
    print("\n[5/6] Year 2026 Extrapolation Warning:")
    y26_warns = [w for w in res_y26.get("prediction", {}).get("warnings", []) if "beyond training data" in w.lower()]
    print(f"  Year Warning Shown: {y26_warns[0] if y26_warns else 'NOT FOUND'}")

    # 5. District With No Wage History
    no_hist_payload = {
        "crop": "Paddy",
        "district": "Kalutara",
        "season": "Maha",
        "irrigation": "Irrigated",
        "area_acres": 2.0
    }
    res_no_hist = post_json(f"{express_base}/api/simulate", no_hist_payload)
    print("\n[6/6] District / Irrigation with No Wage History (Kalutara, Irrigated):")
    print(f"  Model Used: {res_no_hist.get('model_used')}")
    wage_warns = [w for w in res_no_hist.get("prediction", {}).get("warnings", []) if "wage" in w.lower()]
    for w in wage_warns:
        print(f"  Wage Warning Shown: {w}")
    print(f"  Wage Rate Applied: {res_no_hist['applied_quantities']['wage_rate']['value']} Rs/day (fallback model)")

    # 6. Bulk Discount Page / Endpoint Check
    tiers_data = get_json(f"{express_base}/api/tiers")
    print("\n[Bonus] Bulk Discount / Tiers Configuration Load:")
    print(f"  Default Supplier: {tiers_data.get('default_supplier')}")
    print(f"  Suppliers Available: {list(tiers_data.get('suppliers', {}).keys())}")
    sup = tiers_data["suppliers"]["default"]
    items = sup.get("items", {})
    print(f"  Seed Tiers Count: {len(items['seed']['tiers'])}, Urea Tiers: {len(items['urea']['tiers'])}")
    print("=" * 80)


if __name__ == "__main__":
    run_e2e_checks()
