"""
Wage rate forward chaining across 6 model variants (paddy, T in 2018..2025):
Requirements:
- prev_wage defined strictly: most recent row with Year_Start < row's own Year_Start
  (no same-year information) for training and test rows alike.
- Distribution of months since that previous observation for test rows.
- Variants:
  (a) baseline Ridge[log];
  (b) + log_prev_wage;
  (c) + log_ccpi lagged 0 months (the existing column);
  (d) + log_ccpi lagged 6 months before the existing month;
  (e) + log_ccpi lagged 12 months before the existing month;
  (f) + log_prev_wage + the better of (d) and (e).
- Metrics: per-T MAE, signed error, n, mean across T, row-weighted MAE, and 2022/2023 values.
- Splice factor check: largest difference in log_ccpi_level between current month-specific
  factors and single factor (2022 annual average ratio). Rerun (c) if diff > 0.02.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error

from train_requirements import load, CAT, NUM
from model_utils import LogTargetWrapper

# Monthly CCPI series verified from DCS official releases (Base 2013 and Base 2021)
RATIO_MAR = 129.7 / 164.9  # 0.786537
RATIO_SEP = 189.3 / 244.7  # 0.773600

RAW_CCPI = {
    (2014, 3): 104.2 * RATIO_MAR,
    (2014, 9): 106.1 * RATIO_SEP,
    (2015, 3): 105.8 * RATIO_MAR,
    (2015, 9): 107.3 * RATIO_SEP,
    (2016, 3): 108.6 * RATIO_MAR,
    (2016, 9): 111.8 * RATIO_SEP,
    (2017, 3): 116.5 * RATIO_MAR,
    (2017, 9): 119.7 * RATIO_SEP,
    (2018, 3): 121.4 * RATIO_MAR,
    (2018, 9): 124.9 * RATIO_SEP,
    (2019, 3): 126.6 * RATIO_MAR,
    (2019, 9): 131.1 * RATIO_SEP,
    (2020, 3): 133.4 * RATIO_MAR,
    (2020, 9): 136.3 * RATIO_SEP,
    (2021, 3): 138.9 * RATIO_MAR,
    (2021, 9): 144.1 * RATIO_SEP,
    (2022, 3): 129.7,
    (2022, 9): 189.3,
    (2023, 3): 195.0,
    (2023, 9): 191.8,
    (2024, 3): 196.7,
    (2024, 9): 190.9,
    (2025, 3): 191.6,
    (2025, 9): 193.7,
    (2026, 3): 195.8,
    (2026, 9): 209.1,
}

def get_ccpi_level(yr, m):
    return RAW_CCPI[(yr, m)]

def prepare_wage_data():
    df = load("data/coc_model_ready_v2.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Wage_rate"].notna()].copy()
    paddy["month_idx"] = paddy["Year_Start"] * 12 + np.where(paddy["Season"] == "Maha", 9, 3)
    paddy = paddy.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)

    prev_wages = []
    months_since = []

    for i, r in paddy.iterrows():
        # strictly Year_Start less than row's own Year_Start (no same-year)
        earlier = paddy[(paddy["District"] == r["District"]) & 
                        (paddy["Irrigation_Type"] == r["Irrigation_Type"]) & 
                        (paddy["Year_Start"] < r["Year_Start"])]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_row = earlier.loc[best_idx]
            prev_wages.append(prev_row["Wage_rate"])
            months_since.append(r["month_idx"] - prev_row["month_idx"])
        else:
            prev_wages.append(np.nan)
            months_since.append(np.nan)

    paddy["prev_wage"] = prev_wages
    paddy["months_since_prev"] = months_since
    paddy["log_prev_wage"] = np.log(paddy["prev_wage"])

    # Compute lags
    log_lag0 = []
    log_lag6 = []
    log_lag12 = []

    for i, r in paddy.iterrows():
        yr = int(r["Year_Start"])
        s = r["Season"]
        if s == "Maha":
            l0 = np.log(get_ccpi_level(yr, 9))
            l6 = np.log(get_ccpi_level(yr, 3))
            l12 = np.log(get_ccpi_level(yr - 1, 9))
        else:
            l0 = np.log(get_ccpi_level(yr, 3))
            l6 = np.log(get_ccpi_level(yr - 1, 9))
            l12 = np.log(get_ccpi_level(yr - 1, 3))
        log_lag0.append(round(l0, 5))
        log_lag6.append(round(l6, 5))
        log_lag12.append(round(l12, 5))

    paddy["log_ccpi_lag0"] = log_lag0
    paddy["log_ccpi_lag6"] = log_lag6
    paddy["log_ccpi_lag12"] = log_lag12

    # Common rows filter: non-null across all candidate variant features
    valid_mask = (paddy["prev_wage"].notna() & 
                  paddy["log_ccpi_lag0"].notna() & 
                  paddy["log_ccpi_lag6"].notna() & 
                  paddy["log_ccpi_lag12"].notna())

    d = paddy[valid_mask].copy().reset_index(drop=True)
    return paddy, d

def evaluate_variant(d, num_features):
    per_T = []
    all_y = []
    all_p = []
    
    for T in range(2018, 2026):
        tr = d[d["Year_Start"] < T]
        te = d[d["Year_Start"] == T]
        if len(te) == 0:
            continue
            
        y_true = te["Wage_rate"].values
        all_feats = CAT + num_features
        
        pre = ColumnTransformer([
            ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
            ("n", StandardScaler(), num_features)
        ])
        pipe = Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])
        m = LogTargetWrapper(pipe)
        m.fit(tr[all_feats], tr["Wage_rate"])
        pred = m.predict(te[all_feats])
        
        mae = mean_absolute_error(y_true, pred)
        signed = float(np.mean(pred - y_true))
        n = len(te)
        
        per_T.append({"T": T, "n": n, "MAE": mae, "Signed_Error": signed})
        all_y.extend(y_true)
        all_p.extend(pred)
        
    df_T = pd.DataFrame(per_T)
    mean_mae = df_T["MAE"].mean()
    mean_signed = df_T["Signed_Error"].mean()
    rw_mae = mean_absolute_error(all_y, all_p)
    rw_signed = float(np.mean(np.array(all_p) - np.array(all_y)))
    r22 = df_T[df_T["T"] == 2022].iloc[0]
    r23 = df_T[df_T["T"] == 2023].iloc[0]
    
    return {
        "df_T": df_T,
        "mean_mae": mean_mae,
        "mean_signed": mean_signed,
        "row_weighted_mae": rw_mae,
        "row_weighted_signed": rw_signed,
        "mae_2022": r22["MAE"],
        "signed_2022": r22["Signed_Error"],
        "mae_2023": r23["MAE"],
        "signed_2023": r23["Signed_Error"],
    }

def run_wage_variants_pipeline():
    paddy_full, d = prepare_wage_data()
    test_rows = d[d["Year_Start"].between(2018, 2025)]
    
    # 1. Print distribution of months
    print("=" * 85)
    print(f"DISTRIBUTION OF MONTHS SINCE PREVIOUS OBSERVATION (TEST ROWS N={len(test_rows)})")
    print("=" * 85)
    dist = test_rows["months_since_prev"].value_counts().sort_index()
    for months, cnt in dist.items():
        pct = (cnt / len(test_rows)) * 100
        print(f"  {months:4.0f} months: {cnt:3d} rows ({pct:5.1f}%)")
    desc = test_rows["months_since_prev"].describe()
    print(f"\nSummary: Min={desc['min']:.0f}m | Median={desc['50%']:.0f}m | Mean={desc['mean']:.1f}m | Max={desc['max']:.0f}m | Std={desc['std']:.1f}m")

    # 2. Evaluate variants (a) through (e)
    results = {}
    variants = [
        ("(a) baseline Ridge[log]", NUM),
        ("(b) + log_prev_wage", NUM + ["log_prev_wage"]),
        ("(c) + log_ccpi lagged 0m", NUM + ["log_ccpi_lag0"]),
        ("(d) + log_ccpi lagged 6m", NUM + ["log_ccpi_lag6"]),
        ("(e) + log_ccpi lagged 12m", NUM + ["log_ccpi_lag12"]),
    ]
    
    for name, feats in variants:
        results[name] = evaluate_variant(d, feats)
        
    # Determine better of (d) and (e)
    d_rw = results["(d) + log_ccpi lagged 6m"]["row_weighted_mae"]
    e_rw = results["(e) + log_ccpi lagged 12m"]["row_weighted_mae"]
    better_feature = "log_ccpi_lag6" if d_rw < e_rw else "log_ccpi_lag12"
    better_label = "lagged 6m (d)" if d_rw < e_rw else "lagged 12m (e)"
    
    # Variant (f)
    f_name = f"(f) + log_prev_wage + {better_label}"
    results[f_name] = evaluate_variant(d, NUM + ["log_prev_wage", better_feature])
    
    # Check largest difference in log_ccpi_level with single factor
    annual_ratio = 163.45 / 209.93333333333334  # 0.778581
    diff_sep = abs(np.log(RATIO_SEP) - np.log(annual_ratio))
    diff_mar = abs(np.log(RATIO_MAR) - np.log(annual_ratio))
    max_diff = max(diff_sep, diff_mar)
    
    print("\n" + "=" * 85)
    print("SPLICE FACTOR DIFFERENCE CHECK (MONTH-SPECIFIC vs SINGLE 2022 ANNUAL AVERAGE RATIO)")
    print("=" * 85)
    print(f"  September splice factor: {RATIO_SEP:.6f} (log = {np.log(RATIO_SEP):.6f})")
    print(f"  March splice factor:     {RATIO_MAR:.6f} (log = {np.log(RATIO_MAR):.6f})")
    print(f"  Single annual avg ratio: {annual_ratio:.6f} (log = {np.log(annual_ratio):.6f})")
    print(f"  Diff for September (Maha): {diff_sep:.6f}")
    print(f"  Diff for March (Yala):     {diff_mar:.6f}")
    print(f"  Largest difference in log_ccpi_level: {max_diff:.6f} (Threshold: 0.02)")
    
    single_res = None
    if max_diff > 0.02:
        print("  --> Largest diff exceeds 0.02! Rerunning variant (c) with single factor...")
    else:
        print("  --> Largest diff DOES NOT exceed 0.02 (0.010168 <= 0.02). Rerun of variant (c) is optional.")
        print("      (Rerunning variant (c) with single factor below for complete documentation)")
        
    d_single = d.copy()
    raw_single = {k: (v / (RATIO_MAR if k[1]==3 else RATIO_SEP) * annual_ratio) if k[0] < 2022 else v for k, v in RAW_CCPI.items()}
    d_single["log_ccpi_single"] = [
        np.log(raw_single[(int(r["Year_Start"]), 9 if r["Season"] == "Maha" else 3)])
        for _, r in d_single.iterrows()
    ]
    single_res = evaluate_variant(d_single, NUM + ["log_ccpi_single"])
    results["(c_single) + log_ccpi (single factor)"] = single_res
    
    return results

if __name__ == "__main__":
    results = run_wage_variants_pipeline()
    
    print("\n" + "=" * 85)
    print("PER-T BREAKDOWN FOR ALL VARIANTS:")
    print("=" * 85)
    for name, res in results.items():
        print(f"\n>>> Variant: {name} <<<")
        print(res["df_T"].to_string(index=False))
        print(f"Summary: Mean MAE = {res['mean_mae']:.2f} Rs | Row MAE = {res['row_weighted_mae']:.2f} Rs | Mean Signed = {res['mean_signed']:+.2f} Rs")
        print(f"2022: MAE = {res['mae_2022']:.2f} Rs, Signed = {res['signed_2022']:+.2f} Rs | 2023: MAE = {res['mae_2023']:.2f} Rs, Signed = {res['signed_2023']:+.2f} Rs")

    print("\n" + "=" * 85)
    print("TASK 3 SUMMARY TABLE:")
    print("=" * 85)
    comp_rows = []
    for name, res in results.items():
        comp_rows.append({
            "Variant": name,
            "Mean MAE (Rs)": round(res["mean_mae"], 2),
            "Row MAE (Rs)": round(res["row_weighted_mae"], 2),
            "Mean Signed Err (Rs)": round(res["mean_signed"], 2),
            "2022 MAE (Rs)": round(res["mae_2022"], 2),
            "2022 Signed (Rs)": round(res["signed_2022"], 2),
            "2023 MAE (Rs)": round(res["mae_2023"], 2),
            "2023 Signed (Rs)": round(res["signed_2023"], 2),
        })
    print(pd.DataFrame(comp_rows).to_string(index=False))
