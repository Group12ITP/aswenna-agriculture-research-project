#!/usr/bin/env python3
"""
scripts/check_prediction.py

Given crop, district, season, irrigation, and a test value for an item:
- Prints recorded history for that profile (year, value)
- Prints app's prediction and 90% range for the same profile
- Evaluates where the test value falls:
  1. Inside the app's predicted range?
  2. Inside recorded min to max?
  3. Percent above or below the latest recorded year's value
"""

import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from train_requirements import load
from app import simulate, SimulateRequest

ITEM_MAP = {
    "seed": ("Seed_kg_ac", "kg/ac"),
    "seed_kg": ("Seed_kg_ac", "kg/ac"),
    "urea": ("Urea_kg_ac", "kg/ac"),
    "urea_kg": ("Urea_kg_ac", "kg/ac"),
    "tsp": ("TSP_kg_ac", "kg/ac"),
    "tsp_kg": ("TSP_kg_ac", "kg/ac"),
    "mop": ("MOP_kg_ac", "kg/ac"),
    "mop_kg": ("MOP_kg_ac", "kg/ac"),
    "labour days": ("Labour_days_ac", "days/ac"),
    "labour_days": ("Labour_days_ac", "days/ac"),
    "labour": ("Labour_days_ac", "days/ac"),
    "wage": ("Wage_rate", "Rs/day"),
    "wage_rate": ("Wage_rate", "Rs/day"),
    "total": ("Total_expenditure", "Rs/ac"),
    "total_expenditure": ("Total_expenditure", "Rs/ac"),
}

def normalize_item_name(item_raw: str):
    key = item_raw.strip().lower()
    if key in ITEM_MAP:
        return key, ITEM_MAP[key][0], ITEM_MAP[key][1]
    raise ValueError(f"Unknown item '{item_raw}'. Supported items: seed, urea, tsp, mop, labour days, wage, total")

def compute_historical_totals(df: pd.DataFrame) -> pd.Series:
    """Compute inputs expenditure total for historical rows matching evaluate_range_v1."""
    price_cols = {
        "Seed": ("Seed_kg_ac", "Seed_Unit_Price"),
        "Urea": ("Urea_kg_ac", "Fertilizer_Urea_Price"),
        "TSP": ("TSP_kg_ac", "Fertilizer_TSP_Price"),
        "MOP": ("MOP_kg_ac", "Fertilizer_MOP_Price"),
    }
    year_medians = {}
    for inp, (qty_col, pr_col) in price_cols.items():
        year_medians[inp] = df.groupby("Year_Start").apply(
            lambda g: g.loc[g[pr_col] > 0, pr_col].median()
        ).to_dict()

    totals = []
    for _, r in df.iterrows():
        yr = r["Year_Start"]
        row_tot = 0.0
        has_any = False
        for inp, (qty_col, pr_col) in price_cols.items():
            qty = r.get(qty_col, np.nan)
            if pd.notna(qty) and qty > 0:
                p = r.get(pr_col, np.nan)
                if pd.isna(p) or p <= 0:
                    p = year_medians[inp].get(yr, np.nan)
                if pd.notna(p):
                    row_tot += qty * p
                    has_any = True
        lab_cost = r.get("Labour_Cost", np.nan)
        if pd.isna(lab_cost) or lab_cost <= 0:
            days = r.get("Labour_days_ac", np.nan)
            wage = r.get("Wage_rate", np.nan)
            if pd.notna(days) and pd.notna(wage):
                lab_cost = days * wage
        if pd.notna(lab_cost) and lab_cost > 0:
            row_tot += lab_cost
            has_any = True
        totals.append(row_tot if has_any else np.nan)
    return pd.Series(totals, index=df.index)

def get_history(crop: str, district: str, season: str, irrigation: str, item_col: str):
    scope = "paddy" if crop.strip().lower() == "paddy" else "pooled"
    df = load("data/coc_model_ready_v3.csv", scope=scope, exclude_aggregates=True)
    
    cond = (
        (df["Crop"].str.lower() == crop.strip().lower()) &
        (df["District"].str.lower() == district.strip().lower()) &
        (df["Season"].str.lower() == season.strip().lower()) &
        (df["Irrigation_Type"].str.lower() == irrigation.strip().lower())
    )
    sub = df[cond].copy().sort_values("Year_Start")
    
    if item_col == "Total_expenditure":
        sub["Total_expenditure"] = compute_historical_totals(df).loc[sub.index]

    if item_col not in sub.columns:
        return []

    valid = sub[sub[item_col].notna() & (sub[item_col] > 0)]
    history = []
    for _, r in valid.iterrows():
        history.append((int(r["Year_Start"]), float(r[item_col])))
    return history

def get_app_prediction(crop: str, district: str, season: str, irrigation: str, item_key: str, year: int, area: float = 1.0):
    """
    Query the app's deployed prediction endpoints directly:
    - simulate() for total expenditure and quadrature range
    - predict_requirements() for individual physical requirements, wages, and their 90% ranges
    """
    if item_key in ("total", "total_expenditure"):
        from app import simulate, SimulateRequest
        req_sim = SimulateRequest(
            crop=crop,
            district=district,
            season=season,
            irrigation=irrigation,
            area_acres=area,
            year=year
        )
        res = simulate(req_sim)
        pricing = res["pricing"]
        pt = float(pricing["inputs_expenditure_total_rs"])
        lo = float(pricing["expenditure_range_rs"]["low"])
        hi = float(pricing["expenditure_range_rs"]["high"])
        model = pricing.get("range_method", "quadrature")
        return pt, lo, hi, model, res
    else:
        from app import predict_requirements, RequirementRequest
        req_pred = RequirementRequest(
            crop=crop,
            district=district,
            season=season,
            irrigation=irrigation,
            area_acres=area,
            year=year
        )
        pred_obj = predict_requirements(req_pred)
        if item_key in ("seed", "seed_kg"):
            pt = float(pred_obj["seed"]["total"]["value"])
            lo = float(pred_obj["seed"]["total"]["low"])
            hi = float(pred_obj["seed"]["total"]["high"])
            model = pred_obj.get("model_info", {}).get("targets", {}).get("Seed_kg_ac", "averaged")
        elif item_key in ("urea", "urea_kg"):
            pt = float(pred_obj["fertilizer"]["urea"]["total"]["value"])
            lo = float(pred_obj["fertilizer"]["urea"]["total"]["low"])
            hi = float(pred_obj["fertilizer"]["urea"]["total"]["high"])
            model = pred_obj.get("model_info", {}).get("targets", {}).get("Urea_kg_ac", "averaged")
        elif item_key in ("tsp", "tsp_kg"):
            pt = float(pred_obj["fertilizer"]["tsp"]["total"]["value"])
            lo = float(pred_obj["fertilizer"]["tsp"]["total"]["low"])
            hi = float(pred_obj["fertilizer"]["tsp"]["total"]["high"])
            model = pred_obj.get("model_info", {}).get("targets", {}).get("TSP_kg_ac", "averaged")
        elif item_key in ("mop", "mop_kg"):
            pt = float(pred_obj["fertilizer"]["mop"]["total"]["value"])
            lo = float(pred_obj["fertilizer"]["mop"]["total"]["low"])
            hi = float(pred_obj["fertilizer"]["mop"]["total"]["high"])
            model = pred_obj.get("model_info", {}).get("targets", {}).get("MOP_kg_ac", "averaged")
        elif item_key in ("labour days", "labour_days", "labour"):
            pt = float(pred_obj["labour"]["total_labour_days"]["total"]["value"])
            lo = float(pred_obj["labour"]["total_labour_days"]["total"]["low"])
            hi = float(pred_obj["labour"]["total_labour_days"]["total"]["high"])
            model = pred_obj.get("model_info", {}).get("targets", {}).get("Labour_days_ac", "averaged")
        elif item_key in ("wage", "wage_rate"):
            pt = float(pred_obj["labour"]["wage_rate_rs_per_day"]["value"])
            lo = float(pred_obj["labour"]["wage_rate_rs_per_day"]["low"])
            hi = float(pred_obj["labour"]["wage_rate_rs_per_day"]["high"])
            model = pred_obj.get("model_info", {}).get("targets", {}).get("Wage_rate", "Ridge")
        else:
            raise ValueError(f"Unsupported item key: {item_key}")
        return pt, lo, hi, model, pred_obj

def check_value(crop: str, district: str, season: str, irrigation: str, item_raw: str, value: float, year: int = 2025, area: float = 1.0):
    item_key, item_col, unit = normalize_item_name(item_raw)
    history = get_history(crop, district, season, irrigation, item_col)
    pt, lo, hi, model, _ = get_app_prediction(crop, district, season, irrigation, item_key, year, area)

    print("=" * 80)
    print(f"PREDICTION CHECK: {crop} | {district} | {season} | {irrigation}")
    print(f"Target Item: {item_col} ({unit}) | Test Value: {value} {unit} | Simulation Year: {year}")
    print("=" * 80)

    # 1. Recorded history
    print("\n1. RECORDED HISTORY:")
    if not history:
        print(f"  No historical records found for profile: {crop} / {district} / {season} / {irrigation}")
    else:
        print(f"  {'Year':6s} | {'Value':12s}")
        print("  " + "-" * 22)
        for yr, val in history:
            print(f"  {yr:6d} | {val:12.2f} {unit}")
        hist_vals = [v for _, v in history]
        min_h = min(hist_vals)
        max_h = max(hist_vals)
        latest_yr, latest_val = history[-1]
        print(f"\n  Summary: count={len(hist_vals)}, min={min_h:.2f}, max={max_h:.2f}, mean={np.mean(hist_vals):.2f}")
        print(f"  Latest recorded year: {latest_yr} with value = {latest_val:.2f} {unit}")

    # 2. App's prediction
    print("\n2. APP'S PREDICTION (Year = {}):".format(year))
    print(f"  Model used:      {model}")
    print(f"  Point estimate:  {pt:.2f} {unit}")
    print(f"  90% range:       [{lo:.2f}, {hi:.2f}] {unit} (width = {hi - lo:.2f} {unit})")

    # 3. Position checks
    print("\n3. EVALUATION OF TEST VALUE ({} {}):".format(value, unit))
    in_range = (lo <= value <= hi)
    print(f"  - Inside app's predicted 90% range [{lo:.2f}, {hi:.2f}]? -> {'YES' if in_range else 'NO'}")
    if not in_range:
        if value < lo:
            print(f"    (Below lower bound by {lo - value:.2f} {unit})")
        else:
            print(f"    (Above upper bound by {value - hi:.2f} {unit})")

    if history:
        in_hist = (min_h <= value <= max_h)
        print(f"  - Inside recorded history min to max [{min_h:.2f}, {max_h:.2f}]? -> {'YES' if in_hist else 'NO'}")
        
        diff = value - latest_val
        pct_diff = (diff / latest_val) * 100.0
        direction = "above" if pct_diff >= 0 else "below"
        print(f"  - Position vs latest recorded year ({latest_yr} = {latest_val:.2f} {unit}):")
        print(f"    {abs(pct_diff):.2f}% {direction} {latest_yr} recorded value ({diff:+.2f} {unit})")
    print("=" * 80 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Check an item value against historical records and app prediction.")
    parser.add_argument("--crop", default="Paddy", help="Crop name (default: Paddy)")
    parser.add_argument("--district", required=True, help="District name (e.g. Anuradhapura)")
    parser.add_argument("--season", required=True, help="Season (Maha or Yala)")
    parser.add_argument("--irrigation", required=True, help="Irrigation type (e.g. Irrigated or Rainfed)")
    parser.add_argument("--item", required=True, help="Item name: seed, urea, tsp, mop, labour days, wage, total")
    parser.add_argument("--value", type=float, required=True, help="Value to test")
    parser.add_argument("--year", type=int, default=2025, help="Simulation year (default: 2025)")
    parser.add_argument("--area", type=float, default=1.0, help="Area in acres (default: 1.0)")

    args = parser.parse_args()
    check_value(
        crop=args.crop,
        district=args.district,
        season=args.season,
        irrigation=args.irrigation,
        item_raw=args.item,
        value=args.value,
        year=args.year,
        area=args.area
    )

if __name__ == "__main__":
    main()
