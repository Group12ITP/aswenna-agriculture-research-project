"""
scripts/evaluate_weather_experiment.py
Forward-chaining weather experiment (T in 2018..2025) across 6 targets and 6 feature variants.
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
from model_utils import LogTargetWrapper

# Model constructors
def make_rf(extra_num=None):
    num_cols = list(NUM) + (list(extra_num) if extra_num else [])
    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT),
        ("n", "passthrough", num_cols)
    ])
    return Pipeline([("p", pre), ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=42, n_jobs=-1))])

def make_ridge(extra_num=None):
    num_cols = list(NUM) + (list(extra_num) if extra_num else [])
    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("n", StandardScaler(), num_cols)
    ])
    return Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])

def make_wage_ridge(extra_num=None):
    num_cols = list(NUM) + ["log_prev_wage"] + (list(extra_num) if extra_num else [])
    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("n", StandardScaler(), num_cols)
    ])
    return LogTargetWrapper(Pipeline([("p", pre), ("m", Ridge(alpha=3.0))]))

def make_wage_fallback(extra_num=None):
    num_cols = list(NUM) + (list(extra_num) if extra_num else [])
    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("n", StandardScaler(), num_cols)
    ])
    return LogTargetWrapper(Pipeline([("p", pre), ("m", Ridge(alpha=3.0))]))

MODEL_BUILDERS = {
    "Seed_kg_ac": make_rf,
    "Urea_kg_ac": make_rf,
    "TSP_kg_ac": make_ridge,
    "MOP_kg_ac": make_ridge,
    "Labour_days_ac": make_rf,
}

def predict_median_hierarchy(train_df, test_df, target):
    """District-season-irrigation median of all earlier years, with fallback chain."""
    preds = []
    g_median = float(train_df[target].median())
    for _, r in test_df.iterrows():
        sub = train_df[(train_df["District"] == r["District"]) & 
                       (train_df["Season"] == r["Season"]) & 
                       (train_df["Irrigation_Type"] == r["Irrigation_Type"])]
        if len(sub) > 0 and sub[target].notna().any():
            val = sub[target].median()
        else:
            sub2 = train_df[(train_df["District"] == r["District"]) & (train_df["Season"] == r["Season"])]
            if len(sub2) > 0 and sub2[target].notna().any():
                val = sub2[target].median()
            else:
                sub3 = train_df[train_df["District"] == r["District"]]
                if len(sub3) > 0 and sub3[target].notna().any():
                    val = sub3[target].median()
                else:
                    val = g_median
        preds.append(float(val))
    return np.array(preds)

def cluster_bootstrap_ci(test_df, err_col_var, err_col_base, n_boot=2000, seed=42):
    """District-cluster bootstrap 95% CI for MAE(variant) - MAE(base)."""
    districts = test_df["District"].unique()
    K = len(districts)
    dist_groups = {d: grp for d, grp in test_df.groupby("District")}
    
    rng = np.random.default_rng(seed)
    boot_diffs = []
    for _ in range(n_boot):
        sampled_dists = rng.choice(districts, size=K, replace=True)
        sampled_dfs = [dist_groups[d] for d in sampled_dists]
        boot_df = pd.concat(sampled_dfs, ignore_index=True)
        
        diff = boot_df[err_col_var].mean() - boot_df[err_col_base].mean()
        boot_diffs.append(diff)
        
    ci_low, ci_high = np.percentile(boot_diffs, [2.5, 97.5])
    excludes_zero = bool((ci_low > 0) or (ci_high < 0))
    return ci_low, ci_high, excludes_zero

def main():
    print("=" * 85)
    print("WEATHER EXPERIMENT: FORWARD CHAINING (2018..2025) ON PADDY")
    print("=" * 85)

    # 1. Load data
    coc = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    sf = pd.read_csv("data/season_features.csv")

    # Merge check
    merged = pd.merge(coc, sf.drop(columns=["Year"], errors="ignore"), on=["District", "Year_Start", "Season"], how="left", indicator=True)
    failed = merged[merged["_merge"] == "left_only"]
    
    print("\n[STEP 1: MERGE AUDIT]")
    print(f"Total COC paddy rows (excluding aggregates): {len(coc)}")
    print(f"Total Season features rows:                {len(sf)}")
    print(f"Successfully merged rows:                  {(merged['_merge'] == 'both').sum()}")
    print(f"Rows failing to merge:                     {len(failed)}")
    print("Rows failing to merge by District:")
    if len(failed) > 0:
        for d, cnt in failed["District"].value_counts().items():
            print(f"  {d}: {cnt}")
    else:
        print("  None (0 rows fail to merge across all districts)")

    df = merged.drop(columns=["_merge"]).copy()
    df["Year"] = df["Year_Start"]
    
    # 2. Strict prev_wage calculation for Wage target
    paddy_wage = df[df["Wage_rate"].notna()].copy()
    paddy_wage["month_idx"] = paddy_wage["Year_Start"] * 12 + paddy_wage["Season"].map({"Maha": 9, "Yala": 3})
    paddy_wage = paddy_wage.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)

    prev_wages = []
    for i, r in paddy_wage.iterrows():
        earlier = paddy_wage[(paddy_wage["District"] == r["District"]) & 
                             (paddy_wage["Irrigation_Type"] == r["Irrigation_Type"]) & 
                             (paddy_wage["Year_Start"] < r["Year_Start"])]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_wages.append(earlier.loc[best_idx, "Wage_rate"])
        else:
            prev_wages.append(np.nan)

    paddy_wage["prev_wage"] = prev_wages
    paddy_wage["log_prev_wage"] = np.log(paddy_wage["prev_wage"])

    # Define variants
    variants = [
        ("a", "deployed", []),
        ("b", "+ policy_ban", ["policy_ban"]),
        ("c", "+ rain_pre, temp_pre", ["rain_pre", "temp_pre"]),
        ("d", "+ rain_clim, temp_clim", ["rain_clim", "temp_clim"]),
        ("e", "+ policy_ban, rain_pre, temp_pre", ["policy_ban", "rain_pre", "temp_pre"]),
        ("f", "ORACLE_ONLY: (a) + inseason", ["ORACLE_ONLY_rain_inseason", "ORACLE_ONLY_temp_inseason"]),
    ]

    targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac", "Wage_rate"]
    
    csv_rows = []
    per_T_records = {} # (target, variant) -> dict of T -> MAE

    for target in targets:
        print("\n" + "=" * 85)
        print(f"TARGET: {target}")
        print("=" * 85)

        is_wage = (target == "Wage_rate")
        if is_wage:
            # Use paddy_wage with valid prev_wage (deployed primary spec as evaluated in release-v3)
            # We also note whether fallback is evaluated
            raw_data = paddy_wage[paddy_wage["prev_wage"].notna()].copy().reset_index(drop=True)
        else:
            raw_data = df[df[target].notna()].copy().reset_index(drop=True)

        # Container for variant predictions
        # For each variant, we run forward chaining T in 2018..2025
        variant_preds = {} # var_key -> DataFrame with actual, pred, err, District, Year_Start

        for var_key, var_desc, extra_feats in variants:
            test_rows = []
            per_T_mae = {}

            for T in range(2018, 2026):
                train_df = raw_data[raw_data["Year_Start"] < T]
                test_df = raw_data[raw_data["Year_Start"] == T].copy()
                if len(test_df) == 0:
                    continue

                if is_wage:
                    # Wage model: Ridge[log] with log_prev_wage + extra_feats
                    num_feats = NUM + ["log_prev_wage"] + extra_feats
                    all_feats = CAT + num_feats
                    model = make_wage_ridge(extra_feats)
                    model.fit(train_df[all_feats], train_df["Wage_rate"])
                    pred = model.predict(test_df[all_feats])
                else:
                    # Input targets: model part + median hierarchy part
                    num_feats = NUM + extra_feats
                    all_feats = CAT + num_feats
                    builder = MODEL_BUILDERS[target]
                    model = builder(extra_feats)
                    model.fit(train_df[all_feats], train_df[target])
                    pred_m = model.predict(test_df[all_feats])
                    pred_med = predict_median_hierarchy(train_df, test_df, target)
                    pred = 0.5 * (pred_m + pred_med)

                test_df["pred"] = pred
                test_df["err"] = np.abs(test_df[target] - pred)
                per_T_mae[T] = float(test_df["err"].mean())
                test_rows.append(test_df)

            full_test = pd.concat(test_rows, ignore_index=True)
            variant_preds[var_key] = full_test
            per_T_records[(target, var_key)] = per_T_mae

        # Base variant (a)
        base_test = variant_preds["a"]
        base_mae = float(base_test["err"].mean())
        N_test = len(base_test)

        print(f"Evaluated Test Rows (2018..2025): N = {N_test}")
        print(f"{'Variant':<4} {'Description':<38} {'MAE':<10} {'Skill vs (a)':<14} {'95% CI of [MAE - MAE(a)]':<28} {'Sig?'}")
        print("-" * 102)

        for var_key, var_desc, extra_feats in variants:
            v_test = variant_preds[var_key]
            v_mae = float(v_test["err"].mean())
            skill = 1.0 - (v_mae / base_mae)
            diff_mae = v_mae - base_mae

            if var_key == "a":
                ci_str = "[0.000, 0.000]"
                sig_str = ""
                excludes_zero = False
                ci_low, ci_high = 0.0, 0.0
            else:
                # Prepare combined dataframe for paired bootstrap
                pair_df = pd.DataFrame({
                    "District": base_test["District"],
                    "err_var": v_test["err"],
                    "err_base": base_test["err"],
                })
                ci_low, ci_high, excludes_zero = cluster_bootstrap_ci(pair_df, "err_var", "err_base", n_boot=2000, seed=42)
                ci_str = f"[{ci_low:+8.3f}, {ci_high:+8.3f}]"
                sig_str = "YES (*)" if excludes_zero else "No"

            skill_pct = f"{skill * 100:+6.2f}%" if var_key != "a" else "0.00% (base)"
            print(f"({var_key})  {var_desc:<38} {v_mae:<10.3f} {skill_pct:<14} {ci_str:<28} {sig_str}")

            csv_rows.append({
                "target": target,
                "variant": var_key,
                "variant_desc": var_desc,
                "features": "+".join(extra_feats) if extra_feats else "deployed_base",
                "n_test": N_test,
                "row_weighted_mae": round(v_mae, 4),
                "skill_vs_a": round(skill, 4),
                "mae_diff_vs_a": round(diff_mae, 4),
                "ci_95_low": round(ci_low, 4),
                "ci_95_high": round(ci_high, 4),
                "excludes_zero": excludes_zero
            })

    # Save to CSV
    res_df = pd.DataFrame(csv_rows)
    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    out_csv = out_dir / "weather_experiment.csv"
    res_df.to_csv(out_csv, index=False)
    print(f"\n[OUTPUT] Saved all experiment results to {out_csv}")

    # Identify the two targets with largest change between (a) and (e)
    # Measure by absolute difference in MAE or absolute skill
    changes = []
    for target in targets:
        sub_t = res_df[res_df["target"] == target]
        mae_a = sub_t[sub_t["variant"] == "a"]["row_weighted_mae"].values[0]
        mae_e = sub_t[sub_t["variant"] == "e"]["row_weighted_mae"].values[0]
        abs_diff = abs(mae_e - mae_a)
        rel_diff = abs_diff / mae_a
        changes.append((target, abs_diff, rel_diff, mae_a, mae_e))

    # Sort by absolute relative change (skill magnitude) and absolute change
    changes_by_rel = sorted(changes, key=lambda x: x[2], reverse=True)
    top2_targets = [changes_by_rel[0][0], changes_by_rel[1][0]]

    print("\n" + "=" * 85)
    print(f"PER-T MAE FOR (a) DEPLOYED vs (e) POLICY+PRE-SEASON FOR TOP TWO CHANGED TARGETS")
    print(f"Top 2 targets with largest relative change between (a) and (e): {top2_targets[0]} and {top2_targets[1]}")
    print("=" * 85)

    for target in top2_targets:
        print(f"\nTarget: {target}")
        print(f"  {'Year T':<8} {'MAE (a) Deployed':<20} {'MAE (e) Policy+Pre':<20} {'Diff (e - a)':<15}")
        print("  " + "-" * 63)
        mae_a_T = per_T_records[(target, "a")]
        mae_e_T = per_T_records[(target, "e")]
        for T in range(2018, 2026):
            va = mae_a_T.get(T, np.nan)
            ve = mae_e_T.get(T, np.nan)
            diff = ve - va
            print(f"  {T:<8} {va:<20.3f} {ve:<20.3f} {diff:<+15.3f}")

if __name__ == "__main__":
    main()
