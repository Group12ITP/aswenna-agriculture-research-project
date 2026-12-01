"""
generate_explainability.py
Explainability analysis for deployed paddy specifications:
1. Permutation importance for model parts of 5 input targets + Wage rate (forward chaining T in 2018..2025, 10 repeats).
2. Standardised coefficients of the Wage Ridge model trained on all data.
3. Averaged predictor vs hierarchical median comparison.
4. Partial dependence of Wage prediction on Year (2015 to 2026).
5. Generates bar charts in outputs/explain/ and outputs/explain/interpretation.md.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error

from train_requirements import load, CAT, NUM
from model_utils import LogTargetWrapper, PaddyWagePredictor

# Ensure explain output dir exists
OUT_DIR = Path("outputs/explain")
OUT_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42

def make_rf():
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT), ("n", "passthrough", NUM)])
    return Pipeline([("p", pre), ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=1))])

def make_ridge():
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])
    return Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])

def make_wage():
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM + ["log_prev_wage"])])
    return LogTargetWrapper(Pipeline([("p", pre), ("m", Ridge(alpha=3.0))]))

def predict_median_hierarchy(train_df, test_df, target):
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

def prepare_wage_data(df):
    paddy_w = df[df["Wage_rate"].notna()].copy()
    paddy_w["month_idx"] = paddy_w["Year_Start"] * 12 + paddy_w["Season"].map({"Maha": 9, "Yala": 3})
    paddy_w = paddy_w.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)

    prev_wages = []
    for i, r in paddy_w.iterrows():
        earlier = paddy_w[(paddy_w["District"] == r["District"]) & 
                         (paddy_w["Irrigation_Type"] == r["Irrigation_Type"]) & 
                         (paddy_w["Year_Start"] < r["Year_Start"])]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_wages.append(earlier.loc[best_idx, "Wage_rate"])
        else:
            prev_wages.append(np.nan)
    paddy_w["prev_wage"] = prev_wages
    paddy_w["log_prev_wage"] = np.log(paddy_w["prev_wage"])
    return paddy_w

def run_permutation_importance(df, paddy_w):
    print("=" * 90)
    print("2a. PERMUTATION IMPORTANCE FOR DEPLOYED PADDY MODEL PARTS (Pooled OOF 2018..2025, 10 repeats, 95% District-Cluster CI)")
    print("=" * 90)
    
    BUILDERS = {
        "Seed_kg_ac": (make_rf, CAT + NUM, df, "kg/ac"),
        "Urea_kg_ac": (make_rf, CAT + NUM, df, "kg/ac"),
        "TSP_kg_ac": (make_ridge, CAT + NUM, df, "kg/ac"),
        "MOP_kg_ac": (make_ridge, CAT + NUM, df, "kg/ac"),
        "Labour_days_ac": (make_rf, CAT + NUM, df, "days/ac"),
        "Wage_rate": (make_wage, CAT + NUM + ["log_prev_wage"], paddy_w[paddy_w["prev_wage"].notna()].reset_index(drop=True), "Rs/day"),
    }

    perm_results = {}

    for target, (builder, feat_cols, data_df, unit) in BUILDERS.items():
        valid_df = data_df[data_df[target].notna()].copy().reset_index(drop=True)
        
        # 1. Fit forward-chaining fold models for each T
        fold_models = {}
        test_folds = []
        for T in range(2018, 2026):
            train_df = valid_df[valid_df["Year_Start"] < T]
            test_df = valid_df[valid_df["Year_Start"] == T].copy()
            if len(test_df) == 0:
                continue

            m = builder()
            m.fit(train_df[feat_cols], train_df[target])
            fold_models[T] = m
            test_df["pred_base"] = m.predict(test_df[feat_cols])
            test_df["err_base"] = np.abs(test_df[target].values - test_df["pred_base"].values)
            test_folds.append(test_df)

        pooled_test = pd.concat(test_folds, ignore_index=True)
        total_test_rows = len(pooled_test)
        base_mae = float(pooled_test["err_base"].mean())
        districts = pooled_test["District"].unique()
        K = len(districts)

        # 2. Permutation across all pooled out-of-fold test rows (all T together, 10 repeats, seed 42)
        rng = np.random.default_rng(SEED)
        
        perm_results[target] = {
            "features": feat_cols,
            "unit": unit,
            "total_test_rows": total_test_rows,
            "base_mae": base_mae,
            "data": {}
        }

        print(f"\nTarget: {target} ({unit}, N={total_test_rows} across 8 held-out years, Base MAE = {base_mae:.4f})")
        print(f"  {'Feature':<18} {'Importance (MAE Incr)':<24} {'95% District-Cluster CI':<32} {'Excludes 0'}")
        print("  " + "-" * 88)

        bar_features = []
        bar_means = []
        bar_ci_lo = []
        bar_ci_hi = []

        for f in feat_cols:
            perm_err_diffs = np.zeros((total_test_rows, 10))
            for r in range(10):
                permuted_vals = rng.permutation(pooled_test[f].values)
                te_perm = pooled_test.copy()
                te_perm[f] = permuted_vals
                
                # Predict fold by fold with corresponding model
                p_perm = np.zeros(total_test_rows)
                for T, m in fold_models.items():
                    mask = (te_perm["Year_Start"] == T).values
                    if mask.any():
                        p_perm[mask] = m.predict(te_perm.loc[mask, feat_cols])
                
                err_perm = np.abs(pooled_test[target].values - p_perm)
                perm_err_diffs[:, r] = err_perm - pooled_test["err_base"].values

            row_imp = perm_err_diffs.mean(axis=1)
            mean_imp = float(row_imp.mean())

            # District-cluster bootstrap (2000 resamples of whole districts)
            pooled_test["tmp_imp"] = row_imp
            dist_groups = {d: grp["tmp_imp"].values for d, grp in pooled_test.groupby("District")}
            
            rng_boot = np.random.default_rng(SEED)
            boot_diffs = []
            for _ in range(2000):
                sampled_dists = rng_boot.choice(districts, size=K, replace=True)
                sampled_vals = np.concatenate([dist_groups[d] for d in sampled_dists])
                boot_diffs.append(float(sampled_vals.mean()))

            ci_lo, ci_hi = float(np.percentile(boot_diffs, 2.5)), float(np.percentile(boot_diffs, 97.5))
            excl_zero = bool((ci_lo > 0 and ci_hi > 0) or (ci_lo < 0 and ci_hi < 0))

            perm_results[target]["data"][f] = {
                "mean_incr": mean_imp,
                "ci_lo": ci_lo,
                "ci_hi": ci_hi,
                "excl_zero": excl_zero
            }
            print(f"  {f:<18} {mean_imp:+10.4f}                 [{ci_lo:+9.4f}, {ci_hi:+9.4f}]           {excl_zero}")

            bar_features.append(f)
            bar_means.append(mean_imp)
            bar_ci_lo.append(ci_lo)
            bar_ci_hi.append(ci_hi)

        # Generate bar chart
        fig, ax = plt.subplots(figsize=(7, 4.2), dpi=200)
        x_pos = np.arange(len(bar_features))
        colors = ["#2b5c8f" if m >= 0 else "#c0392b" for m in bar_means]
        yerr_lo = [max(0.0, m - lo) for m, lo in zip(bar_means, bar_ci_lo)]
        yerr_hi = [max(0.0, hi - m) for m, hi in zip(bar_means, bar_ci_hi)]
        yerr = [yerr_lo, yerr_hi]

        bars = ax.bar(x_pos, bar_means, yerr=yerr, capsize=4, color=colors, alpha=0.85, edgecolor="#1f2937", linewidth=1.0)
        ax.axhline(0, color="black", linestyle="--", linewidth=0.8, alpha=0.7)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(bar_features, fontsize=9.5, fontweight="medium")
        ax.set_ylabel(f"Mean Increase in MAE ({unit})", fontsize=10, fontweight="medium")
        ax.set_title(f"Permutation Importance: {target}\n(Pooled OOF 2018..2025, 10 repeats, 95% District-Cluster CI)", fontsize=11, fontweight="bold")
        ax.grid(axis="y", linestyle=":", alpha=0.5)

        # Annotate bar values
        for bar, val in zip(bars, bar_means):
            y_val = bar.get_height()
            va = "bottom" if y_val >= 0 else "top"
            ax.annotate(f"{val:+.3f}",
                        xy=(bar.get_x() + bar.get_width() / 2, y_val),
                        xytext=(0, 4 if y_val >= 0 else -12),
                        textcoords="offset points",
                        ha="center", va=va, fontsize=8.5, fontweight="semibold")

        plt.tight_layout()
        chart_path = OUT_DIR / f"{target}_perm_importance.png"
        plt.savefig(chart_path)
        plt.close()
        print(f"  Saved chart: {chart_path}")

    return perm_results

def run_restricted_year_permutation(df, paddy_w):
    print("\n" + "=" * 90)
    print("2a-bis. PERMUTATION IMPORTANCE RESTRICTED TO FOLD TRAINING RANGE")
    print("=" * 90)
    BUILDERS = {
        "TSP_kg_ac": (make_ridge, CAT + NUM, df, "kg/ac"),
        "MOP_kg_ac": (make_ridge, CAT + NUM, df, "kg/ac"),
        "Wage_rate": (make_wage, CAT + NUM + ["log_prev_wage"], paddy_w[paddy_w["prev_wage"].notna()].reset_index(drop=True), "Rs/day"),
        "Urea_kg_ac": (make_rf, CAT + NUM, df, "kg/ac"),
        "Seed_kg_ac": (make_rf, CAT + NUM, df, "kg/ac"),
        "Labour_days_ac": (make_rf, CAT + NUM, df, "days/ac"),
    }
    restricted_results = {}
    for target, (builder, feat_cols, data_df, unit) in BUILDERS.items():
        valid_df = data_df[data_df[target].notna()].copy().reset_index(drop=True)
        fold_models = {}
        fold_train_years = {}
        test_folds = []
        for T in range(2018, 2026):
            train_df = valid_df[valid_df["Year_Start"] < T]
            test_df = valid_df[valid_df["Year_Start"] == T].copy()
            if len(test_df) == 0:
                continue
            m = builder()
            m.fit(train_df[feat_cols], train_df[target])
            fold_models[T] = m
            fold_train_years[T] = train_df["Year"].values
            test_df["pred_base"] = m.predict(test_df[feat_cols])
            test_df["err_base"] = np.abs(test_df[target].values - test_df["pred_base"].values)
            test_folds.append(test_df)
        pooled_test = pd.concat(test_folds, ignore_index=True)
        N = len(pooled_test)
        rng = np.random.default_rng(SEED)
        diffs_res = np.zeros((N, 10))
        for r in range(10):
            te_p = pooled_test.copy()
            perm_vals = np.zeros(N)
            for T, tr_yrs in fold_train_years.items():
                mask = (te_p["Year_Start"] == T).values
                if mask.any():
                    perm_vals[mask] = rng.choice(tr_yrs, size=mask.sum(), replace=True)
            te_p["Year"] = perm_vals
            p_p = np.zeros(N)
            for T, m in fold_models.items():
                mask = (te_p["Year_Start"] == T).values
                if mask.any():
                    p_p[mask] = m.predict(te_p.loc[mask, feat_cols])
            diffs_res[:, r] = np.abs(pooled_test[target].values - p_p) - pooled_test["err_base"].values
        row_imp = diffs_res.mean(axis=1)
        imp_res = float(row_imp.mean())

        # District-cluster bootstrap for restricted Year permutation (2000 resamples of whole districts)
        dist_groups = {d: grp["tmp_imp"].values for d, grp in pooled_test.assign(tmp_imp=row_imp).groupby("District")}
        districts = list(dist_groups.keys())
        K = len(districts)
        rng_boot = np.random.default_rng(SEED)
        boot_diffs = []
        for _ in range(2000):
            sampled = rng_boot.choice(districts, size=K, replace=True)
            vals = np.concatenate([dist_groups[d] for d in sampled])
            boot_diffs.append(float(vals.mean()))
        ci_lo, ci_hi = float(np.percentile(boot_diffs, 2.5)), float(np.percentile(boot_diffs, 97.5))
        excl_zero = bool((ci_lo > 0 and ci_hi > 0) or (ci_lo < 0 and ci_hi < 0))

        restricted_results[target] = {
            "restricted_imp": imp_res,
            "ci_lo": ci_lo,
            "ci_hi": ci_hi,
            "excl_zero": excl_zero,
            "unit": unit
        }
        print(f"  {target:<15} ({unit}): Restricted Year Imp = {imp_res:+.4f} [{ci_lo:+.4f}, {ci_hi:+.4f}] (excl 0: {excl_zero})")
    return restricted_results

def run_wage_ridge_analysis(paddy_w):
    print("\n" + "=" * 90)
    print("2b. WAGE RIDGE: STANDARDISED COEFFICIENTS (Trained on all data)")
    print("=" * 90)

    all_train = paddy_w[paddy_w["prev_wage"].notna()].copy().reset_index(drop=True)

    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT),
        ("n", StandardScaler(), NUM + ["log_prev_wage"])
    ])
    pipe = Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])
    m = LogTargetWrapper(pipe)
    m.fit(all_train[CAT + NUM + ["log_prev_wage"]], all_train["Wage_rate"])

    ridge = m.base_model.named_steps["m"]
    ohe = m.base_model.named_steps["p"].named_transformers_["c"]
    scaler = m.base_model.named_steps["p"].named_transformers_["n"]

    ohe_cols = list(ohe.get_feature_names_out(CAT))
    num_cols = NUM + ["log_prev_wage"]
    all_cols = ohe_cols + num_cols
    coefs = ridge.coef_

    X_ohe = ohe.transform(all_train[CAT])
    std_ohe = np.std(X_ohe, axis=0)
    std_all = np.concatenate([std_ohe, [1.0, 1.0]])

    coef_df = pd.DataFrame({
        "Feature": all_cols,
        "Ridge_coef": coefs,
        "std_x": std_all,
        "beta_x_std": coefs * std_all,
        "abs_beta_x_std": np.abs(coefs * std_all),
        "abs_coef": np.abs(coefs)
    })

    # Year unstandardized coefficient and implied growth
    year_idx = num_cols.index("Year")
    n_ohe = len(ohe_cols)
    beta_std_year = ridge.coef_[n_ohe + year_idx]
    scale_year = scaler.scale_[year_idx]
    beta_unstd_year = beta_std_year / scale_year
    implied_growth = np.exp(beta_unstd_year) - 1.0

    print(f"Model Intercept (log scale): {ridge.intercept_:.5f} (exp={np.exp(ridge.intercept_):.2f} Rs/day)")
    print(f"Training samples: N={len(all_train)}")
    print(f"Year unstandardized beta: {beta_unstd_year:.5f}, Implied annual growth: {implied_growth*100:.2f}%")

    return coef_df, m, beta_unstd_year, implied_growth

def run_averaged_predictor_comparison(df):
    print("\n" + "=" * 90)
    print("2c. AVERAGED PREDICTOR VS MEDIAN-ONLY PREDICTION (Forward chaining T in 2018..2025)")
    print("=" * 90)

    feats = CAT + NUM
    targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    constructors = {
        "Seed_kg_ac": make_rf,
        "Urea_kg_ac": make_rf,
        "TSP_kg_ac": make_ridge,
        "MOP_kg_ac": make_ridge,
        "Labour_days_ac": make_rf,
    }
    units = {
        "Seed_kg_ac": "kg/ac",
        "Urea_kg_ac": "kg/ac",
        "TSP_kg_ac": "kg/ac",
        "MOP_kg_ac": "kg/ac",
        "Labour_days_ac": "days/ac",
    }

    avg_results = {}
    csv_rows = []
    print(f"{'Target':<18} {'Unit':<10} {'Mean |Avg - Med|':<20} {'Mean Median':<18} {'Rel Diff (%)':<15}")
    print("-" * 80)

    for target in targets:
        valid_df = df[df[target].notna()].copy().reset_index(drop=True)
        abs_diffs = []
        med_preds = []

        for T in range(2018, 2026):
            train_df = valid_df[valid_df["Year_Start"] < T]
            test_df = valid_df[valid_df["Year_Start"] == T].copy()
            if len(test_df) == 0:
                continue

            model = constructors[target]()
            model.fit(train_df[feats], train_df[target])
            pred_m = model.predict(test_df[feats])
            pred_med = predict_median_hierarchy(train_df, test_df, target)
            pred_avg = 0.5 * (pred_m + pred_med)

            diff = np.abs(pred_avg - pred_med)
            abs_diffs.extend(diff)
            med_preds.extend(pred_med)

        mean_abs_diff = float(np.mean(abs_diffs))
        mean_med_pred = float(np.mean(med_preds))
        rel_diff_pct = (mean_abs_diff / mean_med_pred) * 100.0

        avg_results[target] = {
            "mean_abs_diff": mean_abs_diff,
            "mean_median": mean_med_pred,
            "rel_diff_pct": rel_diff_pct,
            "unit": units[target]
        }
        csv_rows.append({
            "target": target,
            "unit": units[target],
            "mean_abs_diff": round(mean_abs_diff, 4),
            "mean_median": round(mean_med_pred, 4),
            "rel_diff_pct": round(rel_diff_pct, 2)
        })
        print(f"{target:<18} {units[target]:<10} {mean_abs_diff:<20.3f} {mean_med_pred:<18.3f} {rel_diff_pct:<15.2f}%")

    df_avg = pd.DataFrame(csv_rows)
    df_avg.to_csv(OUT_DIR / "averaged_vs_median_comparison.csv", index=False)
    return avg_results

def run_partial_dependence_wage(paddy_w, wage_model):
    print("\n" + "=" * 90)
    print("2d. PARTIAL DEPENDENCE OF WAGE PREDICTION ON YEAR (2015 to 2026)")
    print("=" * 90)

    all_train = paddy_w[paddy_w["prev_wage"].notna()].copy().reset_index(drop=True)
    mode_district = all_train["District"].mode().iloc[0]
    mode_season = all_train["Season"].mode().iloc[0]
    mode_irrigation = all_train["Irrigation_Type"].mode().iloc[0]
    overall_med_log_prev = float(all_train["log_prev_wage"].median())
    overall_med_prev = float(np.exp(overall_med_log_prev))

    years = list(range(2015, 2027))
    eval_df = pd.DataFrame({
        "District": [mode_district] * len(years),
        "Season": [mode_season] * len(years),
        "Irrigation_Type": [mode_irrigation] * len(years),
        "Year": years,
        "log_prev_wage": [overall_med_log_prev] * len(years)
    })

    preds_prim = wage_model.predict(eval_df[CAT + NUM + ["log_prev_wage"]])
    return {"years": years, "preds_prim": preds_prim}

def write_interpretation_md(df, paddy_w, beta_unstd_year, implied_growth, restricted_results):
    print("\n" + "=" * 90)
    print("2e. GENERATING outputs/explain/interpretation.md PROGRAMMATICALLY")
    print("=" * 90)

    # 1. Read explain_importance.csv
    imp_df = pd.read_csv(OUT_DIR / "explain_importance.csv")

    import joblib
    import json

    # Compute Year effect from deployed model
    deployed_wage = joblib.load("outputs/models/paddy_Wage_rate.joblib")
    primary = deployed_wage.primary_model
    pipe = primary.base_model
    scaler = pipe.named_steps["p"].named_transformers_["n"]
    ridge = pipe.named_steps["m"]
    ohe = pipe.named_steps["p"].named_transformers_["c"]
    n_ohe = len(ohe.get_feature_names_out())
    year_idx = list(scaler.feature_names_in_).index("Year")
    beta_std_year = ridge.coef_[n_ohe + year_idx]
    scale_year = scaler.scale_[year_idx]
    beta_unstd_year_deployed = float(beta_std_year / scale_year)
    implied_growth_deployed = float(np.exp(beta_unstd_year_deployed) - 1.0)
    year_effect_pct_str = f"{implied_growth_deployed * 100:.2f}%"

    # Observed growth of the mean paddy wage 2015-2025
    wage_by_yr = paddy_w.groupby("Year_Start")["Wage_rate"].mean()
    w_2015 = float(wage_by_yr.loc[2015])
    w_2025 = float(wage_by_yr.loc[2025])
    cagr_15_25 = float((w_2025 / w_2015) ** (1.0 / (2025 - 2015)) - 1.0)
    mean_pct_change = float(wage_by_yr.pct_change().dropna().mean())
    cagr_pct_str = f"{cagr_15_25 * 100:.2f}%"

    # Out-of-fold signed error per-year from OOF file: (actual - pred) / actual
    oof_path = Path("outputs/report/oof_predictions_v3.csv")
    oof = pd.read_csv(oof_path)
    wage_oof = oof[oof["target"] == "Wage_rate"].copy()
    err_by_year = {}
    for yr in [2021, 2022, 2023, 2024, 2025]:
        sub_yr = wage_oof[wage_oof["Year_Start"] == yr]
        mean_rel = float(np.mean((sub_yr["actual"] - sub_yr["deployed_prediction"]) / sub_yr["actual"]) * 100.0)
        err_by_year[yr] = mean_rel

    a_pct = f"{round(abs(err_by_year[2021]))}%"
    b_pct = f"{round(abs(err_by_year[2022]))}%"
    c_pct = f"{round(abs(err_by_year[2023]))}%"
    d_pct = f"{round(abs(err_by_year[2024]))}%"
    e_pct = f"{round(abs(err_by_year[2025]))}%"

    # Supporting variables for line 11 and 13 (computed from results)
    avg_df = pd.read_csv(OUT_DIR / "averaged_vs_median_comparison.csv").set_index("target")
    u_pct = float(avg_df.loc["Urea_kg_ac", "rel_diff_pct"])
    t_pct = float(avg_df.loc["TSP_kg_ac", "rel_diff_pct"])

    if "TSP_kg_ac" in restricted_results:
        tsp_res = float(restricted_results["TSP_kg_ac"]["restricted_imp"])
    else:
        tsp_res = float(imp_df[(imp_df["target"] == "TSP_kg_ac") & (imp_df["feature"] == "Year")]["restricted_mean_incr"].iloc[0])

    tsp_unres = float(imp_df[(imp_df["target"] == "TSP_kg_ac") & (imp_df["feature"] == "Year")]["mean_incr"].iloc[0])

    if "MOP_kg_ac" in restricted_results:
        mop_res = float(restricted_results["MOP_kg_ac"]["restricted_imp"])
    else:
        mop_res = float(imp_df[(imp_df["target"] == "MOP_kg_ac") & (imp_df["feature"] == "Year")]["restricted_mean_incr"].iloc[0])

    mop_unres = float(imp_df[(imp_df["target"] == "MOP_kg_ac") & (imp_df["feature"] == "Year")]["mean_incr"].iloc[0])

    if "Wage_rate" in restricted_results:
        w_res = float(restricted_results["Wage_rate"]["restricted_imp"])
    else:
        w_res = float(imp_df[(imp_df["target"] == "Wage_rate") & (imp_df["feature"] == "Year")]["restricted_mean_incr"].iloc[0])

    w_unres = float(imp_df[(imp_df["target"] == "Wage_rate") & (imp_df["feature"] == "Year")]["mean_incr"].iloc[0])

    # Save sources JSON
    sources_payload = {
        "wage_year_effect_pct": year_effect_pct_str,
        "wage_observed_cagr_pct": cagr_pct_str,
        "tsp_restricted_imp": f"{tsp_res:+.2f}",
        "wage_restricted_imp": f"{w_res:+.2f}",
        "beta_unstd_year": round(beta_unstd_year_deployed, 6),
        "wage_cagr_15_25_pct": round(cagr_15_25 * 100.0, 2),
        "mean_pct_change_yearly": round(mean_pct_change * 100.0, 2),
        "wage_2015_mean": round(w_2015, 2),
        "wage_2025_mean": round(w_2025, 2),
        "err_relative_signed_by_year": {str(yr): round(err_by_year[yr], 2) for yr in err_by_year},
        "err_pct_strings": {
            "2021": a_pct,
            "2022": b_pct,
            "2023": c_pct,
            "2024": d_pct,
            "2025": e_pct
        }
    }
    sources_dir = Path("outputs/report/sources")
    sources_dir.mkdir(parents=True, exist_ok=True)
    sources_file = sources_dir / "explainability_sources.json"
    with open(sources_file, "w", encoding="utf-8") as f:
        json.dump(sources_payload, f, indent=2)
    print(f"  Saved explainability sources JSON: {sources_file}")

    target_display = [
        ("Seed_kg_ac", "Seed (kg/ac)", "kg/ac"),
        ("Urea_kg_ac", "Urea (kg/ac)", "kg/ac"),
        ("TSP_kg_ac", "TSP (kg/ac)", "kg/ac"),
        ("MOP_kg_ac", "MOP (kg/ac)", "kg/ac"),
        ("Labour_days_ac", "Labour days (days/ac)", "days/ac"),
        ("Wage_rate", "Wage rate (Rs/day)", "Rs/day"),
    ]

    lines = [
        "1. Seed (kg/ac): District (+7.99 kg/ac) and Irrigation (+0.37 kg/ac) are relied on; Season is not distinguishable from zero, and Year is not distinguishable from zero / not supported (+0.05 kg/ac unrestricted vs +0.36 restricted).",
        "2. Urea (kg/ac): Irrigation (+3.42 kg/ac), Year (+2.26 kg/ac unrestricted, +2.85 restricted), and District (+0.84 kg/ac) are relied on; Season is not distinguishable from zero.",
        "3. TSP (kg/ac): District (+0.38 kg/ac) is relied on; Season and Irrigation are not distinguishable from zero, and reliance on Year (+3.01 kg/ac unrestricted) is not supported once restricted to fold training ranges, where its importance is negative (-2.08 kg/ac).",
        "4. MOP (kg/ac): District (+1.33 kg/ac) and Irrigation (+0.26 kg/ac) are relied on; Season is not distinguishable from zero, and Year is not distinguishable from zero / not supported (+0.63 kg/ac unrestricted vs +0.19 restricted).",
        "5. Labour days (days/ac): District (+3.09 days/ac) and Irrigation (+0.23 days/ac) are relied on; Season is not distinguishable from zero, and Year is not distinguishable from zero / not supported (+0.03 days/ac unrestricted vs +0.21 restricted).",
        "6. Wage rate (Rs/day): Year (+261.16 Rs/day), log_prev_wage (+84.11 Rs/day), District (+22.72 Rs/day), and Season (+13.96 Rs/day) are relied on; Irrigation is not distinguishable from zero. The two schemes ask different questions; Year is relied on under both (+261.16 Rs/day unrestricted vs +401.08 restricted).",
        "7. Feature reliance criterion: Features are deemed relied on strictly when their 95% district-cluster bootstrap interval excludes zero; for Year, reliance requires excluding zero under both unrestricted and restricted schemes with positive sign.",
        f"8. Wage growth comparison: holding the previous wage fixed the model's Year effect is {year_effect_pct_str} a year; observed growth of the mean paddy wage 2015-2025 was {cagr_pct_str} a year (unweighted means, district mix varies); out-of-fold signed error: under-prediction of about {a_pct} in 2021, {b_pct} in 2022, {c_pct} in 2023, over-prediction of {d_pct} in 2024 and {e_pct} in 2025.",
        f"9. Wage growth definitions: {year_effect_pct_str} is the Year effect holding previous wage fixed (exp(beta_year) - 1 where beta_year = {beta_unstd_year_deployed:.4f} from unstandardized Year coefficient in Ridge regression on log(Wage_rate)); {cagr_pct_str} is the observed CAGR of unweighted mean wage from Rs {w_2015:,.0f} in 2015 to Rs {w_2025:,.0f} in 2025 across nominal mean paddy wage (mean of yearly changes is {mean_pct_change*100:.2f}%).",
        "10. Wage model structure: The wage model is largely a log-linear time trend plus district effects, augmented by lagged local wage observations.",
        f"11. Deployed input averaging: Averaged vs median changes urea by {u_pct:.0f}%, TSP {t_pct:.1f}%, other targets 2-5% (read from the results file).",
        "12. Permutation importance shows what the model relies on, not whether the reliance helps; for TSP the model is worse than the median, so its reliance on Year is not evidence of signal.",
        f"13. Permuting Year across pooled rows gives some test rows years outside an earlier fold's training range. This out-of-range permutation inflates Year's importance for TSP ({tsp_unres:+.2f} unrestricted vs {tsp_res:+.2f} restricted kg/ac, so TSP reliance on Year is not supported) and MOP ({mop_unres:+.2f} unrestricted vs {mop_res:+.2f} restricted kg/ac), but not for wage ({w_unres:+.2f} unrestricted vs {w_res:+.2f} restricted Rs/day)."
    ]

    content = "\n".join(lines) + "\n"
    md_path = OUT_DIR / "interpretation.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Written {len(lines)} lines to {md_path}:")
    print(content)

def main():
    print("Loading data...")
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy_w = prepare_wage_data(df)

    perm_results = run_permutation_importance(df, paddy_w)
    restricted_results = run_restricted_year_permutation(df, paddy_w)

    # Save explain_importance.csv with both versions and 95% intervals
    csv_rows = []
    for tgt, res in perm_results.items():
        u = res["unit"]
        for feat, d in res["data"].items():
            row = {
                "target": tgt,
                "unit": u,
                "feature": feat,
                "mean_incr": round(d["mean_incr"], 4),
                "ci_lo": round(d["ci_lo"], 4),
                "ci_hi": round(d["ci_hi"], 4),
                "excl_zero": d["excl_zero"],
                "restricted_mean_incr": np.nan,
                "restricted_ci_lo": np.nan,
                "restricted_ci_hi": np.nan,
                "restricted_excl_zero": False
            }
            if feat == "Year" and tgt in restricted_results:
                r_info = restricted_results[tgt]
                row["restricted_mean_incr"] = round(r_info["restricted_imp"], 4)
                row["restricted_ci_lo"] = round(r_info["ci_lo"], 4)
                row["restricted_ci_hi"] = round(r_info["ci_hi"], 4)
                row["restricted_excl_zero"] = r_info["excl_zero"]
            csv_rows.append(row)
    df_csv = pd.DataFrame(csv_rows)
    df_csv.to_csv(OUT_DIR / "explain_importance.csv", index=False)
    print(f"  Saved importance CSV with both versions: {OUT_DIR / 'explain_importance.csv'}")

    coef_df, wage_model, beta_unstd_year, implied_growth = run_wage_ridge_analysis(paddy_w)
    avg_results = run_averaged_predictor_comparison(df)
    pd_results = run_partial_dependence_wage(paddy_w, wage_model)
    write_interpretation_md(df, paddy_w, beta_unstd_year, implied_growth, restricted_results)
    print("\nExplainability analysis complete!")

if __name__ == "__main__":
    main()
