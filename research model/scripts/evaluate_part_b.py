"""
scripts/evaluate_part_b.py
Implements Part B evaluation:
7. Total input expenditure coverage under forward chaining (T in 2018..2025)
8. Alternative total ranges: (a) quadrature, (b) pooled relative, (c) expanding relative (start at 2021)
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

from train_requirements import load, CAT, NUM, pooled_conformal_q
from model_utils import LogTargetWrapper

def make_rf():
    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT),
        ("n", "passthrough", NUM)
    ])
    return Pipeline([("p", pre), ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=42, n_jobs=-1))])

def make_ridge():
    pre = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("n", StandardScaler(), NUM)
    ])
    return Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])

MODEL_CONSTRUCTORS = {
    "Seed_kg_ac": make_rf,
    "Urea_kg_ac": make_rf,
    "TSP_kg_ac": make_ridge,
    "MOP_kg_ac": make_ridge,
    "Labour_days_ac": make_rf,
}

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

def main():
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    feats = CAT + NUM

    # 1. Forward chaining predictions for all input targets across 2018..2025
    eval_rows = df[df["Year_Start"].between(2018, 2025)].copy()
    eval_rows["month_idx"] = eval_rows["Year_Start"] * 12 + eval_rows["Season"].map({"Maha": 9, "Yala": 3})

    input_targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    input_preds = {}  # target -> DataFrame with index matching df
    input_q = {}

    for target in input_targets:
        valid_df = df[df[target].notna()].copy()
        test_dfs = []
        res_list = []
        for T in range(2018, 2026):
            tr = valid_df[valid_df["Year_Start"] < T]
            te = eval_rows[eval_rows["Year_Start"] == T].copy()
            if len(te) == 0:
                continue
            model = MODEL_CONSTRUCTORS[target]()
            model.fit(tr[feats], tr[target])
            p_m = model.predict(te[feats])
            p_med = predict_median_hierarchy(tr, te, target)
            te[f"pred_{target}"] = 0.5 * (p_m + p_med)
            
            # Record residuals where observed target is present
            has_tgt = te[target].notna()
            res_vals = np.abs(te.loc[has_tgt, target] - te.loc[has_tgt, f"pred_{target}"]).values
            res_list.extend(res_vals)

            test_dfs.append(te[[f"pred_{target}"]])
        all_te = pd.concat(test_dfs)
        input_preds[target] = all_te
        input_q[target] = pooled_conformal_q(np.array(res_list))

    # 2. Wage forward chaining
    # Training data requires Wage_rate notna
    paddy_train = df[df["Wage_rate"].notna()].copy()
    paddy_train["month_idx"] = paddy_train["Year_Start"] * 12 + paddy_train["Season"].map({"Maha": 9, "Yala": 3})
    paddy_train = paddy_train.sort_values(by=["District", "Irrigation_Type", "month_idx"])

    # We evaluate predictions for ALL rows in 2018..2025
    eval_rows = df[df["Year_Start"].between(2018, 2025)].copy()
    eval_rows["month_idx"] = eval_rows["Year_Start"] * 12 + eval_rows["Season"].map({"Maha": 9, "Yala": 3})

    # Strict prev_wage from earlier training data
    prev_wages = []
    for i, r in eval_rows.iterrows():
        earlier = paddy_train[(paddy_train["District"] == r["District"]) & 
                              (paddy_train["Irrigation_Type"] == r["Irrigation_Type"]) & 
                              (paddy_train["Year_Start"] < r["Year_Start"])]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_wages.append(earlier.loc[best_idx, "Wage_rate"])
        else:
            prev_wages.append(np.nan)
    eval_rows["prev_wage"] = prev_wages
    eval_rows["log_prev_wage"] = np.log(eval_rows["prev_wage"])

    wage_test_dfs = []
    for T in range(2018, 2026):
        tr = paddy_train[paddy_train["Year_Start"] < T].copy()
        te = eval_rows[eval_rows["Year_Start"] == T].copy()
        if len(te) == 0:
            continue
        
        # Primary model trained on tr with prev_wage
        # Compute prev_wage for tr
        tr_prev_wages = []
        for i, r in tr.iterrows():
            earlier = tr[(tr["District"] == r["District"]) & 
                         (tr["Irrigation_Type"] == r["Irrigation_Type"]) & 
                         (tr["Year_Start"] < r["Year_Start"])]
            if len(earlier) > 0:
                best_idx = earlier["month_idx"].idxmax()
                tr_prev_wages.append(earlier.loc[best_idx, "Wage_rate"])
            else:
                tr_prev_wages.append(np.nan)
        tr["prev_wage"] = tr_prev_wages
        tr["log_prev_wage"] = np.log(tr["prev_wage"])

        tr_prev = tr[tr["prev_wage"].notna()]
        pre_p = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM + ["log_prev_wage"])])
        pipe_p = Pipeline([("p", pre_p), ("m", Ridge(alpha=3.0))])
        m_primary = LogTargetWrapper(pipe_p)
        m_primary.fit(tr_prev[CAT + NUM + ["log_prev_wage"]], tr_prev["Wage_rate"])

        # Fallback model trained on tr without prev_wage
        pre_fb = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])
        pipe_fb = Pipeline([("p", pre_fb), ("m", Ridge(alpha=3.0))])
        m_fb = LogTargetWrapper(pipe_fb)
        m_fb.fit(tr[CAT + NUM], tr["Wage_rate"])

        # Predict te
        has_p = te["prev_wage"].notna().values
        p_wage = np.zeros(len(te))
        if has_p.any():
            p_wage[has_p] = m_primary.predict(te.loc[has_p, CAT + NUM + ["log_prev_wage"]])
        if (~has_p).any():
            p_wage[~has_p] = m_fb.predict(te.loc[~has_p, CAT + NUM])

        te["pred_wage"] = p_wage
        te["has_prev_wage"] = has_p
        wage_test_dfs.append(te[["pred_wage", "has_prev_wage"]])

    wage_all = pd.concat(wage_test_dfs)
    
    # Wage quantiles from deployed paddy_meta.json or forward residuals:
    # deployed q_rel = 0.1706 for prev_wage, 0.1963 for fallback
    q_wage_primary = 0.1706
    q_wage_fb = 0.1963

    # 3. Join predictions into main df
    eval_df = df[df["Year_Start"].between(2018, 2025)].copy()
    for target in input_targets:
        eval_df = eval_df.join(input_preds[target])
    eval_df = eval_df.join(wage_all)

    # 4. Filter strictly according to instructions:
    # "for rows with seed, urea, TSP and MOP quantities and prices (exclude rows with zero or negative prices) and Labour_Cost"
    cond = (
        (eval_df["Seed_kg_ac"] > 0) &
        (eval_df["Urea_kg_ac"] > 0) &
        (eval_df["TSP_kg_ac"] > 0) &
        (eval_df["MOP_kg_ac"] > 0) &
        (eval_df["Seed_Unit_Price"] > 0) &
        (eval_df["Fertilizer_Urea_Price"] > 0) &
        (eval_df["Fertilizer_TSP_Price"] > 0) &
        (eval_df["Fertilizer_MOP_Price"] > 0) &
        (eval_df["Labour_Cost"] > 0)
    )

    sub = eval_df[cond].copy().reset_index(drop=True)
    N = len(sub)
    print(f"Total evaluated rows: N = {N}")

    # Observed expenditure
    sub["obs_seed_cost"] = sub["Seed_kg_ac"] * sub["Seed_Unit_Price"]
    sub["obs_urea_cost"] = sub["Urea_kg_ac"] * sub["Fertilizer_Urea_Price"]
    sub["obs_tsp_cost"] = sub["TSP_kg_ac"] * sub["Fertilizer_TSP_Price"]
    sub["obs_mop_cost"] = sub["MOP_kg_ac"] * sub["Fertilizer_MOP_Price"]
    sub["observed_total"] = (
        sub["obs_seed_cost"] + sub["obs_urea_cost"] + 
        sub["obs_tsp_cost"] + sub["obs_mop_cost"] + 
        sub["Labour_Cost"]
    )

    # Predicted components and ranges as app.py
    # Seed
    sub["pred_seed_cost"] = sub["pred_Seed_kg_ac"] * sub["Seed_Unit_Price"]
    sub["low_seed_cost"] = np.maximum(0, sub["pred_Seed_kg_ac"] - input_q["Seed_kg_ac"]) * sub["Seed_Unit_Price"]
    sub["high_seed_cost"] = (sub["pred_Seed_kg_ac"] + input_q["Seed_kg_ac"]) * sub["Seed_Unit_Price"]

    # Urea
    sub["pred_urea_cost"] = sub["pred_Urea_kg_ac"] * sub["Fertilizer_Urea_Price"]
    sub["low_urea_cost"] = np.maximum(0, sub["pred_Urea_kg_ac"] - input_q["Urea_kg_ac"]) * sub["Fertilizer_Urea_Price"]
    sub["high_urea_cost"] = (sub["pred_Urea_kg_ac"] + input_q["Urea_kg_ac"]) * sub["Fertilizer_Urea_Price"]

    # TSP
    sub["pred_tsp_cost"] = sub["pred_TSP_kg_ac"] * sub["Fertilizer_TSP_Price"]
    sub["low_tsp_cost"] = np.maximum(0, sub["pred_TSP_kg_ac"] - input_q["TSP_kg_ac"]) * sub["Fertilizer_TSP_Price"]
    sub["high_tsp_cost"] = (sub["pred_TSP_kg_ac"] + input_q["TSP_kg_ac"]) * sub["Fertilizer_TSP_Price"]

    # MOP
    sub["pred_mop_cost"] = sub["pred_MOP_kg_ac"] * sub["Fertilizer_MOP_Price"]
    sub["low_mop_cost"] = np.maximum(0, sub["pred_MOP_kg_ac"] - input_q["MOP_kg_ac"]) * sub["Fertilizer_MOP_Price"]
    sub["high_mop_cost"] = (sub["pred_MOP_kg_ac"] + input_q["MOP_kg_ac"]) * sub["Fertilizer_MOP_Price"]

    # Labour: days x wage
    sub["pred_days"] = sub["pred_Labour_days_ac"]
    sub["low_days"] = np.maximum(0, sub["pred_Labour_days_ac"] - input_q["Labour_days_ac"])
    sub["high_days"] = sub["pred_Labour_days_ac"] + input_q["Labour_days_ac"]

    q_w = np.where(sub["has_prev_wage"], q_wage_primary, q_wage_fb)
    sub["low_wage"] = sub["pred_wage"] * np.exp(-q_w)
    sub["high_wage"] = sub["pred_wage"] * np.exp(q_w)

    sub["pred_labour_cost"] = sub["pred_days"] * sub["pred_wage"]
    sub["low_labour_cost"] = sub["low_days"] * sub["low_wage"]
    sub["high_labour_cost"] = sub["high_days"] * sub["high_wage"]

    # Total Point and Deployed Range (Sum of Bounds)
    sub["total_point"] = (
        sub["pred_seed_cost"] + sub["pred_urea_cost"] + 
        sub["pred_tsp_cost"] + sub["pred_mop_cost"] + 
        sub["pred_labour_cost"]
    )
    sub["total_low_deployed"] = (
        sub["low_seed_cost"] + sub["low_urea_cost"] + 
        sub["low_tsp_cost"] + sub["low_mop_cost"] + 
        sub["low_labour_cost"]
    )
    sub["total_high_deployed"] = (
        sub["high_seed_cost"] + sub["high_urea_cost"] + 
        sub["high_tsp_cost"] + sub["high_mop_cost"] + 
        sub["high_labour_cost"]
    )

    sub["covered_deployed"] = (sub["total_low_deployed"] <= sub["observed_total"]) & (sub["observed_total"] <= sub["total_high_deployed"])
    sub["width_deployed"] = sub["total_high_deployed"] - sub["total_low_deployed"]
    sub["rel_width_deployed_pct"] = (sub["width_deployed"] / sub["total_point"]) * 100

    print("\n" + "=" * 80)
    print("PART B - 7: TOTAL INPUT EXPENDITURE COVERAGE (DEPLOYED SUM-OF-BOUNDS)")
    print("=" * 80)
    cov_all = sub["covered_deployed"].mean()
    sub_21_25 = sub[sub["Year_Start"].between(2021, 2025)]
    cov_21_25 = sub_21_25["covered_deployed"].mean()
    med_width_pct = sub["rel_width_deployed_pct"].median()

    print(f"N: {N}")
    print(f"Overall Coverage: {cov_all * 100:.2f}% ({sub['covered_deployed'].sum()}/{N})")
    print(f"2021-2025 Coverage: {cov_21_25 * 100:.2f}% ({sub_21_25['covered_deployed'].sum()}/{len(sub_21_25)})")
    print(f"Median Range Width (% of point): {med_width_pct:.2f}%")
    print("\nCoverage per T:")
    for T, grp in sub.groupby("Year_Start"):
        c = grp["covered_deployed"].mean()
        w = grp["rel_width_deployed_pct"].median()
        print(f"  T={T:4d}: {c*100:5.1f}% ({grp['covered_deployed'].sum():2d}/{len(grp):2d}), median width = {w:5.1f}%")

    print("\n" + "=" * 80)
    print("PART B - 8: ALTERNATIVE TOTAL RANGES")
    print("=" * 80)

    # (a) Quadrature: point +/- sqrt(sum of squared item half-widths)
    # Item half widths
    h_seed = (sub["high_seed_cost"] - sub["low_seed_cost"]) / 2.0
    h_urea = (sub["high_urea_cost"] - sub["low_urea_cost"]) / 2.0
    h_tsp = (sub["high_tsp_cost"] - sub["low_tsp_cost"]) / 2.0
    h_mop = (sub["high_mop_cost"] - sub["low_mop_cost"]) / 2.0
    h_lab = (sub["high_labour_cost"] - sub["low_labour_cost"]) / 2.0

    quad_half = np.sqrt(h_seed**2 + h_urea**2 + h_tsp**2 + h_mop**2 + h_lab**2)
    sub["total_low_quad"] = np.maximum(0, sub["total_point"] - quad_half)
    sub["total_high_quad"] = sub["total_point"] + quad_half
    sub["covered_quad"] = (sub["total_low_quad"] <= sub["observed_total"]) & (sub["observed_total"] <= sub["total_high_quad"])
    sub["width_quad"] = sub["total_high_quad"] - sub["total_low_quad"]
    sub["rel_width_quad_pct"] = (sub["width_quad"] / sub["total_point"]) * 100

    cov_quad_all = sub["covered_quad"].mean()
    cov_quad_21_25 = sub[sub["Year_Start"].between(2021, 2025)]["covered_quad"].mean()
    med_width_quad_pct = sub["rel_width_quad_pct"].median()

    print(f"\n(a) Quadrature Range:")
    print(f"  Overall Coverage: {cov_quad_all * 100:.2f}% ({sub['covered_quad'].sum()}/{N})")
    print(f"  2021-2025 Coverage: {cov_quad_21_25 * 100:.2f}% ({sub[sub['Year_Start'].between(2021, 2025)]['covered_quad'].sum()}/{len(sub_21_25)})")
    print(f"  Median Range Width (% of point): {med_width_quad_pct:.2f}%")
    for T, grp in sub.groupby("Year_Start"):
        print(f"    T={T:4d}: {grp['covered_quad'].mean()*100:5.1f}% ({grp['covered_quad'].sum():2d}/{len(grp):2d}), median width = {grp['rel_width_quad_pct'].median():5.1f}%")

    # (b) Relative interval on total: q from pooled forward residuals
    # Let's test both log-ratio and proportional |y - y_hat| / y_hat
    sub["log_res_total"] = np.abs(np.log(sub["observed_total"] / sub["total_point"]))
    sub["pct_res_total"] = np.abs(sub["observed_total"] - sub["total_point"]) / sub["total_point"]

    nan_cols = sub.isna().sum()
    print("Columns with NaNs in sub:")
    print(nan_cols[nan_cols > 0])

    q_rel_log = pooled_conformal_q(sub["log_res_total"].values)
    sub["total_low_rel_log"] = sub["total_point"] * np.exp(-q_rel_log)
    sub["total_high_rel_log"] = sub["total_point"] * np.exp(q_rel_log)
    sub["covered_rel_log"] = (sub["total_low_rel_log"] <= sub["observed_total"]) & (sub["observed_total"] <= sub["total_high_rel_log"])
    sub["width_rel_log"] = sub["total_high_rel_log"] - sub["total_low_rel_log"]
    sub["rel_width_rel_log_pct"] = (sub["width_rel_log"] / sub["total_point"]) * 100

    q_rel_pct = pooled_conformal_q(sub["pct_res_total"].values)
    sub["total_low_rel_pct"] = np.maximum(0, sub["total_point"] * (1 - q_rel_pct))
    sub["total_high_rel_pct"] = sub["total_point"] * (1 + q_rel_pct)
    sub["covered_rel_pct"] = (sub["total_low_rel_pct"] <= sub["observed_total"]) & (sub["observed_total"] <= sub["total_high_rel_pct"])
    sub["width_rel_pct"] = sub["total_high_rel_pct"] - sub["total_low_rel_pct"]
    sub["rel_width_rel_pct_pct"] = (sub["width_rel_pct"] / sub["total_point"]) * 100

    print(f"\n(b) Relative interval on total (pooled forward residuals):")
    print(f"  Log-scale relative interval (q = {q_rel_log:.4f}, exp(+q) = {np.exp(q_rel_log):.4f}x):")
    print(f"    Overall Coverage: {sub['covered_rel_log'].mean() * 100:.2f}% ({sub['covered_rel_log'].sum()}/{N})")
    print(f"    2021-2025 Coverage: {sub[sub['Year_Start'].between(2021, 2025)]['covered_rel_log'].mean() * 100:.2f}%")
    print(f"    Median Range Width (% of point): {sub['rel_width_rel_log_pct'].median():.2f}%")
    print(f"  Proportional relative interval (1 +/- q, q = {q_rel_pct:.4f}):")
    print(f"    Overall Coverage: {sub['covered_rel_pct'].mean() * 100:.2f}% ({sub['covered_rel_pct'].sum()}/{N})")
    print(f"    2021-2025 Coverage: {sub[sub['Year_Start'].between(2021, 2025)]['covered_rel_pct'].mean() * 100:.2f}%")
    print(f"    Median Range Width (% of point): {sub['rel_width_rel_pct_pct'].median():.2f}%")

    # (c) Relative interval calibrated only on earlier years T' < T (start at T=2021)
    # Evaluated on rows where Year_Start in 2021..2025
    c_records_log = []
    c_records_pct = []
    for T in range(2021, 2026):
        earlier = sub[sub["Year_Start"] < T]
        cur = sub[sub["Year_Start"] == T].copy()
        if len(cur) == 0:
            continue
        
        q_earlier_log = pooled_conformal_q(earlier["log_res_total"].values)
        q_earlier_pct = pooled_conformal_q(earlier["pct_res_total"].values)
        
        cur["q_calib_log"] = q_earlier_log
        cur["low_log"] = cur["total_point"] * np.exp(-q_earlier_log)
        cur["high_log"] = cur["total_point"] * np.exp(q_earlier_log)
        cur["covered_log"] = (cur["low_log"] <= cur["observed_total"]) & (cur["observed_total"] <= cur["high_log"])
        cur["width_log_pct"] = ((cur["high_log"] - cur["low_log"]) / cur["total_point"]) * 100
        c_records_log.append(cur)

        cur_pct = cur.copy()
        cur_pct["q_calib_pct"] = q_earlier_pct
        cur_pct["low_pct"] = np.maximum(0, cur_pct["total_point"] * (1 - q_earlier_pct))
        cur_pct["high_pct"] = cur_pct["total_point"] * (1 + q_earlier_pct)
        cur_pct["covered_pct"] = (cur_pct["low_pct"] <= cur_pct["observed_total"]) & (cur_pct["observed_total"] <= cur_pct["high_pct"])
        cur_pct["width_pct_pct"] = ((cur_pct["high_pct"] - cur_pct["low_pct"]) / cur_pct["total_point"]) * 100
        c_records_pct.append(cur_pct)

    df_c_log = pd.concat(c_records_log, ignore_index=True)
    df_c_pct = pd.concat(c_records_pct, ignore_index=True)

    print(f"\n(c) Relative interval calibrated strictly on earlier years T' < T (2021..2025, N={len(df_c_log)}):")
    print(f"  Log-scale relative interval (expanding window):")
    print(f"    Coverage (2021-2025): {df_c_log['covered_log'].mean() * 100:.2f}% ({df_c_log['covered_log'].sum()}/{len(df_c_log)})")
    print(f"    Median Range Width (% of point): {df_c_log['width_log_pct'].median():.2f}%")
    for T, grp in df_c_log.groupby("Year_Start"):
        print(f"      T={T:4d}: {grp['covered_log'].mean()*100:5.1f}% ({grp['covered_log'].sum():2d}/{len(grp):2d}), q={grp['q_calib_log'].iloc[0]:.4f}, median width={grp['width_log_pct'].median():5.1f}%")

    print(f"  Proportional relative interval (1 +/- q, expanding window):")
    print(f"    Coverage (2021-2025): {df_c_pct['covered_pct'].mean() * 100:.2f}% ({df_c_pct['covered_pct'].sum()}/{len(df_c_pct)})")
    print(f"    Median Range Width (% of point): {df_c_pct['width_pct_pct'].median():.2f}%")
    for T, grp in df_c_pct.groupby("Year_Start"):
        print(f"      T={T:4d}: {grp['covered_pct'].mean()*100:5.1f}% ({grp['covered_pct'].sum():2d}/{len(grp):2d}), q={grp['q_calib_pct'].iloc[0]:.4f}, median width={grp['width_pct_pct'].median():5.1f}%")

if __name__ == "__main__":
    main()
