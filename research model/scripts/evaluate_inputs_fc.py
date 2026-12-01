"""
Forward-chaining evaluation of physical input targets for paddy.
Targets: Seed_kg_ac, Urea_kg_ac, TSP_kg_ac, MOP_kg_ac, Labour_days_ac
Dataset: data/coc_model_ready_v2.csv
Splits: Forward chaining for T in 2018..2025 (train on Year_Start < T, predict T)
Baselines:
  (a) district-season-irrigation median of all earlier years
  (b) district-season-irrigation median of the most recent earlier year
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error
from train_requirements import load, CAT, NUM

def make_rf():
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT), ("n", "passthrough", NUM)])
    return Pipeline([("p", pre), ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=42, n_jobs=-1))])

def make_ridge():
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])
    return Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])

MODEL_CONSTRUCTORS = {
    "Seed_kg_ac": make_rf,
    "Urea_kg_ac": make_rf,
    "TSP_kg_ac": make_ridge,
    "MOP_kg_ac": make_ridge,
    "Labour_days_ac": make_rf,
}

def predict_baseline_a(train_df, test_df, target):
    """(a) District-season-irrigation median of all earlier years."""
    preds = []
    g_median = train_df[target].median()
    for _, r in test_df.iterrows():
        sub = train_df[(train_df["District"] == r["District"]) & 
                       (train_df["Season"] == r["Season"]) & 
                       (train_df["Irrigation_Type"] == r["Irrigation_Type"])]
        if len(sub) > 0:
            val = sub[target].median()
        else:
            sub2 = train_df[(train_df["District"] == r["District"]) & (train_df["Season"] == r["Season"])]
            if len(sub2) > 0:
                val = sub2[target].median()
            else:
                sub3 = train_df[train_df["District"] == r["District"]]
                if len(sub3) > 0:
                    val = sub3[target].median()
                else:
                    val = g_median
        preds.append(val)
    return np.array(preds)

def predict_baseline_b(train_df, test_df, target):
    """(b) District-season-irrigation median of the most recent earlier year."""
    preds = []
    g_median = train_df[target].median()
    for _, r in test_df.iterrows():
        sub = train_df[(train_df["District"] == r["District"]) & 
                       (train_df["Season"] == r["Season"]) & 
                       (train_df["Irrigation_Type"] == r["Irrigation_Type"])]
        if len(sub) > 0:
            most_recent_yr = sub["Year_Start"].max()
            val = sub[sub["Year_Start"] == most_recent_yr][target].median()
        else:
            sub2 = train_df[(train_df["District"] == r["District"]) & (train_df["Season"] == r["Season"])]
            if len(sub2) > 0:
                most_recent_yr = sub2["Year_Start"].max()
                val = sub2[sub2["Year_Start"] == most_recent_yr][target].median()
            else:
                sub3 = train_df[train_df["District"] == r["District"]]
                if len(sub3) > 0:
                    most_recent_yr = sub3["Year_Start"].max()
                    val = sub3[sub3["Year_Start"] == most_recent_yr][target].median()
                else:
                    val = g_median
        preds.append(val)
    return np.array(preds)

def run_evaluation():
    df = load("data/coc_model_ready_v2.csv", scope="paddy", exclude_aggregates=True)
    feats = CAT + NUM
    targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    
    results = []
    for target in targets:
        valid_df = df[df[target].notna()].copy().reset_index(drop=True)
        m_name = "RandomForest" if target in ["Seed_kg_ac", "Urea_kg_ac", "Labour_days_ac"] else "Ridge"
        
        per_T = []
        all_rows = []
        for T in range(2018, 2026):
            train_df = valid_df[valid_df["Year_Start"] < T]
            test_df = valid_df[valid_df["Year_Start"] == T].copy()
            if len(test_df) == 0:
                continue
                
            model = MODEL_CONSTRUCTORS[target]()
            model.fit(train_df[feats], train_df[target])
            pred_m = model.predict(test_df[feats])
            pred_a = predict_baseline_a(train_df, test_df, target)
            pred_b = predict_baseline_b(train_df, test_df, target)
            pred_c = 0.5 * (pred_m + pred_a)
            
            test_df["pred_m"] = pred_m
            test_df["pred_a"] = pred_a
            test_df["pred_b"] = pred_b
            test_df["pred_c"] = pred_c
            test_df["err_m"] = np.abs(test_df[target] - pred_m)
            test_df["err_a"] = np.abs(test_df[target] - pred_a)
            test_df["err_c"] = np.abs(test_df[target] - pred_c)
            all_rows.append(test_df)
            
            y_true = test_df[target].values
            per_T.append({
                "T": T,
                "n": len(test_df),
                "mae_model": mean_absolute_error(y_true, pred_m),
                "mae_a": mean_absolute_error(y_true, pred_a),
                "mae_b": mean_absolute_error(y_true, pred_b),
                "mae_c": mean_absolute_error(y_true, pred_c),
            })
            
        full_test = pd.concat(all_rows, ignore_index=True)
        N = len(full_test)
        
        df_per_T = pd.DataFrame(per_T)
        mean_mae_m = df_per_T["mae_model"].mean()
        mean_mae_a = df_per_T["mae_a"].mean()
        mean_mae_b = df_per_T["mae_b"].mean()
        mean_mae_c = df_per_T["mae_c"].mean()
        
        # Row-weighted metrics
        row_weighted_mae_m = float(full_test["err_m"].mean())
        row_weighted_mae_a = float(full_test["err_a"].mean())
        row_weighted_mae_c = float(full_test["err_c"].mean())
        
        skill_m = 1.0 - (row_weighted_mae_m / row_weighted_mae_a)
        skill_c = 1.0 - (row_weighted_mae_c / row_weighted_mae_a)
        
        diff_mae_m = row_weighted_mae_m - row_weighted_mae_a
        diff_mae_c = row_weighted_mae_c - row_weighted_mae_a
        
        # Cluster bootstrap resampling whole districts (2000 resamples, fixed seed 42)
        districts = full_test["District"].unique()
        K = len(districts)
        dist_groups = {d: grp for d, grp in full_test.groupby("District")}
        
        rng = np.random.default_rng(42)
        boot_diff_m = []
        boot_diff_c = []
        for _ in range(2000):
            sampled_dists = rng.choice(districts, size=K, replace=True)
            sampled_dfs = [dist_groups[d] for d in sampled_dists]
            boot_df = pd.concat(sampled_dfs, ignore_index=True)
            
            b_m = boot_df["err_m"].mean()
            b_a = boot_df["err_a"].mean()
            b_c = boot_df["err_c"].mean()
            
            boot_diff_m.append(b_m - b_a)
            boot_diff_c.append(b_c - b_a)
            
        ci_m_low, ci_m_high = np.percentile(boot_diff_m, [2.5, 97.5])
        ci_c_low, ci_c_high = np.percentile(boot_diff_c, [2.5, 97.5])
        excludes_zero_m = bool((ci_m_low > 0) or (ci_m_high < 0))
        excludes_zero_c = bool((ci_c_low > 0) or (ci_c_high < 0))
        
        min_mae = min(mean_mae_m, mean_mae_a, mean_mae_b, mean_mae_c)
        if min_mae == mean_mae_m:
            winner = f"Model ({m_name})"
        elif min_mae == mean_mae_c:
            winner = "Average of (a) and (b)"
        elif min_mae == mean_mae_a:
            winner = "Median All Earlier Years (a)"
        else:
            winner = "Median Most Recent Year (b)"
            
        results.append({
            "Target": target,
            "Deployed Spec": m_name,
            "N": N,
            "Model Mean MAE": mean_mae_m,
            "Baseline (a) Mean MAE": mean_mae_a,
            "Baseline (b) Mean MAE": mean_mae_b,
            "Average (c) Mean MAE": mean_mae_c,
            "Row-Weighted MAE (Model)": row_weighted_mae_m,
            "Row-Weighted MAE (Median)": row_weighted_mae_a,
            "Row-Weighted MAE (Average)": row_weighted_mae_c,
            "Skill (Model vs b)": skill_m,
            "Skill (Average vs b)": skill_c,
            "MAE Diff (m - a)": diff_mae_m,
            "Cluster 95% CI (m - a)": (ci_m_low, ci_m_high),
            "Excl Zero (m)": excludes_zero_m,
            "MAE Diff (c - a)": diff_mae_c,
            "Cluster 95% CI (c - a)": (ci_c_low, ci_c_high),
            "Excl Zero (c)": excludes_zero_c,
            "Winner": winner,
            "df_per_T": df_per_T
        })
        
    return results

if __name__ == "__main__":
    results = run_evaluation()
    print("=" * 80)
    print("TASK 1: INPUTS UNDER FORECASTING (PADDY ONLY)")
    print("=" * 80)
    for r in results:
        print(f"\nTarget: {r['Target']} (Deployed Spec: {r['Deployed Spec']})")
        print(r["df_per_T"].to_string(index=False))
        print(f"Summary: Model Mean MAE: {r['Model Mean MAE']:.3f} | Base (a) Mean MAE: {r['Baseline (a) Mean MAE']:.3f} | Base (b) Mean MAE: {r['Baseline (b) Mean MAE']:.3f}")
        print(f"Skill vs (a): {r['Skill vs (a)']:+.4f} ({r['Skill vs (a)']*100:+.2f}%) | Winner: {r['Winner']}")
        
    print("\n" + "=" * 80)
    print("TASK 2: INPUTS FORWARD CHAINING (MODEL vs MEDIAN vs AVERAGE + DISTRICT BOOTSTRAP CI):")
    print("=" * 80)
    summary_df = pd.DataFrame([{
        "Target": r["Target"],
        "Deployed Spec": r["Deployed Spec"],
        "N": r["N"],
        "MAE Model": round(r["Row-Weighted MAE (Model)"], 3),
        "MAE Median": round(r["Row-Weighted MAE (Median)"], 3),
        "MAE Average": round(r["Row-Weighted MAE (Average)"], 3),
        "Skill Model": f"{r['Skill (Model vs b)']*100:+.2f}%",
        "Skill Average": f"{r['Skill (Average vs b)']*100:+.2f}%",
        "Diff(m - a)": f"{r['MAE Diff (m - a)']:+.3f}",
        "95% CI (m - a)": f"[{r['Cluster 95% CI (m - a)'][0]:+.3f}, {r['Cluster 95% CI (m - a)'][1]:+.3f}]",
        "Excl 0 (m)": r["Excl Zero (m)"],
        "Diff(c - a)": f"{r['MAE Diff (c - a)']:+.3f}",
        "95% CI (c - a)": f"[{r['Cluster 95% CI (c - a)'][0]:+.3f}, {r['Cluster 95% CI (c - a)'][1]:+.3f}]",
        "Excl 0 (c)": r["Excl Zero (c)"],
        "Winner": r["Winner"]
    } for r in results])
    print(summary_df.to_string(index=False))
