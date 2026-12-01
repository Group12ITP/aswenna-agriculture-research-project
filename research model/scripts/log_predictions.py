#!/usr/bin/env python3
"""
scripts/log_predictions.py

Saves prospective app predictions for Maha 2026 across every Paddy profile
with historical survey records in data/coc_model_ready_v3.csv.

Outputs:
  outputs/prospective/maha2026_predictions.csv
"""

import sys
import subprocess
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from train_requirements import load
from app import predict_requirements, RequirementRequest, simulate, SimulateRequest, STORE

def get_git_commit() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL)
        return out.decode().strip()[:10]
    except Exception:
        return "unknown"

def main():
    git_hash = get_git_commit()
    log_date = datetime.now().strftime("%Y-%m-%d")
    year = 2026
    season = "Maha"
    crop = "Paddy"

    # Identify all Paddy Maha profiles with history
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    maha = df[df["Season"] == season]
    profiles = maha[["District", "Irrigation_Type"]].drop_duplicates().sort_values(["District", "Irrigation_Type"])

    store = STORE["paddy"]
    m_wage = store["models"].get("Wage_rate")

    records = []

    for _, r in profiles.iterrows():
        dist = r["District"]
        irrig = r["Irrigation_Type"]

        # 1. Component predictions (Seed, Urea, TSP, MOP, Labour days, Wage)
        req_pred = RequirementRequest(
            crop=crop,
            district=dist,
            season=season,
            irrigation=irrig,
            area_acres=1.0,
            year=year
        )
        pred = predict_requirements(req_pred)

        # 2. Total simulation (Quadrature total expenditure)
        req_sim = SimulateRequest(
            crop=crop,
            district=dist,
            season=season,
            irrigation=irrig,
            area_acres=1.0,
            year=year
        )
        res_sim = simulate(req_sim)
        pricing = res_sim["pricing"]

        has_wage_hist = False
        if hasattr(m_wage, "has_history"):
            has_wage_hist = m_wage.has_history(dist, irrig)

        items_data = [
            ("Seed_kg_ac", "kg/ac", float(pred["seed"]["total"]["value"]), float(pred["seed"]["total"]["low"]), float(pred["seed"]["total"]["high"]), "averaged"),
            ("Urea_kg_ac", "kg/ac", float(pred["fertilizer"]["urea"]["total"]["value"]), float(pred["fertilizer"]["urea"]["total"]["low"]), float(pred["fertilizer"]["urea"]["total"]["high"]), "averaged"),
            ("TSP_kg_ac", "kg/ac", float(pred["fertilizer"]["tsp"]["total"]["value"]), float(pred["fertilizer"]["tsp"]["total"]["low"]), float(pred["fertilizer"]["tsp"]["total"]["high"]), "averaged"),
            ("MOP_kg_ac", "kg/ac", float(pred["fertilizer"]["mop"]["total"]["value"]), float(pred["fertilizer"]["mop"]["total"]["low"]), float(pred["fertilizer"]["mop"]["total"]["high"]), "averaged"),
            ("Labour_days_ac", "days/ac", float(pred["labour"]["total_labour_days"]["total"]["value"]), float(pred["labour"]["total_labour_days"]["total"]["low"]), float(pred["labour"]["total_labour_days"]["total"]["high"]), "averaged"),
            ("Wage_rate", "Rs/day", float(pred["labour"]["wage_rate_rs_per_day"]["value"]), float(pred["labour"]["wage_rate_rs_per_day"]["low"]), float(pred["labour"]["wage_rate_rs_per_day"]["high"]), "prev-wage" if has_wage_hist else "fallback"),
            ("Total_expenditure", "Rs/ac", float(pricing["inputs_expenditure_total_rs"]), float(pricing["expenditure_range_rs"]["low"]), float(pricing["expenditure_range_rs"]["high"]), "quadrature"),
        ]

        for item_name, unit, pt, lo, hi, model in items_data:
            records.append({
                "District": dist,
                "Season": season,
                "Irrigation_Type": irrig,
                "Year": year,
                "item": item_name,
                "point": pt,
                "low": lo,
                "high": hi,
                "unit": unit,
                "model_used": model,
                "git_commit": git_hash,
                "date": log_date,
            })

    out_df = pd.DataFrame(records)
    out_dir = Path("outputs/prospective")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_csv = out_dir / "maha2026_predictions.csv"
    out_df.to_csv(out_csv, index=False)

    print(f"Saved prospective predictions to {out_csv}")
    print(f"Total row count: {len(out_df)} rows ({len(profiles)} profiles x {len(items_data)} items)")
    print("\nFirst 5 rows:")
    print(out_df.head(5).to_string(index=False))

if __name__ == "__main__":
    main()
