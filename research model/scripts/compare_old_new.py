import sys
import subprocess
import json
from pathlib import Path

# Helper to run simulation in a given directory
def run_in_dir(repo_dir):
    code = """
import sys
from pathlib import Path
sys.path.insert(0, ".")
import app
from app import simulate, SimulateRequest, predict_requirements, RequirementRequest

ex1_sim = SimulateRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=2.0, seed_kg_total=100, urea_kg_total=120)
ex1_pred = RequirementRequest(crop="Paddy", district="Anuradhapura", season="Maha", irrigation="Irrigated", area_acres=2.0)

ex2_sim = SimulateRequest(crop="Big Onion", season="Maha", district="Kandy", irrigation="Unspecified", area_acres=1.0)
ex2_pred = RequirementRequest(crop="Big Onion", season="Maha", district="Kandy", irrigation="Unspecified", area_acres=1.0)

ex3_sim = SimulateRequest(crop="Maize", season="Maha", district="Anuradhapura", irrigation="Unspecified", area_acres=1.0)
ex3_pred = RequirementRequest(crop="Maize", season="Maha", district="Anuradhapura", irrigation="Unspecified", area_acres=1.0)

def extract(sim_req, pred_req):
    res = simulate(sim_req)
    pred = predict_requirements(pred_req)
    
    # components (total for field)
    s = pred["seed"]["total"] if pred["seed"] else None
    u = pred["fertilizer"]["urea"]["total"] if pred["fertilizer"]["urea"] else None
    t = pred["fertilizer"]["tsp"]["total"] if pred["fertilizer"]["tsp"] else None
    m = pred["fertilizer"]["mop"]["total"] if pred["fertilizer"]["mop"] else None
    
    lab = pred["labour"]
    d = lab["total_labour_days"]["total"] if lab else None
    w = lab["wage_rate_rs_per_day"] if lab and "wage_rate_rs_per_day" in lab else None
    tot_rng = res["pricing"]["expenditure_range_rs"]
    
    return {
        "seed": s, "urea": u, "tsp": t, "mop": m,
        "days": d, "wage": w, "total_range": tot_rng
    }

out = {
    "Paddy": extract(ex1_sim, ex1_pred),
    "Big Onion": extract(ex2_sim, ex2_pred),
    "Maize": extract(ex3_sim, ex3_pred)
}
import json
print("__JSON_START__" + json.dumps(out))
"""
    python_exe = Path(".venv/Scripts/python.exe").resolve()
    cmd = [str(python_exe), "-c", code]
    p = subprocess.run(cmd, cwd=repo_dir, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"Error in {repo_dir}: {p.stderr}")
    out_str = p.stdout
    json_part = out_str.split("__JSON_START__")[-1].strip()
    return json.loads(json_part)

def main():
    old_dir = Path("../temp_pre_release").resolve()
    new_dir = Path(".").resolve()
    
    old_res = run_in_dir(old_dir)
    new_res = run_in_dir(new_dir)
    
    for case in ["Paddy", "Big Onion", "Maize"]:
        print("=" * 90)
        print(f"CASE: {case.upper()}")
        print("=" * 90)
        o = old_res[case]
        n = new_res[case]
        
        comps = [
            ("Seed (kg)", "seed"),
            ("Urea (kg)", "urea"),
            ("TSP (kg)", "tsp"),
            ("MOP (kg)", "mop"),
            ("Labour Days", "days"),
            ("Wage (Rs/day)", "wage"),
        ]
        
        print(f"{'Component':<15} | {'OLD Point':<10} | {'OLD 90% Range':<22} | {'NEW Point':<10} | {'NEW 90% Range':<22}")
        print("-" * 88)
        for label, k in comps:
            co = o.get(k)
            cn = n.get(k)
            
            so = f"{co['value']:6.1f}" if co else "   None"
            ro = f"[{co['low']:6.1f}, {co['high']:6.1f}]" if co else "      None"
            
            sn = f"{cn['value']:6.1f}" if cn else "   None"
            rn = f"[{cn['low']:6.1f}, {cn['high']:6.1f}]" if cn else "      None"
            
            print(f"{label:<15} | {so:<10} | {ro:<22} | {sn:<10} | {rn:<22}")
            
        print("-" * 88)
        to = o["total_range"]
        tn = n["total_range"]
        print(f"{'TOTAL EXP (Rs)':<15} | {'-':<10} | [{to['low']:>8d}, {to['high']:>8d}]       | {'-':<10} | [{tn['low']:>8d}, {tn['high']:>8d}]")
        print()

if __name__ == "__main__":
    main()
