"""
scripts/make_report_assets.py
Generates all publication and report assets for the Cost of Cultivation (COC) system:
Tables:
  T1: Data cleaning rows changed per rule (wage, seed, fertilizer) from change logs.
  T2: Inputs paddy v3 forward chaining (row-weighted MAE, skill, cluster bootstrap CIs).
  T3: Wage rate forward chaining (baseline vs prev-wage, CCPI variants marked not deployed).
  T4: Interval coverage (inputs, wage, labour range, total quadrature range).
  T4b: Wage staleness strata (gap = 1, 2 to 5, fallback).
  T4c: Wage elapsed time bins (<=12, 13-18, >18, fallback).
  T5: Benchmark by-group ranks and 28-cell significance tests.
  T6: Weather and policy feature experiment (marked not deployed).
  T7: Cold latency benchmarks (p50, p95, pass/fail <500ms).
Figures:
  F1: Wage observed vs forward-chaining predicted mean by Year with 90% interval (300 dpi).
  F2: Coverage by year for inputs, wage, and total quadrature range (300 dpi).
  F3: Skill vs median by target with 95% district-cluster bootstrap CI bars (300 dpi).
  F4: Weather experiment effect sizes with 95% CIs (300 dpi).
  F5: Standard paddy example point and range before and after overrides (300 dpi).
Documentation:
  outputs/report/README.md
"""

import sys
import time
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge

# Re-use existing project modules and functions
from train_requirements import load, CAT, NUM, pooled_conformal_q
from model_utils import LogTargetWrapper
from scripts.evaluate_release_v3 import (
    evaluate_paddy_inputs,
    evaluate_paddy_wage,
    evaluate_labour_budget_range,
    predict_median_hierarchy,
    MODEL_CONSTRUCTORS
)
from scripts.evaluate_weather_experiment import cluster_bootstrap_ci
from scripts.evaluate_wage_variants import (
    RAW_CCPI, get_ccpi_level, evaluate_variant
)
from scripts.benchmark_cold_latency import PROFILES
import app
from app import simulate, SimulateRequest, _predict_profile

# Output directory
REPORT_DIR = Path("outputs/report")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42

def df_to_markdown(df):
    headers = [str(c) for c in df.columns]
    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for _, row in df.iterrows():
        vals = [str(row[c]) if pd.notna(row[c]) else "" for c in df.columns]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)

def save_table(df, name, title, note=None):
    csv_path = REPORT_DIR / f"{name}.csv"
    md_path = REPORT_DIR / f"{name}.md"
    df.to_csv(csv_path, index=False)
    
    md_content = f"# {title}\n\n" + df_to_markdown(df) + "\n"
    if note:
        md_content += f"\n*{note}*\n"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)
    print(f"  Saved table: {csv_path} and {md_path}")

# =============================================================================
# TABLE T1: DATA CLEANING
# =============================================================================
def generate_t1_data_cleaning():
    print("\n--- Generating Table T1: Data Cleaning ---")
    # Load change logs
    wage_log = pd.read_csv("outputs/wage_fix_log.csv")
    v3b_log = pd.read_csv("outputs/v3b_change_log.csv")
    
    # Analyze rules
    # 1. Wage fixes: 7 rows in log (6 gross outliers + 1 Maize Anuradhapura)
    n_wage = len(wage_log)
    
    # 2. Seed Rule (i): Blank Seed_Unit treated as kg
    seed_r1 = v3b_log[v3b_log["Rule"].str.contains("Rule \\(i\\)")]
    n_seed_r1_tot = len(seed_r1)
    # Check non-aggregate
    n_seed_r1_non_agg = len(seed_r1[seed_r1["District"] != "Whole Island"])
    
    # 3. Seed Rule (ii): Erroneous price set to NaN
    seed_r2 = v3b_log[v3b_log["Rule"].str.contains("Rule \\(ii\\)")]
    n_seed_r2_tot = len(seed_r2)
    n_seed_r2_non_agg = len(seed_r2[seed_r2["District"] != "Whole Island"])
    
    # 4. Fertilizer Rule (iii): Identical values in 3 rows
    fert_r3 = v3b_log[v3b_log["Rule"].str.contains("Rule \\(iii\\)")]
    n_fert_tot = len(fert_r3)
    n_fert_non_agg = len(fert_r3[fert_r3["District"] != "Whole Island"])

    records = [
        {
            "Rule_ID": "Rule 1",
            "Target_Category": "Labour Wage Rate",
            "Rule_Name": "Wage outlier correction",
            "Rule_Description": "Wage rule flags ratio <0.9 or >1.1 (Labour_Wage_Rate / implied wage); 6 paddy rows are 8-11x; the 7th is an Anuradhapura Maize Maha 2014 row (ratio 0.897); cause not established; wage replaced with implied value (Labour_Cost / Total_Labour_Days).",
            "Rows_Changed_Total": n_wage,
            "Rows_Changed_Non_Aggregate": n_wage,
            "Affected_Years": "2014-2021",
            "Source_Change_Log": "outputs/wage_fix_log.csv"
        },
        {
            "Rule_ID": "Rule (i)",
            "Target_Category": "Seed Quantity & Unit",
            "Rule_Name": "Blank Seed_Unit assumption",
            "Rule_Description": "Assumption: blank unit treated as kg when price and quantity match kg-labelled rows of the same year.",
            "Rows_Changed_Total": n_seed_r1_tot,
            "Rows_Changed_Non_Aggregate": n_seed_r1_non_agg,
            "Affected_Years": "2015-2025",
            "Source_Change_Log": "outputs/v3b_change_log.csv"
        },
        {
            "Rule_ID": "Rule (ii)",
            "Target_Category": "Seed Quantity & Unit",
            "Rule_Name": "Erroneous seed price invalidation",
            "Rule_Description": "Cleared Seed_kg_ac to NaN where Seed_Unit_Price was negative or <0.5x of Year_Start median verified price (not verified against source tables).",
            "Rows_Changed_Total": n_seed_r2_tot,
            "Rows_Changed_Non_Aggregate": n_seed_r2_non_agg,
            "Affected_Years": "2024",
            "Source_Change_Log": "outputs/v3b_change_log.csv"
        },
        {
            "Rule_ID": "Rule (iii)",
            "Target_Category": "Fertilizer (Urea, TSP, MOP)",
            "Rule_Name": "Fertilizer identical values",
            "Rule_Description": "Paddy rows where Urea, TSP, and MOP reported quantities are all equal or all >= 90; total and split quantity columns set to NaN. 3 rows modified total (2 non-aggregate district rows: Kalutara Yala 2020, Trincomalee Yala 2020; 1 Whole Island aggregate row: Whole Island Yala 2020).",
            "Rows_Changed_Total": n_fert_tot,
            "Rows_Changed_Non_Aggregate": n_fert_non_agg,
            "Affected_Years": "2020",
            "Source_Change_Log": "outputs/v3b_change_log.csv"
        }
    ]
    df_t1 = pd.DataFrame(records)
    save_table(df_t1, "T1_data_cleaning", "Table T1: Data Cleaning Rules and Observations Modified")
    return df_t1

# =============================================================================
# TABLE T2: INPUTS PADDY V3 FORWARD CHAINING
# =============================================================================
def generate_t2_inputs_fc(input_results):
    print("\n--- Generating Table T2: Inputs Paddy v3 Forward Chaining ---")
    records = []
    
    spec_names = {
        "Seed_kg_ac": "RandomForest(300, leaf=2)",
        "Urea_kg_ac": "RandomForest(300, leaf=2)",
        "TSP_kg_ac": "Ridge(alpha=3.0)",
        "MOP_kg_ac": "Ridge(alpha=3.0)",
        "Labour_days_ac": "RandomForest(300, leaf=2)"
    }
    units = {
        "Seed_kg_ac": "kg/ac",
        "Urea_kg_ac": "kg/ac",
        "TSP_kg_ac": "kg/ac",
        "MOP_kg_ac": "kg/ac",
        "Labour_days_ac": "days/ac"
    }

    for target, res in input_results.items():
        full_test = res["full_test"].copy()
        N = res["N"]
        rw_m = res["rw_mae_m"]
        rw_med = res["rw_mae_med"]
        rw_avg = res["rw_mae_avg"]
        skill = res["skill_vs_med"] * 100.0
        mae_diff = rw_avg - rw_med
        
        # District-cluster bootstrap for difference (Average - Median) and Skill
        districts = full_test["District"].unique()
        K = len(districts)
        dist_groups = {d: grp for d, grp in full_test.groupby("District")}
        
        rng = np.random.default_rng(SEED)
        boot_diffs = []
        boot_skills = []
        for _ in range(2000):
            sampled_dists = rng.choice(districts, size=K, replace=True)
            sampled_dfs = [dist_groups[d] for d in sampled_dists]
            boot_df = pd.concat(sampled_dfs, ignore_index=True)
            
            b_avg = boot_df["res_avg"].mean()
            b_med = boot_df["res_med"].mean()
            boot_diffs.append(b_avg - b_med)
            boot_skills.append((1.0 - (b_avg / b_med)) * 100.0)
            
        ci_diff_lo, ci_diff_hi = np.percentile(boot_diffs, [2.5, 97.5])
        ci_sk_lo, ci_sk_hi = np.percentile(boot_skills, [2.5, 97.5])
        excludes_zero = bool((ci_diff_lo > 0 and ci_diff_hi > 0) or (ci_diff_lo < 0 and ci_diff_hi < 0))

        records.append({
            "Target": target,
            "Unit": units[target],
            "N": N,
            "Model_Spec": spec_names[target],
            "Model_only_MAE (not deployed)": round(rw_m, 3),
            "Median_MAE": round(rw_med, 3),
            "Deployed_Average_MAE": round(rw_avg, 3),
            "Skill_vs_Median_Pct": round(skill, 2),
            "MAE_Diff_vs_Median": round(mae_diff, 3),
            "Cluster_95_CI_Diff": f"[{ci_diff_lo:+.3f}, {ci_diff_hi:+.3f}]",
            "Cluster_95_CI_Skill": f"[{ci_sk_lo:+.2f}%, {ci_sk_hi:+.2f}%]",
            "Excludes_Zero": excludes_zero
        })

    df_t2 = pd.DataFrame(records)
    save_table(df_t2, "T2_inputs_paddy_v3_fc", "Table T2: Inputs Paddy v3 Forward Chaining Performance (Skill and CIs for Deployed Average vs Median Baseline)")
    return df_t2

# =============================================================================
# TABLE T3: WAGE VARIANTS
# =============================================================================
def generate_t3_wage_variants(paddy_full, d_wage):
    print("\n--- Generating Table T3: Wage Variants ---")
    
    variants = [
        ("(a) baseline Ridge[log]", NUM, "Deployed Fallback Baseline"),
        ("(b) + log_prev_wage", NUM + ["log_prev_wage"], "Deployed Primary Model"),
        ("(c) + log_ccpi lag 0m", NUM + ["log_ccpi_lag0"], "Tested, not deployed"),
        ("(d) + log_ccpi lag 6m", NUM + ["log_ccpi_lag6"], "Tested, not deployed"),
        ("(e) + log_ccpi lag 12m", NUM + ["log_ccpi_lag12"], "Tested, not deployed"),
    ]

    var_results = {}
    for name, feats, status in variants:
        res = evaluate_variant(d_wage, feats)
        res["status"] = status
        var_results[name] = res

    # Determine better of (d) and (e)
    d_rw = var_results["(d) + log_ccpi lagged 6m" if "(d) + log_ccpi lagged 6m" in var_results else "(d) + log_ccpi lag 6m"]["row_weighted_mae"]
    e_rw = var_results["(e) + log_ccpi lagged 12m" if "(e) + log_ccpi lagged 12m" in var_results else "(e) + log_ccpi lag 12m"]["row_weighted_mae"]
    better_feature = "log_ccpi_lag6" if d_rw < e_rw else "log_ccpi_lag12"
    better_name = "(f) + log_prev_wage + log_ccpi lag 12m" if better_feature == "log_ccpi_lag12" else "(f) + log_prev_wage + log_ccpi lag 6m"
    
    res_f = evaluate_variant(d_wage, NUM + ["log_prev_wage", better_feature])
    res_f["status"] = "Tested, not deployed"
    var_results[better_name] = res_f

    # Evaluate forward-chaining predictions keeping exact test fold row alignment
    test_dfs = []
    for T in range(2018, 2026):
        tr = d_wage[d_wage["Year_Start"] < T]
        te = d_wage[d_wage["Year_Start"] == T].copy()
        if len(te) == 0:
            continue
        
        for v_name, res in var_results.items():
            if v_name.startswith("(a)"):
                v_feats = NUM
            elif v_name.startswith("(b)"):
                v_feats = NUM + ["log_prev_wage"]
            elif v_name.startswith("(c)"):
                v_feats = NUM + ["log_ccpi_lag0"]
            elif v_name.startswith("(d)"):
                v_feats = NUM + ["log_ccpi_lag6"]
            elif v_name.startswith("(e)"):
                v_feats = NUM + ["log_ccpi_lag12"]
            elif v_name.startswith("(f)"):
                v_feats = NUM + ["log_prev_wage", better_feature]
            else:
                raise ValueError(f"Unknown variant {v_name}")
            
            pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), v_feats)])
            m = LogTargetWrapper(Pipeline([("p", pre), ("m", Ridge(alpha=3.0))]))
            m.fit(tr[CAT + v_feats], tr["Wage_rate"])
            te[f"pred_{v_name[:3]}"] = m.predict(te[CAT + v_feats])
            te[f"err_{v_name[:3]}"] = np.abs(te["Wage_rate"] - te[f"pred_{v_name[:3]}"])
        test_dfs.append(te)

    common_test = pd.concat(test_dfs, ignore_index=True)
    base_mae = common_test["err_(a)"].mean()
    districts = common_test["District"].unique()
    K = len(districts)
    dist_groups = {d: grp for d, grp in common_test.groupby("District")}

    records = []
    for v_name, res in var_results.items():
        k = v_name[:3]
        rw_mae = res["row_weighted_mae"]
        mean_mae = res["mean_mae"]
        df_T = res["df_T"].set_index("T")
        mae_diff = rw_mae - base_mae
        
        if k == "(a)":
            ci_lo, ci_hi, excl_zero = 0.0, 0.0, False
        else:
            rng_boot = np.random.default_rng(SEED)
            boot_diffs = []
            for _ in range(2000):
                sampled_dists = rng_boot.choice(districts, size=K, replace=True)
                boot_df = pd.concat([dist_groups[d] for d in sampled_dists], ignore_index=True)
                b_diff = boot_df[f"err_{k}"].mean() - boot_df["err_(a)"].mean()
                boot_diffs.append(b_diff)
            ci_lo, ci_hi = np.percentile(boot_diffs, [2.5, 97.5])
            excl_zero = bool((ci_lo > 0 and ci_hi > 0) or (ci_lo < 0 and ci_hi < 0))
            # Assertion that each point difference lies inside its own interval
            assert ci_lo <= mae_diff <= ci_hi, f"Point difference {mae_diff:.2f} not inside CI [{ci_lo:.2f}, {ci_hi:.2f}] for {v_name}"

        rec = {
            "Variant": v_name,
            "Deployment_Status": res["status"],
            "N": len(common_test),
            "Mean_MAE_Rs": round(mean_mae, 2),
            "Row_Weighted_MAE_Rs": round(rw_mae, 2),
            "MAE_Diff_vs_Baseline_Rs": round(mae_diff, 2),
            "Paired_95_CI_vs_Base": f"[{ci_lo:+.2f}, {ci_hi:+.2f}]" if k != "(a)" else "Reference (0.00)",
            "Excludes_Zero": excl_zero,
        }
        for T in range(2018, 2026):
            rec[f"MAE_{T}"] = round(float(df_T.loc[T, "MAE"]), 1) if T in df_T.index else np.nan
        records.append(rec)

    df_t3 = pd.DataFrame(records)
    save_table(df_t3, "T3_wage_variants", "Table T3: Wage Forward Chaining and Model Variants")
    return df_t3

# =============================================================================
# TABLE T4: INTERVAL COVERAGE
# =============================================================================
def generate_t4_interval_coverage(input_results, wage_results, quadrature_results):
    print("\n--- Generating Table T4: Interval Coverage ---")
    records = []

    # 1-5: Physical inputs
    for target in ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]:
        res = input_results[target]
        cov_all = res["cov_overall"] * 100.0
        cov_2125 = res["cov_21_25"] * 100.0
        q = res["q"]
        width = 2.0 * q
        records.append({
            "Item": target,
            "Scope_and_Method": "Paddy Forward Chaining, Conformal Additive",
            "N": res["N"],
            "Overall_Coverage_Pct": round(cov_all, 2),
            "Coverage_2021_2025_Pct": round(cov_2125, 2),
            "Median_Width": round(width, 2),
            "Width_Unit": f"+/- {q:.2f} (Full width: {width:.2f})"
        })

    # 6: Wage Primary
    full_prev = wage_results["full_prev"]
    q_wage_prev = wage_results["q_rel_prev"]
    cov_prev_all = float(full_prev["covered"].mean()) * 100.0
    t2125_prev = full_prev[full_prev["Year_Start"].between(2021, 2025)]
    cov_prev_2125 = float(t2125_prev["covered"].mean()) * 100.0 if len(t2125_prev) > 0 else np.nan
    t25_prev = full_prev[full_prev["Year_Start"] == 2025]
    widths_wage = t25_prev["pred_primary"] * (np.exp(q_wage_prev) - np.exp(-q_wage_prev))
    med_width_wage = float(widths_wage.median())
    records.append({
        "Item": "Wage_rate (Primary Model)",
        "Scope_and_Method": f"Paddy Forward Chaining, Conformal Multiplicative (q_rel={q_wage_prev:.4f})",
        "N": len(full_prev),
        "Overall_Coverage_Pct": round(cov_prev_all, 2),
        "Coverage_2021_2025_Pct": round(cov_prev_2125, 2),
        "Median_Width": round(med_width_wage, 2),
        "Width_Unit": f"Rs. {med_width_wage:.1f} at T=2025 (exp(+/-q)={np.exp(q_wage_prev):.3f}x)"
    })

    # 7: Wage Fallback
    full_fb = wage_results["full_fb"]
    q_wage_fb = wage_results["q_rel_fb"]
    cov_fb_all = float(full_fb["covered"].mean()) * 100.0
    t2125_fb = full_fb[full_fb["Year_Start"].between(2021, 2025)]
    cov_fb_2125 = float(t2125_fb["covered"].mean()) * 100.0 if len(t2125_fb) > 0 else np.nan
    t25_fb = full_fb[full_fb["Year_Start"] == 2025]
    widths_wage_fb = t25_fb["pred_fb"] * (np.exp(q_wage_fb) - np.exp(-q_wage_fb))
    med_width_wage_fb = float(widths_wage_fb.median())
    records.append({
        "Item": "Wage_rate (Fallback Baseline)",
        "Scope_and_Method": f"Paddy Forward Chaining, Conformal Multiplicative (q_rel={q_wage_fb:.4f})",
        "N": len(full_fb),
        "Overall_Coverage_Pct": round(cov_fb_all, 2),
        "Coverage_2021_2025_Pct": round(cov_fb_2125, 2),
        "Median_Width": round(med_width_wage_fb, 2),
        "Width_Unit": f"Rs. {med_width_wage_fb:.1f} at T=2025 (exp(+/-q)={np.exp(q_wage_fb):.3f}x)"
    })

    # 8: Labour Budget Range
    records.append({
        "Item": "Labour Budget Range",
        "Scope_and_Method": "Combined Days [d_lo, d_hi] x Wage [w_lo, w_hi]",
        "N": quadrature_results["n_labour_budget"],
        "Overall_Coverage_Pct": round(quadrature_results["cov_labour_budget_all"], 2),
        "Coverage_2021_2025_Pct": round(quadrature_results["cov_labour_budget_2125"], 2),
        "Median_Width": round(quadrature_results["med_width_labour_budget_pct"], 2),
        "Width_Unit": "% of point estimate"
    })

    # 9: Total Range Quadrature (Forward-Chaining Backtest)
    records.append({
        "Item": "Total Expenditure Range (Quadrature Backtest)",
        "Scope_and_Method": "Point +/- sqrt(sum squared item halfwidths), Contemporaneous Components",
        "N": quadrature_results["n_quadrature"],
        "Overall_Coverage_Pct": round(quadrature_results["cov_quadrature_all"], 2),
        "Coverage_2021_2025_Pct": round(quadrature_results["cov_quadrature_2125"], 2),
        "Median_Width": round(quadrature_results["med_width_quadrature_pct"], 2),
        "Width_Unit": "% of point estimate"
    })

    df_t4 = pd.DataFrame(records)
    note_t4 = (
        "Note: Replaying past years through the app is not a back-test because the deployed lookup holds each district's latest wage. "
        "For Labour Budget Range, coverage across 2023-2025 is 95.77% (68/71) and across 2021-2025 is 97.37% (111/114). "
        "Interval half-widths were calibrated on the same forward-chaining errors used to compute coverage, so overall coverage is close to nominal by construction; the Maha 2026 log (outputs/prospective) is the out-of-sample test."
    )
    save_table(df_t4, "T4_interval_coverage", "Table T4: Prediction Interval Coverage and Widths", note=note_t4)
    with open(REPORT_DIR / "T4_interval_coverage.csv", "a", encoding="utf-8") as f:
        f.write("# Note: Interval half-widths were calibrated on the same forward-chaining errors used to compute coverage, so overall coverage is close to nominal by construction; the Maha 2026 log (outputs/prospective) is the out-of-sample test.\n")
    return df_t4

def wilson_ci(k, n, confidence=0.95):
    if n == 0:
        return (0.0, 0.0)
    import scipy.stats as st
    z = st.norm.ppf(1 - (1 - confidence) / 2)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    margin = (z / denom) * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))
    return (max(0.0, centre - margin), min(1.0, centre + margin))

# =============================================================================
# TABLE T4b: WAGE STALENESS STRATA
# =============================================================================
def generate_t4b_wage_staleness():
    print("\n--- Generating Table T4b: Wage Staleness Strata ---")
    oof_path = Path("outputs/report/oof_predictions_v3.csv")
    oof = pd.read_csv(oof_path)
    oof_wage = oof[oof["target"] == "Wage_rate"].copy()

    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Wage_rate"].notna()].copy()
    paddy["month_idx"] = paddy["Year_Start"] * 12 + paddy["Season"].map({"Maha": 9, "Yala": 3})
    paddy = paddy.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)

    gaps = []
    for _, r in oof_wage.iterrows():
        d = r["District"]
        i = r["Irrigation_Type"]
        yr = r["Year_Start"]
        earlier = paddy[(paddy["District"] == d) & (paddy["Irrigation_Type"] == i) & (paddy["Year_Start"] < yr)]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_yr = int(earlier.loc[best_idx, "Year_Start"])
            gap = int(yr - prev_yr)
        else:
            gap = None
        gaps.append(gap)
    oof_wage["gap"] = gaps

    strata_defs = [
        ("1", oof_wage["gap"] == 1),
        ("2 to 5", oof_wage["gap"].between(2, 5)),
        ("no history/fallback", oof_wage["gap"].isna()),
    ]

    records = []
    for name, mask in strata_defs:
        sub = oof_wage[mask]
        n = len(sub)
        mae = float(np.mean(np.abs(sub["actual"] - sub["deployed_prediction"])))
        mean_act = float(np.mean(sub["actual"]))
        mae_pct = float(mae / mean_act * 100.0)
        covered = (sub["actual"] >= sub["interval_low"]) & (sub["actual"] <= sub["interval_high"])
        k = int(covered.sum())
        cov = float(covered.mean() * 100.0)
        ci_lo, ci_hi = wilson_ci(k, n)
        records.append({
            "Stratum": name,
            "N": n,
            "MAE": round(mae, 2),
            "MAE_over_mean_actual_pct": round(mae_pct, 2),
            "Coverage": round(cov, 2),
            "Coverage_95_CI_Wilson": f"[{ci_lo*100:.2f}%, {ci_hi*100:.2f}%]"
        })

    df_t4b = pd.DataFrame(records)
    note_t4b = (
        "Note: Gap is defined as the evaluation test year (Year_Start) minus the year of the most recent prior recorded survey wage "
        "for the same district and irrigation type. Stratum '1' indicates immediate prior year wage available (gap = 1); "
        "stratum '2 to 5' indicates 2 to 5 elapsed years since last recorded wage; "
        "'no history/fallback' indicates absence of prior recorded history in the training set where the baseline model without log_prev_wage is deployed. "
        "Prediction intervals use nominal 90% conformal calibration (q_rel = 0.1706 for primary model, 0.1963 for fallback); "
        "95% intervals for empirical coverage are calculated via the Wilson score interval."
    )
    save_table(df_t4b, "T4b_wage_staleness", "Table T4b: Wage Prediction Accuracy and Coverage by Gap Stratum", note=note_t4b)
    return df_t4b

# =============================================================================
# TABLE T4c: WAGE ELAPSED BINS
# =============================================================================
def generate_t4c_wage_elapsed():
    print("\n--- Generating Table T4c: Wage Elapsed Bins ---")
    oof_path = Path("outputs/report/oof_predictions_v3.csv")
    oof = pd.read_csv(oof_path)
    oof_wage = oof[oof["target"] == "Wage_rate"].copy()

    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Wage_rate"].notna()].copy()
    paddy["month_idx"] = paddy["Year_Start"] * 12 + paddy["Season"].map({"Maha": 9, "Yala": 3})
    paddy = paddy.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)

    elapsed_list = []
    for _, r in oof_wage.iterrows():
        d = r["District"]
        i = r["Irrigation_Type"]
        yr = r["Year_Start"]
        seas = r["Season"]
        cur_m_idx = yr * 12 + (9 if seas == "Maha" else 3)
        earlier = paddy[(paddy["District"] == d) & (paddy["Irrigation_Type"] == i) & (paddy["Year_Start"] < yr)]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_m_idx = int(earlier.loc[best_idx, "month_idx"])
            elapsed = int(cur_m_idx - prev_m_idx)
        else:
            elapsed = None
        elapsed_list.append(elapsed)
    oof_wage["elapsed_months"] = elapsed_list

    bins_defs = [
        ("<=12", oof_wage["elapsed_months"].notna() & (oof_wage["elapsed_months"] <= 12)),
        ("13-18", oof_wage["elapsed_months"].between(13, 18)),
        (">18", oof_wage["elapsed_months"] > 18),
        ("fallback", oof_wage["elapsed_months"].isna()),
    ]

    records = []
    for name, mask in bins_defs:
        sub = oof_wage[mask]
        n = len(sub)
        mae = float(np.mean(np.abs(sub["actual"] - sub["deployed_prediction"])))
        mean_act = float(np.mean(sub["actual"]))
        mae_pct = float(mae / mean_act * 100.0)
        covered = (sub["actual"] >= sub["interval_low"]) & (sub["actual"] <= sub["interval_high"])
        k = int(covered.sum())
        cov = float(covered.mean() * 100.0)
        ci_lo, ci_hi = wilson_ci(k, n)
        records.append({
            "Elapsed_Bin": name,
            "N": n,
            "MAE": round(mae, 2),
            "MAE_over_mean_actual_pct": round(mae_pct, 2),
            "Coverage": round(cov, 2),
            "Coverage_95_CI_Wilson": f"[{ci_lo*100:.2f}%, {ci_hi*100:.2f}%]"
        })

    df_t4c = pd.DataFrame(records)
    note_t4c = (
        "Note: elapsed_months is defined as the evaluation test season month_idx (Year_Start * 12 + 9 for Maha, "
        "Year_Start * 12 + 3 for Yala) minus the month_idx of the most recent prior recorded survey wage "
        "for the same district and irrigation type. Elapsed bins are categorized as <=12 months, 13-18 months, "
        ">18 months, or fallback (no prior survey history in training data). "
        "Prediction intervals use nominal 90% conformal calibration; "
        "95% intervals for empirical coverage are calculated via the Wilson score interval."
    )
    save_table(df_t4c, "T4c_wage_elapsed", "Table T4c: Wage Prediction Accuracy and Coverage by Elapsed Time Bin", note=note_t4c)
    return df_t4c


# =============================================================================
# TABLE T5: BENCHMARK
# =============================================================================
def generate_t5_benchmark():
    print("\n--- Generating Table T5: Benchmark ---")
    # Load existing benchmark files
    by_group = pd.read_csv("outputs/benchmark/benchmark_by_group.csv")
    sig = pd.read_csv("outputs/benchmark/benchmark_significance_cells.csv")
    sig["n_cells"] = 28
    sig.loc[sig["model"] == "DistrictSeasonMedian", "p_adj_vs_baseline"] = np.nan
    cols = ["model", "n_cells"] + [c for c in sig.columns if c not in ["model", "n_cells"]]
    sig = sig[cols]
    
    # Save formatted versions
    save_table(by_group, "T5_benchmark_by_group", "Table T5a: Benchmark Architecture Mean Ranks by Target Group")
    note_t5b = "Friedman test across 28 evaluation cells: models differ in rank (Friedman p = 3.6e-16; still p = 2.6e-7 without GlobalMedian, AdaBoost, KernelRidge), but no model is distinguishable from the district-season median after Holm correction; 28 cells, not independent, low power."
    save_table(sig, "T5_benchmark_significance_28_cells", "Table T5b: Benchmark 28-Cell Significance Tests (Friedman & Holm-Adjusted Post-Hoc)", note=note_t5b)
    return by_group, sig

# =============================================================================
# TABLE T6: WEATHER EXPERIMENT
# =============================================================================
def generate_t6_weather_experiment():
    print("\n--- Generating Table T6: Weather Experiment ---")
    we = pd.read_csv("outputs/weather_experiment.csv")
    
    # Mark deployment status clearly
    status_map = {
        "a": "Deployed Base",
        "b": "Tested, not deployed",
        "c": "Tested, not deployed",
        "d": "Tested, not deployed",
        "e": "Tested, not deployed",
        "f": "Tested, not deployed (ORACLE research ceiling)"
    }
    we["Deployment_Status"] = we["variant"].map(status_map)
    save_table(we, "T6_weather_experiment", "Table T6: Weather and Policy Features Experiment (Forward Chaining 2018..2025)")
    return we

# =============================================================================
# TABLE T7: COLD LATENCY
# =============================================================================
def generate_t7_cold_latency():
    print("\n--- Generating Table T7: Cold Latency ---")
    t7_csv = REPORT_DIR / "T7_cold_latency.csv"
    if t7_csv.exists():
        # Do not overwrite T7_cold_latency.md
        return pd.read_csv(t7_csv)

    models = ["tree", "dl", "ensemble"]
    records = []
    
    # Run 5 trials of 30 cold calls
    trial_stats = {m: [] for m in models}
    for run in range(1, 6):
        for m in models:
            times_ms = []
            for crop, dist, season, irr, yr, acres in PROFILES:
                req = SimulateRequest(
                    crop=crop, district=dist, season=season, irrigation=irr,
                    year=yr, area_acres=acres, model=m
                )
                _predict_profile.cache_clear()
                t0 = time.perf_counter()
                simulate(req)
                t1 = time.perf_counter()
                times_ms.append((t1 - t0) * 1000.0)
            
            arr = np.array(times_ms)
            p50 = float(np.percentile(arr, 50))
            p95 = float(np.percentile(arr, 95))
            max_t = float(np.max(arr))
            mean_t = float(np.mean(arr))
            trial_stats[m].append({
                "p50": p50, "p95": p95, "max": max_t, "mean": mean_t
            })
            
            records.append({
                "Model": m,
                "Trial": f"Trial {run}",
                "Profiles_Tested": len(PROFILES),
                "p50_ms": round(p50, 2),
                "p95_ms": round(p95, 2),
                "Max_ms": round(max_t, 2),
                "Mean_ms": round(mean_t, 2),
                "Pass_p95_under_500": p95 < 500.0,
                "Max_over_500": max_t > 500.0
            })
            
    # Median across trials for each model
    for m in models:
        med_p50 = float(np.median([s["p50"] for s in trial_stats[m]]))
        med_p95 = float(np.median([s["p95"] for s in trial_stats[m]]))
        med_max = float(np.median([s["max"] for s in trial_stats[m]]))
        med_mean = float(np.median([s["mean"] for s in trial_stats[m]]))
            
        records.append({
            "Model": m,
            "Trial": "Median Across Trials",
            "Profiles_Tested": len(PROFILES),
            "p50_ms": round(med_p50, 2),
            "p95_ms": round(med_p95, 2),
            "Max_ms": round(med_max, 2),
            "Mean_ms": round(med_mean, 2),
            "Pass_p95_under_500": med_p95 < 500.0,
            "Max_over_500": med_max > 500.0
        })

    df_t7 = pd.DataFrame(records)
    note_t7 = "Note: 5 trials of 30 cold calls with profile cache cleared before every request. Reports p50, p95, and max per trial and the median across trials. Cause of spikes not established."
    save_table(df_t7, "T7_cold_latency", "Table T7: Cold Inference Latency Across 30 Diverse Profiles (5 Trials, Cache Cleared)", note=note_t7)
    return df_t7

# =============================================================================
# TABLE T7b: COLD LATENCY (UI MERGE 10 TREE TRIALS)
# =============================================================================
def generate_t7b_cold_latency():
    print("\n--- Generating Table T7b: Cold Latency (UI Merge) ---")
    source_json_path = REPORT_DIR / "sources" / "cold_latency_ui_merge.json"
    if not source_json_path.exists():
        raise FileNotFoundError(f"{source_json_path} missing")

    with open(source_json_path, encoding="utf-8") as f:
        data = json.load(f)

    records = []
    trial_idx = 1
    for run in data.get("runs", []):
        for t in run.get("trials", []):
            tree = t.get("tree", {})
            records.append({
                "Trial": f"Trial {trial_idx}",
                "p50_ms": tree.get("p50_ms"),
                "p95_ms": tree.get("p95_ms"),
                "Max_ms": tree.get("max_ms"),
            })
            trial_idx += 1

    med = data.get("tree_10_trials_medians", {})
    records.append({
        "Trial": "Median Across Trials",
        "p50_ms": med.get("median_p50_ms", round(float(np.median([r["p50_ms"] for r in records])), 2)),
        "p95_ms": med.get("median_p95_ms", round(float(np.median([r["p95_ms"] for r in records])), 2)),
        "Max_ms": med.get("median_max_ms", round(float(np.median([r["Max_ms"] for r in records])), 2)),
    })

    df_t7b = pd.DataFrame(records)
    note_t7b = "Note: Measured on a non-idle development laptop (two Node dev servers running); T7 predates the UI additions."
    save_table(df_t7b, "T7b_cold_latency", "Table T7b: Cold Inference Latency (10 Tree Trials, UI Merge)", note=note_t7b)
    return df_t7b

# =============================================================================
# FIGURES F1 - F5 (300 DPI, CLEAR AXIS LABELS)
# =============================================================================
def generate_figures(input_results, wage_results, quadrature_df, t6_weather):
    print("\n--- Generating Figures F1 to F5 (300 DPI) ---")
    
    # -------------------------------------------------------------------------
    # F1: Wage observed vs predicted mean by Year with 90% interval
    # -------------------------------------------------------------------------
    full_prev = wage_results["full_prev"].copy()
    q_rel = wage_results["q_rel_prev"]
    
    yearly_wage = []
    for T, grp in full_prev.groupby("Year_Start"):
        obs_mean = float(grp["Wage_rate"].mean())
        pred_mean = float(grp["pred_primary"].mean())
        lo_mean = float(grp["pred_primary"].apply(lambda p: p * np.exp(-q_rel)).mean())
        hi_mean = float(grp["pred_primary"].apply(lambda p: p * np.exp(q_rel)).mean())
        yearly_wage.append({
            "Year": int(T),
            "Observed": obs_mean,
            "Predicted": pred_mean,
            "Lower": lo_mean,
            "Upper": hi_mean
        })
    df_f1 = pd.DataFrame(yearly_wage)
    
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=300)
    ax.plot(df_f1["Year"], df_f1["Observed"], marker="o", color="#1f2937", linewidth=2.0, label="Observed Mean Wage")
    ax.plot(df_f1["Year"], df_f1["Predicted"], marker="s", linestyle="--", color="#2563eb", linewidth=2.0, label="Predicted Mean Wage")
    ax.fill_between(df_f1["Year"], df_f1["Lower"], df_f1["Upper"], color="#93c5fd", alpha=0.35, label=f"90% Conformal Interval [exp(±{q_rel:.4f})]")
    ax.set_xlabel("Year Start", fontsize=11, fontweight="medium")
    ax.set_ylabel("Daily Wage Rate (Rs/day)", fontsize=11, fontweight="medium")
    ax.set_title("Figure F1: Paddy Wage Rate - Observed vs Forward-Chaining Predicted Mean (2018–2025)", fontsize=11, fontweight="bold")
    ax.set_xticks(df_f1["Year"])
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9)
    plt.tight_layout()
    f1_path = REPORT_DIR / "F1_wage_observed_vs_predicted.png"
    plt.savefig(f1_path)
    plt.close()
    print(f"  Saved figure: {f1_path}")

    # -------------------------------------------------------------------------
    # F2: Coverage by year for inputs, wage, and total range
    # -------------------------------------------------------------------------
    years = list(range(2018, 2026))
    cov_by_year = {yr: {} for yr in years}
    
    for target in ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]:
        per_T = input_results[target]["cov_per_T"]
        for yr in years:
            cov_by_year[yr][target] = per_T.get(yr, (np.nan, 0))[0] * 100.0
            
    # Wage coverage per year
    for yr, grp in full_prev.groupby("Year_Start"):
        cov_by_year[int(yr)]["Wage_rate"] = float(grp["covered"].mean()) * 100.0
        
    # Total range quadrature coverage per year (forward-chaining backtest)
    with open("outputs/report/sources/quadrature_backtest.json") as f:
        quad_backtest_source = json.load(f)
    quad_cov_map = {int(k): v for k, v in quad_backtest_source["cov_by_year"].items()}
    for yr in years:
        cov_by_year[yr]["Total_Range"] = quad_cov_map.get(yr, np.nan)

    df_f2 = pd.DataFrame.from_dict(cov_by_year, orient="index")
    df_f2.index.name = "Year"
    df_f2 = df_f2.reset_index()

    fig, ax = plt.subplots(figsize=(9, 5.0), dpi=300)
    styles = {
        "Seed_kg_ac": ("#10b981", "o", "-"),
        "Urea_kg_ac": ("#3b82f6", "s", "-"),
        "TSP_kg_ac": ("#8b5cf6", "^", "-"),
        "MOP_kg_ac": ("#f59e0b", "d", "-"),
        "Labour_days_ac": ("#06b6d4", "v", "-"),
        "Wage_rate": ("#ec4899", "p", "--"),
        "Total_Range": ("#e11d48", "*", "-.")
    }
    labels = {
        "Seed_kg_ac": "Seed",
        "Urea_kg_ac": "Urea",
        "TSP_kg_ac": "TSP",
        "MOP_kg_ac": "MOP",
        "Labour_days_ac": "Labour Days",
        "Wage_rate": "Wage Rate",
        "Total_Range": "Total Range (Quadrature)"
    }
    for col in styles:
        color, marker, ls = styles[col]
        lw = 2.5 if col == "Total_Range" else 1.5
        ax.plot(df_f2["Year"], df_f2[col], marker=marker, linestyle=ls, color=color, linewidth=lw, label=labels[col])
        
    ax.axhline(90.0, color="#111827", linestyle=":", linewidth=1.5, label="Nominal 90% Target")
    ax.set_xlabel("Year Start", fontsize=11, fontweight="medium")
    ax.set_ylabel("Empirical Coverage (%)", fontsize=11, fontweight="medium")
    ax.set_title("Figure F2: Empirical Prediction Interval Coverage by Year (2018–2025)", fontsize=11, fontweight="bold")
    ax.set_ylim(40, 105)
    ax.set_xticks(years)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)
    plt.tight_layout()
    f2_path = REPORT_DIR / "F2_coverage_by_year.png"
    plt.savefig(f2_path)
    plt.close()
    print(f"  Saved figure: {f2_path}")

    # -------------------------------------------------------------------------
    # F3: Skill vs median by target with CI bars
    # -------------------------------------------------------------------------
    targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    display_names = ["Seed", "Urea", "TSP", "MOP", "Labour Days"]
    
    skills = []
    err_lo = []
    err_hi = []
    
    for t in targets:
        full_test = input_results[t]["full_test"]
        skill = (1.0 - (input_results[t]["rw_mae_avg"] / input_results[t]["rw_mae_med"])) * 100.0
        
        # Bootstrap skill CI
        districts = full_test["District"].unique()
        K = len(districts)
        dist_groups = {d: grp for d, grp in full_test.groupby("District")}
        rng = np.random.default_rng(SEED)
        boot_skills = []
        for _ in range(2000):
            sampled_dists = rng.choice(districts, size=K, replace=True)
            sampled_dfs = [dist_groups[d] for d in sampled_dists]
            boot_df = pd.concat(sampled_dfs, ignore_index=True)
            b_avg = boot_df["res_avg"].mean()
            b_med = boot_df["res_med"].mean()
            boot_skills.append((1.0 - (b_avg / b_med)) * 100.0)
            
        ci_lo, ci_hi = np.percentile(boot_skills, [2.5, 97.5])
        skills.append(skill)
        err_lo.append(max(0.0, skill - ci_lo))
        err_hi.append(max(0.0, ci_hi - skill))

    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=300)
    x_pos = np.arange(len(targets))
    colors = ["#2563eb" if s >= 0 else "#dc2626" for s in skills]
    bars = ax.bar(x_pos, skills, yerr=[err_lo, err_hi], capsize=5, color=colors, alpha=0.85, edgecolor="#1e293b", linewidth=1.0)
    ax.axhline(0, color="black", linestyle="--", linewidth=0.8)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(display_names, fontsize=10.5, fontweight="medium")
    ax.set_ylabel("Skill vs Hierarchical Median (%)", fontsize=11, fontweight="medium")
    ax.set_title("Figure F3: Averaged Predictor Skill vs Median Baseline (95% District Bootstrap CIs)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle=":", alpha=0.6)

    for bar, s in zip(bars, skills):
        va = "bottom" if s >= 0 else "top"
        ax.annotate(f"{s:+.2f}%",
                    xy=(bar.get_x() + bar.get_width() / 2, s),
                    xytext=(0, 4 if s >= 0 else -12),
                    textcoords="offset points",
                    ha="center", va=va, fontsize=9, fontweight="bold")

    plt.tight_layout()
    f3_path = REPORT_DIR / "F3_skill_vs_median.png"
    plt.savefig(f3_path)
    plt.close()
    print(f"  Saved figure: {f3_path}")

    # -------------------------------------------------------------------------
    # F4: Weather experiment effect sizes with CIs
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=300)
    
    # Filter to non-deployed candidate variants (b through f)
    we_plot = t6_weather[t6_weather["variant"] != "a"].copy()
    
    # Plot grouped bar of MAE diff vs deployed (a)
    target_list = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac", "Wage_rate"]
    variants_list = ["b", "c", "d", "e", "f"]
    var_labels = {
        "b": "(b) + policy_ban",
        "c": "(c) + rain_pre, temp_pre",
        "d": "(d) + rain_clim, temp_clim",
        "e": "(e) + policy_ban, rain_pre, temp_pre",
        "f": "(f) ORACLE_ONLY: (a) + inseason"
    }
    colors_var = ["#f97316", "#06b6d4", "#3b82f6", "#8b5cf6", "#64748b"]

    width = 0.15
    x_base = np.arange(len(target_list))
    
    for i, v in enumerate(variants_list):
        sub_v = we_plot[we_plot["variant"] == v].set_index("target")
        diffs = [sub_v.loc[t, "mae_diff_vs_a"] if t in sub_v.index else 0.0 for t in target_list]
        ci_los = [sub_v.loc[t, "ci_95_low"] if t in sub_v.index else 0.0 for t in target_list]
        ci_his = [sub_v.loc[t, "ci_95_high"] if t in sub_v.index else 0.0 for t in target_list]
        
        yerr_lo = [max(0.0, d - lo) for d, lo in zip(diffs, ci_los)]
        yerr_hi = [max(0.0, hi - d) for d, hi in zip(diffs, ci_his)]
        
        ax.bar(x_base + (i - 2) * width, diffs, width=width, yerr=[yerr_lo, yerr_hi],
               capsize=2, color=colors_var[i], alpha=0.85, label=var_labels[v], edgecolor="#334155")

    ax.axhline(0, color="black", linestyle="--", linewidth=0.8)
    ax.set_xticks(x_base)
    ax.set_xticklabels(["Seed", "Urea", "TSP", "MOP", "Labour", "Wage Rate"], fontsize=10)
    ax.set_ylabel("MAE Difference vs Deployed Model (Δ MAE)", fontsize=11, fontweight="medium")
    ax.set_title("Figure F4: Weather & Policy Feature Effect Sizes (Δ MAE with 95% Cluster CIs)", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left", frameon=True)
    plt.tight_layout()
    f4_path = REPORT_DIR / "F4_weather_experiment.png"
    plt.savefig(f4_path)
    plt.close()
    print(f"  Saved figure: {f4_path}")

    # -------------------------------------------------------------------------
    # F5: The standard paddy example: point and range, before and after overrides
    # -------------------------------------------------------------------------
    # Profile: Anuradhapura, Maha, Irrigated, 2 acres, Year 2025
    cases_f5 = [
        ("ML Defaults\n(0 overrides)", {}),
        ("Partial Overrides\n(Seed=100kg, Urea=120kg)", {"seed_override_kg": 100.0, "urea_override_kg": 120.0}),
        ("All Inputs Overridden\n(Seed, Urea, TSP, MOP)", {"seed_override_kg": 100.0, "urea_override_kg": 120.0, "tsp_override_kg": 50.0, "mop_override_kg": 30.0}),
        ("Full Override\n(Inputs + Labour)", {"seed_override_kg": 100.0, "urea_override_kg": 120.0, "tsp_override_kg": 50.0, "mop_override_kg": 30.0, "labour_days_override": 30.0, "wage_rate_override_rs": 3200.0})
    ]

    points = []
    lows = []
    highs = []
    case_labels = []

    for label, overrides in cases_f5:
        req = SimulateRequest(
            crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated",
            area_acres=2.0, year=2025, **overrides
        )
        res = simulate(req)
        pt = res["pricing"]["inputs_expenditure_total_rs"]
        rng = res["pricing"]["expenditure_range_rs"]
        points.append(pt)
        lows.append(rng["low"])
        highs.append(rng["high"])
        case_labels.append(label)

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=300)
    x_cases = np.arange(len(cases_f5))
    err_low = [pt - lo for pt, lo in zip(points, lows)]
    err_high = [hi - pt for pt, hi in zip(points, highs)]
    
    bars = ax.bar(x_cases, points, yerr=[err_low, err_high], capsize=6,
                  color="#3b82f6", alpha=0.85, edgecolor="#1e3a8a", linewidth=1.2)
    
    ax.set_xticks(x_cases)
    ax.set_xticklabels(case_labels, fontsize=9.5)
    ax.set_ylabel("Total Inputs Expenditure (Rs)", fontsize=11, fontweight="medium")
    ax.set_title("Figure F5: Standard Paddy Example (2 Acres) - Point Total & Quadrature Range", fontsize=11, fontweight="bold")
    ax.grid(axis="y", linestyle=":", alpha=0.6)

    # Annotate point and width
    for bar, pt, lo, hi in zip(bars, points, lows, highs):
        width = hi - lo
        w_pct = (width / pt) * 100 if pt > 0 else 0
        ax.annotate(f"Rs {pt:,.0f}\nRange: [Rs {lo:,.0f}, {hi:,.0f}]\nWidth: Rs {width:,.0f} ({w_pct:.1f}%)",
                    xy=(bar.get_x() + bar.get_width() / 2, hi),
                    xytext=(0, 6), textcoords="offset points",
                    ha="center", va="bottom", fontsize=8.0, fontweight="semibold")

    ax.set_ylim(0, max(highs) * 1.25)
    plt.tight_layout()
    f5_path = REPORT_DIR / "F5_standard_paddy_override.png"
    plt.savefig(f5_path)
    plt.close()
    print(f"  Saved figure: {f5_path}")

# =============================================================================
# DATA FOR T4 QUADRATURE
# =============================================================================
def compute_quadrature_dataset(input_results, wage_results):
    print("\n--- Loading Total Range Quadrature & Labour Budget Dataset (80 Rows) ---")
    sources_dir = Path("outputs/report/sources")
    sources_dir.mkdir(parents=True, exist_ok=True)
    quad_json = sources_dir / "quadrature_backtest.json"
    lb_json = sources_dir / "labour_budget_metrics.json"

    if not quad_json.exists():
        from scripts.evaluate_range_v1 import compute_quadrature_metrics
        compute_quadrature_metrics()

    if not lb_json.exists():
        evaluate_labour_budget_range(input_results, wage_results)

    with open(quad_json) as f:
        quad_data = json.load(f)
    with open(lb_json) as f:
        lb_data = json.load(f)

    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    fc = df[df["Year_Start"].between(2018, 2025)].copy()
    cand = fc[
        (fc["Seed_kg_ac"] > 0) &
        (fc["Urea_kg_ac"] > 0) &
        (fc["TSP_kg_ac"] > 0) &
        (fc["MOP_kg_ac"] > 0) &
        (fc["Labour_Cost"] > 0)
    ].copy().reset_index(drop=True)

    return cand, {
        "n_quadrature": quad_data["n_quadrature"],
        "cov_quadrature_all": quad_data["cov_quadrature_all"],
        "cov_quadrature_2125": quad_data["cov_quadrature_2125"],
        "med_width_quadrature_pct": quad_data["med_width_quadrature_pct"],
        "cov_by_year": {int(k): v for k, v in quad_data["cov_by_year"].items()},
        "n_labour_budget": lb_data["n_labour_budget"],
        "cov_labour_budget_all": lb_data["cov_labour_budget_all"],
        "cov_labour_budget_2125": lb_data["cov_labour_budget_2125"],
        "med_width_labour_budget_pct": lb_data["med_width_labour_budget_pct"]
    }

# =============================================================================
# README.MD
# =============================================================================
def generate_readme():
    print("\n--- Generating outputs/report/README.md ---")
    readme_content = r"""# Report Assets Documentation (`outputs/report/`)

This directory contains all publication tables, figures, and benchmark diagnostics generated for the Cost of Cultivation (COC) ML modeling and calibration release.

## Generating Command
All assets in this directory are generated reproducibly by running:
```bash
python scripts/make_report_assets.py
```

---

## Tables Overview

| Table | File Formats | Source Data / Function | Description |
| :--- | :--- | :--- | :--- |
| **T1: Data Cleaning** | [`T1_data_cleaning.csv`](./T1_data_cleaning.csv), [`T1_data_cleaning.md`](./T1_data_cleaning.md) | `outputs/wage_fix_log.csv`, `outputs/v3b_change_log.csv`, `docs/data_cleaning.md` | Counts of rows modified per data cleaning rule: wage rule (flags ratio <0.9 or >1.1; 6 paddy rows are 8-11x; the 7th is an Anuradhapura Maize Maha 2014 row with ratio 0.897; cause not established; wage replaced with implied value), seed rule (i) assumption (blank unit treated as kg when price and quantity match kg-labelled rows of the same year), seed price invalidation, and fertilizer rule (iii) (Paddy rows where Urea, TSP, and MOP reported quantities are all equal or all >= 90; total and split quantity columns set to NaN; 3 rows modified total: 2 non-aggregate district rows and 1 Whole Island aggregate row). |
| **T2: Inputs Forward Chaining** | [`T2_inputs_paddy_v3_fc.csv`](./T2_inputs_paddy_v3_fc.csv), [`T2_inputs_paddy_v3_fc.md`](./T2_inputs_paddy_v3_fc.md) | `scripts/evaluate_release_v3.py::evaluate_paddy_inputs()` | Forward-chaining evaluation (T in 2018..2025) for the 5 physical input targets on paddy v3. Reports `Model_only_MAE (not deployed)`, `Median_MAE`, and `Deployed_Average_MAE`, with skill and 95% district-cluster bootstrap CIs evaluated for the deployed average vs median baseline. |
| **T3: Wage Variants** | [`T3_wage_variants.csv`](./T3_wage_variants.csv), [`T3_wage_variants.md`](./T3_wage_variants.md) | `scripts/evaluate_wage_variants.py::evaluate_variant()`, `scripts/evaluate_release_v3.py` | Wage forward chaining across 6 model specifications (baseline vs prev-wage vs CCPI lags). Includes per-T MAE, mean MAE, paired district-cluster bootstrap CIs vs baseline (with assertion that point differences lie inside their intervals), and status tags ('Tested, not deployed'). |
| **T4: Interval Coverage** | [`T4_interval_coverage.csv`](./T4_interval_coverage.csv), [`T4_interval_coverage.md`](./T4_interval_coverage.md) | `outputs/report/sources/`, `scripts/evaluate_release_v3.py`, `scripts/evaluate_range_v1.py` | Empirical coverage rates (overall and 2021–2025) and median interval widths across the 5 input conformal intervals, wage multiplicative interval, labour budget product interval, and total expenditure quadrature range backtest. Clarifies 2023-2025 (95.77%) vs 2021-2025 (97.37%) labour budget coverage, and notes labour budget median width of 80.38% (vs obsolete 52.8% literal). |
| **T4b: Wage Staleness Strata** | [`T4b_wage_staleness.csv`](./T4b_wage_staleness.csv), [`T4b_wage_staleness.md`](./T4b_wage_staleness.md) | `outputs/report/oof_predictions_v3.csv` | Out-of-fold forward chaining performance for wage predictions partitioned by staleness stratum: gap = 1 (N=151), gap = 2 to 5 (N=17), and no history / fallback (N=5). Reports N, MAE, MAE / mean actual, empirical coverage, and 95% Wilson confidence intervals. |
| **T4c: Wage Elapsed Bins** | [`T4c_wage_elapsed.csv`](./T4c_wage_elapsed.csv), [`T4c_wage_elapsed.md`](./T4c_wage_elapsed.md) | `outputs/report/oof_predictions_v3.csv` | Out-of-fold forward chaining performance for wage predictions partitioned by elapsed time bins: <=12 months (N=139), 13-18 months (N=15), >18 months (N=14), and fallback (N=5). Reports N, MAE, MAE / mean actual, empirical coverage, and 95% Wilson confidence intervals. |
| **T5a: Benchmark by Group** | [`T5_benchmark_by_group.csv`](./T5_benchmark_by_group.csv), [`T5_benchmark_by_group.md`](./T5_benchmark_by_group.md) | `outputs/benchmark/benchmark_by_group.csv` | Mean ranks and skill scores across model architectures for Physical Inputs (20 cells), Hired Share (4 cells), and Wage Rate (4 cells). |
| **T5b: Benchmark 28 Cells** | [`T5_benchmark_significance_28_cells.csv`](./T5_benchmark_significance_28_cells.csv), [`T5_benchmark_significance_28_cells.md`](./T5_benchmark_significance_28_cells.md) | `outputs/benchmark/benchmark_significance_cells.csv` | Overall Friedman test and Holm-adjusted post-hoc tests vs baseline and deployed models across 28 evaluation cells. Baseline row adjusted p set to NaN. Note highlights that models differ in rank (Friedman p = 3.6e-16; still p = 2.6e-7 without GlobalMedian, AdaBoost, KernelRidge), but no model is distinguishable from the district-season median after Holm correction; 28 cells, not independent, low power. |
| **T6: Weather Experiment** | [`T6_weather_experiment.csv`](./T6_weather_experiment.csv), [`T6_weather_experiment.md`](./T6_weather_experiment.md) | `outputs/weather_experiment.csv`, `scripts/evaluate_weather_experiment.py` | Evaluation of weather (pre-season and climatology) and policy features across all targets, with 95% cluster bootstrap CIs and explicit 'Tested, not deployed' status labels. |
| **T7: Cold Latency** | [`T7_cold_latency.csv`](./T7_cold_latency.csv), [`T7_cold_latency.md`](./T7_cold_latency.md) | `scripts/benchmark_cold_latency.py` | True cold-start API latency across 30 diverse profiles with profile cache invalidated prior to every call across 5 trials. Reports p50, p95, max, mean per trial and the median across trials, with Pass_p95_under_500 and Max_over_500 columns. Cause of spikes not established. |

---

## Figures Overview (300 DPI)

| Figure | Image File | Description |
| :--- | :--- | :--- |
| **F1** | [`F1_wage_observed_vs_predicted.png`](./F1_wage_observed_vs_predicted.png) | Observed vs forward-chaining predicted mean daily wage rate by year (2018–2025) with shaded 90% conformal prediction interval band. |
| **F2** | [`F2_coverage_by_year.png`](./F2_coverage_by_year.png) | Empirical interval coverage per year for the 5 physical inputs, wage rate, and total cost quadrature range against the 90% nominal line. |
| **F3** | [`F3_skill_vs_median.png`](./F3_skill_vs_median.png) | Averaged predictor skill score vs median baseline by input target, showing 95% district-cluster bootstrap confidence intervals. |
| **F4** | [`F4_weather_experiment.png`](./F4_weather_experiment.png) | Weather and policy feature effect sizes (MAE difference vs deployed model) across targets, with 95% cluster bootstrap error bars. |
| **F5** | [`F5_standard_paddy_override.png`](./F5_standard_paddy_override.png) | Standard paddy example (2 acres, Anuradhapura Maha) point cost and quadrature prediction intervals before and after user overrides. |
"""
    readme_path = REPORT_DIR / "README.md"
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(readme_content)
    print(f"  Saved documentation: {readme_path}")

# =============================================================================
# MAIN
# =============================================================================
def main():
    print("=" * 85)
    print("GENERATING ALL REPORT ASSETS (outputs/report/)")
    print("=" * 85)

    # 1. Base forward-chaining evaluations
    print("\nRunning base forward chaining evaluations...")
    input_results = evaluate_paddy_inputs()
    wage_results = evaluate_paddy_wage()
    
    # Wage variants data
    paddy_full, d_wage = wage_results["paddy_full"], wage_results["full_prev"]
    
    # Need d_wage prepared with CCPI lags
    # Compute lags on paddy_full
    paddy_w = paddy_full.copy()
    log_lag0, log_lag6, log_lag12 = [], [], []
    for _, r in paddy_w.iterrows():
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
    paddy_w["log_ccpi_lag0"] = log_lag0
    paddy_w["log_ccpi_lag6"] = log_lag6
    paddy_w["log_ccpi_lag12"] = log_lag12
    
    d_wage_prep = paddy_w[paddy_w["prev_wage"].notna()].copy().reset_index(drop=True)

    # 2. Quadrature dataset (generates sources if missing)
    cand_quad, quad_metrics = compute_quadrature_dataset(input_results, wage_results)

    # 3. Tables
    df_t1 = generate_t1_data_cleaning()
    df_t2 = generate_t2_inputs_fc(input_results)
    df_t3 = generate_t3_wage_variants(paddy_full, d_wage_prep)
    df_t4 = generate_t4_interval_coverage(input_results, wage_results, quad_metrics)
    df_t4b = generate_t4b_wage_staleness()
    df_t4c = generate_t4c_wage_elapsed()
    generate_t5_benchmark()
    df_t6 = generate_t6_weather_experiment()
    generate_t7_cold_latency()
    generate_t7b_cold_latency()

    # 4. Figures
    generate_figures(input_results, wage_results, cand_quad, df_t6)

    # 5. README
    generate_readme()

    print("\n" + "=" * 85)
    print("ALL REPORT ASSETS GENERATED SUCCESSFULLY!")
    print("=" * 85)

if __name__ == "__main__":
    main()
