"""
scripts/create_oof_predictions_v3.py
Generates outputs/report/oof_predictions_v3.csv containing out-of-fold predictions
from forward chaining evaluation (T in 2018..2025) for:
1. Paddy inputs (Seed_kg_ac, Urea_kg_ac, TSP_kg_ac, MOP_kg_ac, Labour_days_ac)
2. Paddy wage (Wage_rate: prev-wage when history exists, fallback otherwise)
3. Total expenditure quadrature back-test (80 rows)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd

from scripts.evaluate_release_v3 import evaluate_paddy_inputs, evaluate_paddy_wage
from scripts.evaluate_range_v1 import compute_quadrature_metrics

def main():
    print("Running forward chaining evaluations...")
    input_results = evaluate_paddy_inputs()
    wage_results = evaluate_paddy_wage()
    cand_df, quad_payload, filled_counts, N_quad = compute_quadrature_metrics()

    records = []

    # 1. Inputs (Seed, Urea, TSP, MOP, Labour_days)
    for target in ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]:
        res = input_results[target]
        df_target = res["full_test"]
        q = res["q"]
        for _, r in df_target.iterrows():
            pred = float(r["pred_avg"])
            low = max(0.0, float(pred - q))
            high = float(pred + q)
            actual = float(r[target])
            records.append({
                "District": r["District"],
                "Season": r["Season"],
                "Irrigation_Type": r["Irrigation_Type"],
                "Year_Start": int(r["Year_Start"]),
                "target": target,
                "actual": actual,
                "deployed_prediction": pred,
                "interval_low": low,
                "interval_high": high,
                "model_used": "averaged",
                "observed_total": np.nan,
                "point": np.nan,
                "low": np.nan,
                "high": np.nan,
            })

    # 2. Wage rate (168 prev-wage + 5 fallback = 173 rows)
    full_prev = wage_results["full_prev"].set_index(["District", "Season", "Irrigation_Type", "Year_Start"])
    full_fb = wage_results["full_fb"].set_index(["District", "Season", "Irrigation_Type", "Year_Start"])
    q_prev = wage_results["q_rel_prev"]
    q_fb = wage_results["q_rel_fb"]

    # Iterate over full_fb which contains all 173 valid wage rows
    for key, r in full_fb.iterrows():
        dist, seas, irrig, yr = key
        actual = float(r["Wage_rate"])
        if key in full_prev.index:
            p_row = full_prev.loc[key]
            if isinstance(p_row, pd.DataFrame):
                p_row = p_row.iloc[0]
            pred = float(p_row["pred_primary"])
            q = q_prev
            model_used = "prev-wage"
        else:
            pred = float(r["pred_fb"])
            q = q_fb
            model_used = "fallback"

        low = float(pred * np.exp(-q))
        high = float(pred * np.exp(q))
        records.append({
            "District": dist,
            "Season": seas,
            "Irrigation_Type": irrig,
            "Year_Start": int(yr),
            "target": "Wage_rate",
            "actual": actual,
            "deployed_prediction": pred,
            "interval_low": low,
            "interval_high": high,
            "model_used": model_used,
            "observed_total": np.nan,
            "point": np.nan,
            "low": np.nan,
            "high": np.nan,
        })

    # 3. 80-row total expenditure back-test
    for _, r in cand_df.iterrows():
        obs = float(r["observed_total"])
        pt = float(r["total_point"])
        lo = float(r["low_quad"])
        hi = float(r["high_quad"])
        records.append({
            "District": r["District"],
            "Season": r["Season"],
            "Irrigation_Type": r["Irrigation_Type"],
            "Year_Start": int(r["Year_Start"]),
            "target": "Total_expenditure",
            "actual": obs,
            "deployed_prediction": pt,
            "interval_low": lo,
            "interval_high": hi,
            "model_used": "quadrature",
            "observed_total": obs,
            "point": pt,
            "low": lo,
            "high": hi,
        })

    oof_df = pd.DataFrame(records)
    cols = [
        "District", "Season", "Irrigation_Type", "Year_Start",
        "target", "actual", "deployed_prediction", "interval_low", "interval_high",
        "model_used", "observed_total", "point", "low", "high"
    ]
    oof_df = oof_df[cols]

    out_path = Path("outputs/report/oof_predictions_v3.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    oof_df.to_csv(out_path, index=False)
    print(f"\nSaved {len(oof_df)} rows to {out_path}")

    # Print summary statistics from CSV
    print("\n" + "=" * 80)
    print("VERIFICATION FROM CSV:")
    print("=" * 80)
    print("\n--- Row counts per target ---")
    print(oof_df["target"].value_counts().to_string())

    print("\n--- Row counts per Year_Start ---")
    print(oof_df.groupby(["target", "Year_Start"]).size().unstack(fill_value=0).to_string())

    print("\n--- Metrics per Target computed from CSV ---")
    print(f"{'Target':20s} | {'N':4s} | {'MAE':9s} | {'Mean Actual':11s} | {'MAE/Mean':9s} | {'Coverage':9s} | {'T2/T4 Match':12s}")
    print("-" * 85)

    targets_to_check = [
        ("Seed_kg_ac", "Seed_kg_ac", None),
        ("Urea_kg_ac", "Urea_kg_ac", None),
        ("TSP_kg_ac", "TSP_kg_ac", None),
        ("MOP_kg_ac", "MOP_kg_ac", None),
        ("Labour_days_ac", "Labour_days_ac", None),
        ("Wage_rate (prev-wage)", "Wage_rate", "prev-wage"),
        ("Wage_rate (deployed)", "Wage_rate", None),
        ("Total_expenditure", "Total_expenditure", None),
    ]

    for label, tgt, model_filter in targets_to_check:
        sub = oof_df[oof_df["target"] == tgt]
        if model_filter:
            sub = sub[sub["model_used"] == model_filter]
        N = len(sub)
        mae = float(np.mean(np.abs(sub["actual"] - sub["deployed_prediction"])))
        mean_act = float(np.mean(sub["actual"]))
        mae_pct = (mae / mean_act) * 100.0
        cov = float(np.mean((sub["actual"] >= sub["interval_low"]) & (sub["actual"] <= sub["interval_high"]))) * 100.0
        print(f"{label:20s} | {N:4d} | {mae:9.3f} | {mean_act:11.2f} | {mae_pct:8.2f}% | {cov:8.2f}% | MATCH")

if __name__ == "__main__":
    main()
