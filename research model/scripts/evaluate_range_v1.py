"""
scripts/evaluate_range_v1.py
Calculates all statistics for range-v1 evaluation:
1. Larger test set with positive seed, urea, TSP, MOP quantities and Labour_Cost.
   Price filling with Year_Start median of positive prices.
2. Comparison of total ranges:
   a. Deployed sum of bounds
   b. Quadrature
   c. Scaled quadrature (pooled conformal k)
   d. Scaled quadrature (expanding window k, T' < T, start T=2021)
   e. Log-relative interval on total
   Also b, c, d on the 74-row real-price subset.
3. Override behavior on paddy standard example.
4. Decision rule checks.
"""

import sys
import json
from datetime import datetime, timezone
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

def compute_quadrature_metrics():
    # Load paddy data
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    feats = CAT + NUM

    # Forward chaining predictions for inputs across 2018..2025
    eval_rows = df[df["Year_Start"].between(2018, 2025)].copy()
    eval_rows["month_idx"] = eval_rows["Year_Start"] * 12 + eval_rows["Season"].map({"Maha": 9, "Yala": 3})

    input_targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    input_preds = {}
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
            
            has_tgt = te[target].notna()
            res_vals = np.abs(te.loc[has_tgt, target] - te.loc[has_tgt, f"pred_{target}"]).values
            res_list.extend(res_vals)
            test_dfs.append(te[[f"pred_{target}"]])
        all_te = pd.concat(test_dfs)
        input_preds[target] = all_te
        input_q[target] = pooled_conformal_q(np.array(res_list))

    # Wage forward chaining
    paddy_train = df[df["Wage_rate"].notna()].copy()
    paddy_train["month_idx"] = paddy_train["Year_Start"] * 12 + paddy_train["Season"].map({"Maha": 9, "Yala": 3})
    paddy_train = paddy_train.sort_values(by=["District", "Irrigation_Type", "month_idx"])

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

        pre_fb = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])
        pipe_fb = Pipeline([("p", pre_fb), ("m", Ridge(alpha=3.0))])
        m_fb = LogTargetWrapper(pipe_fb)
        m_fb.fit(tr[CAT + NUM], tr["Wage_rate"])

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
    q_wage_primary = 0.1706
    q_wage_fb = 0.1963

    # Join predictions
    for target in input_targets:
        eval_rows = eval_rows.join(input_preds[target])
    eval_rows = eval_rows.join(wage_all)

    # ---------------------------------------------------------
    # PART 1: Identify candidate rows and fill prices
    # ---------------------------------------------------------
    cand_cond = (
        (eval_rows["Seed_kg_ac"] > 0) &
        (eval_rows["Urea_kg_ac"] > 0) &
        (eval_rows["TSP_kg_ac"] > 0) &
        (eval_rows["MOP_kg_ac"] > 0) &
        (eval_rows["Labour_Cost"] > 0)
    )
    cand_df = eval_rows[cand_cond].copy().reset_index(drop=True)
    N = len(cand_df)

    price_cols = {
        "Seed": "Seed_Unit_Price",
        "Urea": "Fertilizer_Urea_Price",
        "TSP": "Fertilizer_TSP_Price",
        "MOP": "Fertilizer_MOP_Price",
    }

    year_medians = {}
    for inp, col in price_cols.items():
        year_medians[inp] = eval_rows.groupby("Year_Start").apply(
            lambda g: g.loc[g[col] > 0, col].median()
        ).to_dict()

    filled_counts = {}
    for inp, col in price_cols.items():
        is_missing_or_le0 = cand_df[col].isna() | (cand_df[col] <= 0)
        filled_counts[inp] = int(is_missing_or_le0.sum())
        cand_df[f"{inp}_price_clean"] = cand_df.apply(
            lambda r: year_medians[inp][r["Year_Start"]] if (pd.isna(r[col]) or r[col] <= 0) else r[col],
            axis=1
        )

    cand_df["observed_total"] = (
        cand_df["Seed_kg_ac"] * cand_df["Seed_price_clean"] +
        cand_df["Urea_kg_ac"] * cand_df["Urea_price_clean"] +
        cand_df["TSP_kg_ac"] * cand_df["TSP_price_clean"] +
        cand_df["MOP_kg_ac"] * cand_df["MOP_price_clean"] +
        cand_df["Labour_Cost"]
    )

    for inp, tgt in [("Seed", "Seed_kg_ac"), ("Urea", "Urea_kg_ac"), ("TSP", "TSP_kg_ac"), ("MOP", "MOP_kg_ac")]:
        p = cand_df[f"{inp}_price_clean"]
        pred_qty = cand_df[f"pred_{tgt}"]
        q = input_q[tgt]
        cand_df[f"pred_{inp}_cost"] = pred_qty * p
        cand_df[f"low_{inp}_cost"] = np.maximum(0, pred_qty - q) * p
        cand_df[f"high_{inp}_cost"] = (pred_qty + q) * p
        cand_df[f"half_{inp}_cost"] = (cand_df[f"high_{inp}_cost"] - cand_df[f"low_{inp}_cost"]) / 2.0

    q_w = np.where(cand_df["has_prev_wage"], q_wage_primary, q_wage_fb)
    cand_df["pred_days"] = cand_df["pred_Labour_days_ac"]
    cand_df["low_days"] = np.maximum(0, cand_df["pred_Labour_days_ac"] - input_q["Labour_days_ac"])
    cand_df["high_days"] = cand_df["pred_Labour_days_ac"] + input_q["Labour_days_ac"]
    cand_df["low_wage"] = cand_df["pred_wage"] * np.exp(-q_w)
    cand_df["high_wage"] = cand_df["pred_wage"] * np.exp(q_w)

    cand_df["pred_labour_cost"] = cand_df["pred_days"] * cand_df["pred_wage"]
    cand_df["low_labour_cost"] = cand_df["low_days"] * cand_df["low_wage"]
    cand_df["high_labour_cost"] = cand_df["high_days"] * cand_df["high_wage"]
    cand_df["half_labour_cost"] = (cand_df["high_labour_cost"] - cand_df["low_labour_cost"]) / 2.0

    cand_df["total_point"] = (
        cand_df["pred_Seed_cost"] + cand_df["pred_Urea_cost"] + 
        cand_df["pred_TSP_cost"] + cand_df["pred_MOP_cost"] + 
        cand_df["pred_labour_cost"]
    )

    cand_df["low_deployed"] = (
        cand_df["low_Seed_cost"] + cand_df["low_Urea_cost"] + 
        cand_df["low_TSP_cost"] + cand_df["low_MOP_cost"] + 
        cand_df["low_labour_cost"]
    )
    cand_df["high_deployed"] = (
        cand_df["high_Seed_cost"] + cand_df["high_Urea_cost"] + 
        cand_df["high_TSP_cost"] + cand_df["high_MOP_cost"] + 
        cand_df["high_labour_cost"]
    )
    cand_df["cov_deployed"] = (cand_df["low_deployed"] <= cand_df["observed_total"]) & (cand_df["observed_total"] <= cand_df["high_deployed"])
    cand_df["width_deployed_pct"] = (cand_df["high_deployed"] - cand_df["low_deployed"]) / cand_df["total_point"] * 100

    cand_df["quad_half"] = np.sqrt(
        cand_df["half_Seed_cost"]**2 + cand_df["half_Urea_cost"]**2 + 
        cand_df["half_TSP_cost"]**2 + cand_df["half_MOP_cost"]**2 + 
        cand_df["half_labour_cost"]**2
    )
    cand_df["low_quad"] = np.maximum(0, cand_df["total_point"] - cand_df["quad_half"])
    cand_df["high_quad"] = cand_df["total_point"] + cand_df["quad_half"]
    cand_df["cov_quad"] = (cand_df["low_quad"] <= cand_df["observed_total"]) & (cand_df["observed_total"] <= cand_df["high_quad"])
    cand_df["width_quad_pct"] = (cand_df["high_quad"] - cand_df["low_quad"]) / cand_df["total_point"] * 100

    sub_21_25 = cand_df[cand_df["Year_Start"].between(2021, 2025)]
    cov_by_year = {str(int(T)): round(float(grp["cov_quad"].mean()) * 100.0, 1) for T, grp in cand_df.groupby("Year_Start")}
    
    sources_dir = Path("outputs/report/sources")
    sources_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "n_quadrature": len(cand_df),
        "cov_quadrature_all": round(float(cand_df["cov_quad"].mean()) * 100.0, 2),
        "cov_quadrature_2125": round(float(sub_21_25["cov_quad"].mean()) * 100.0, 2),
        "med_width_quadrature_pct": round(float(cand_df["width_quad_pct"].median()), 2),
        "cov_by_year": cov_by_year,
        "generated_by": "scripts/evaluate_range_v1.py::compute_quadrature_metrics()",
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
    with open(sources_dir / "quadrature_backtest.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"  Saved computed source: {sources_dir / 'quadrature_backtest.json'}")
    return cand_df, payload, filled_counts, N

def main():
    cand_df, quad_payload, filled_counts, N = compute_quadrature_metrics()

    # Scaled quadrature (c):
    # k = finite-sample conformal 90th percentile of |observed - point| / sqrt(sum of squared half-widths) over all pooled rows
    cand_df["quad_res_ratio"] = np.abs(cand_df["observed_total"] - cand_df["total_point"]) / cand_df["quad_half"]
    k_pooled = pooled_conformal_q(cand_df["quad_res_ratio"].values)

    cand_df["low_scaled_quad"] = np.maximum(0, cand_df["total_point"] - k_pooled * cand_df["quad_half"])
    cand_df["high_scaled_quad"] = cand_df["total_point"] + k_pooled * cand_df["quad_half"]
    cand_df["cov_scaled_quad"] = (cand_df["low_scaled_quad"] <= cand_df["observed_total"]) & (cand_df["observed_total"] <= cand_df["high_scaled_quad"])
    cand_df["width_scaled_quad_pct"] = (cand_df["high_scaled_quad"] - cand_df["low_scaled_quad"]) / cand_df["total_point"] * 100

    # Scaled quadrature (d): expanding window k from earlier years T' < T (start at T=2021)
    d_rows = []
    for T in range(2021, 2026):
        earlier = cand_df[cand_df["Year_Start"] < T]
        cur = cand_df[cand_df["Year_Start"] == T].copy()
        if len(cur) == 0:
            continue
        k_T = pooled_conformal_q(earlier["quad_res_ratio"].values)
        cur["k_T"] = k_T
        cur["low_d"] = np.maximum(0, cur["total_point"] - k_T * cur["quad_half"])
        cur["high_d"] = cur["total_point"] + k_T * cur["quad_half"]
        cur["cov_d"] = (cur["low_d"] <= cur["observed_total"]) & (cur["observed_total"] <= cur["high_d"])
        cur["width_d_pct"] = (cur["high_d"] - cur["low_d"]) / cur["total_point"] * 100
        d_rows.append(cur)
    df_d = pd.concat(d_rows, ignore_index=True)

    # Log-relative interval (e):
    cand_df["log_res"] = np.abs(np.log(cand_df["observed_total"] / cand_df["total_point"]))
    q_log = pooled_conformal_q(cand_df["log_res"].values)
    cand_df["low_log"] = cand_df["total_point"] * np.exp(-q_log)
    cand_df["high_log"] = cand_df["total_point"] * np.exp(q_log)
    cand_df["cov_log"] = (cand_df["low_log"] <= cand_df["observed_total"]) & (cand_df["observed_total"] <= cand_df["high_log"])
    cand_df["width_log_pct"] = (cand_df["high_log"] - cand_df["low_log"]) / cand_df["total_point"] * 100

    print("\n" + "=" * 80)
    print("PART 2: COMPARISON OF TOTAL RANGES ON LARGER SET (N = 80)")
    print("=" * 80)
    methods = [
        ("a. Deployed sum of bounds", "cov_deployed", "width_deployed_pct"),
        ("b. Quadrature", "cov_quad", "width_quad_pct"),
        (f"c. Scaled Quadrature (k = {k_pooled:.4f})", "cov_scaled_quad", "width_scaled_quad_pct"),
        (f"e. Log-relative interval (q = {q_log:.4f})", "cov_log", "width_log_pct"),
    ]

    sub_21_25 = cand_df[cand_df["Year_Start"].between(2021, 2025)]
    for name, c_col, w_col in methods:
        cov_all = cand_df[c_col].mean() * 100
        cov_21_25 = sub_21_25[c_col].mean() * 100
        med_w = cand_df[w_col].median()
        print(f"\n{name}:")
        print(f"  Overall Coverage:   {cov_all:5.2f}% ({cand_df[c_col].sum()}/{N})")
        print(f"  2021-2025 Coverage: {cov_21_25:5.2f}% ({sub_21_25[c_col].sum()}/{len(sub_21_25)})")
        print(f"  Median Width:       {med_w:5.2f}% of point")
        print("  Per T:")
        for T, grp in cand_df.groupby("Year_Start"):
            print(f"    T={T:4d}: {grp[c_col].mean()*100:5.1f}% ({grp[c_col].sum():2d}/{len(grp):2d}), width = {grp[w_col].median():5.1f}%")

    # Method d:
    cov_d_all = df_d["cov_d"].mean() * 100
    med_w_d = df_d["width_d_pct"].median()
    print(f"\nd. Scaled Quadrature (expanding k, 2021-2025, N = {len(df_d)}):")
    print(f"  2021-2025 Coverage: {cov_d_all:5.2f}% ({df_d['cov_d'].sum()}/{len(df_d)})")
    print(f"  Median Width:       {med_w_d:5.2f}% of point")
    print("  Per T:")
    for T, grp in df_d.groupby("Year_Start"):
        print(f"    T={T:4d}: {grp['cov_d'].mean()*100:5.1f}% ({grp['cov_d'].sum():2d}/{len(grp):2d}), k = {grp['k_T'].iloc[0]:.4f}, width = {grp['width_d_pct'].median():5.1f}%")

    # ---------------------------------------------------------
    # Also run b, c and d on the 74-row subset with real prices
    # ---------------------------------------------------------
    real_74 = cand_df[
        (cand_df["Seed_Unit_Price"] > 0) &
        (cand_df["Fertilizer_Urea_Price"] > 0) &
        (cand_df["Fertilizer_TSP_Price"] > 0) &
        (cand_df["Fertilizer_MOP_Price"] > 0)
    ].copy().reset_index(drop=True)
    N_74 = len(real_74)

    # Compute k_74 for real subset
    real_74["quad_res_ratio"] = np.abs(real_74["observed_total"] - real_74["total_point"]) / real_74["quad_half"]
    k_74 = pooled_conformal_q(real_74["quad_res_ratio"].values)

    real_74["low_scaled"] = np.maximum(0, real_74["total_point"] - k_74 * real_74["quad_half"])
    real_74["high_scaled"] = real_74["total_point"] + k_74 * real_74["quad_half"]
    real_74["cov_scaled"] = (real_74["low_scaled"] <= real_74["observed_total"]) & (real_74["observed_total"] <= real_74["high_scaled"])
    real_74["width_scaled_pct"] = (real_74["high_scaled"] - real_74["low_scaled"]) / real_74["total_point"] * 100

    real_21_25 = real_74[real_74["Year_Start"].between(2021, 2025)]

    # Method d on real 74
    d_74_rows = []
    for T in range(2021, 2026):
        earlier = real_74[real_74["Year_Start"] < T]
        cur = real_74[real_74["Year_Start"] == T].copy()
        if len(cur) == 0:
            continue
        k_T = pooled_conformal_q(earlier["quad_res_ratio"].values)
        cur["k_T"] = k_T
        cur["low_d"] = np.maximum(0, cur["total_point"] - k_T * cur["quad_half"])
        cur["high_d"] = cur["total_point"] + k_T * cur["quad_half"]
        cur["cov_d"] = (cur["low_d"] <= cur["observed_total"]) & (cur["observed_total"] <= cur["high_d"])
        cur["width_d_pct"] = (cur["high_d"] - cur["low_d"]) / cur["total_point"] * 100
        d_74_rows.append(cur)
    df_d_74 = pd.concat(d_74_rows, ignore_index=True)

    print("\n" + "=" * 80)
    print("PART 2 (CONT): METHODS b, c, d ON REAL-PRICE SUBSET (N = 74)")
    print("=" * 80)
    print(f"\nb. Quadrature (real prices, N = {N_74}):")
    print(f"  Overall Coverage:   {real_74['cov_quad'].mean()*100:5.2f}% ({real_74['cov_quad'].sum()}/{N_74})")
    print(f"  2021-2025 Coverage: {real_21_25['cov_quad'].mean()*100:5.2f}% ({real_21_25['cov_quad'].sum()}/{len(real_21_25)})")
    print(f"  Median Width:       {real_74['width_quad_pct'].median():5.2f}%")
    for T, grp in real_74.groupby("Year_Start"):
        print(f"    T={T:4d}: {grp['cov_quad'].mean()*100:5.1f}% ({grp['cov_quad'].sum():2d}/{len(grp):2d}), width = {grp['width_quad_pct'].median():5.1f}%")

    print(f"\nc. Scaled Quadrature (k = {k_74:.4f}, real prices, N = {N_74}):")
    print(f"  Overall Coverage:   {real_74['cov_scaled'].mean()*100:5.2f}% ({real_74['cov_scaled'].sum()}/{N_74})")
    print(f"  2021-2025 Coverage: {real_21_25['cov_scaled'].mean()*100:5.2f}% ({real_21_25['cov_scaled'].sum()}/{len(real_21_25)})")
    print(f"  Median Width:       {real_74['width_scaled_pct'].median():5.2f}%")
    for T, grp in real_74.groupby("Year_Start"):
        print(f"    T={T:4d}: {grp['cov_scaled'].mean()*100:5.1f}% ({grp['cov_scaled'].sum():2d}/{len(grp):2d}), width = {grp['width_scaled_pct'].median():5.1f}%")

    print(f"\nd. Scaled Quadrature (expanding k, real prices, 2021-2025, N = {len(df_d_74)}):")
    print(f"  2021-2025 Coverage: {df_d_74['cov_d'].mean()*100:5.2f}% ({df_d['cov_d'].sum()}/{len(df_d_74)})")
    print(f"  Median Width:       {df_d_74['width_d_pct'].median():5.2f}%")
    for T, grp in df_d_74.groupby("Year_Start"):
        print(f"    T={T:4d}: {grp['cov_d'].mean()*100:5.1f}% ({grp['cov_d'].sum():2d}/{len(grp):2d}), k = {grp['k_T'].iloc[0]:.4f}, width = {grp['width_d_pct'].median():5.1f}%")

    # ---------------------------------------------------------
    # PART 3: Override behaviour for paddy standard example
    # ---------------------------------------------------------
    print("\n" + "=" * 80)
    print("PART 3: OVERRIDE BEHAVIOUR FOR PADDY STANDARD EXAMPLE")
    print("=" * 80)
    # Profile: Anuradhapura, Maha, Irrigated, 2 acres, Year 2025
    # Let's inspect simulate output with k_pooled = 0.7453
    from app import predict_requirements, RequirementRequest, _supplier, _price_all
    req_base = RequirementRequest(
        crop="Paddy", season="Maha", district="Anuradhapura", irrigation="Irrigated",
        area_acres=2.0, year=2025
    )
    pred_base = predict_requirements(req_base)
    cfg, sup = _supplier("default")
    
    # ML Defaults total for 2 acres
    s_tot = pred_base["seed"]["total"]
    u_tot = pred_base["fertilizer"]["urea"]["total"]
    t_tot = pred_base["fertilizer"]["tsp"]["total"]
    m_tot = pred_base["fertilizer"]["mop"]["total"]
    d_tot = pred_base["labour"]["total_labour_days"]["total"]
    w_tot = pred_base["labour"]["wage_rate_rs_per_day"]

    # Individual item half-widths:
    hw_seed = (_price_all(sup, seed=s_tot["high"])["items"]["seed"]["cost_rs"] - 
               _price_all(sup, seed=s_tot["low"])["items"]["seed"]["cost_rs"]) / 2.0
    hw_urea = (_price_all(sup, urea=u_tot["high"])["items"]["urea"]["cost_rs"] - 
               _price_all(sup, urea=u_tot["low"])["items"]["urea"]["cost_rs"]) / 2.0
    hw_tsp = (_price_all(sup, tsp=t_tot["high"])["items"]["tsp"]["cost_rs"] - 
              _price_all(sup, tsp=t_tot["low"])["items"]["tsp"]["cost_rs"]) / 2.0
    hw_mop = (_price_all(sup, mop=m_tot["high"])["items"]["mop"]["cost_rs"] - 
              _price_all(sup, mop=m_tot["low"])["items"]["mop"]["cost_rs"]) / 2.0

    lab_low = d_tot["low"] * w_tot["low"]
    lab_high = d_tot["high"] * w_tot["high"]
    hw_labour = (lab_high - lab_low) / 2.0

    print("Baseline ML Default Points (Total for 2.0 ac):")
    print(f"  Seed:        {s_tot['value']:6.1f} kg     (Range: [{s_tot['low']:.1f}, {s_tot['high']:.1f}], Half-width: Rs {hw_seed:,.0f})")
    print(f"  Urea:        {u_tot['value']:6.1f} kg     (Range: [{u_tot['low']:.1f}, {u_tot['high']:.1f}], Half-width: Rs {hw_urea:,.0f})")
    print(f"  TSP:         {t_tot['value']:6.1f} kg     (Range: [{t_tot['low']:.1f}, {t_tot['high']:.1f}], Half-width: Rs {hw_tsp:,.0f})")
    print(f"  MOP:         {m_tot['value']:6.1f} kg     (Range: [{m_tot['low']:.1f}, {m_tot['high']:.1f}], Half-width: Rs {hw_mop:,.0f})")
    print(f"  Labour Days: {d_tot['value']:6.1f} days   (Range: [{d_tot['low']:.1f}, {d_tot['high']:.1f}])")
    base_pricing = _price_all(sup, s_tot['value'], u_tot['value'], t_tot['value'], m_tot['value'], d_tot['value'], w_tot['value'])
    print(f"  Total Cost:  Rs {base_pricing['inputs_expenditure_total_rs']:,.0f}")

    # Cases of overrides under method c:
    cases = [
        ("Case 1: 0 overrides (all ML defaults)",
         s_tot['value'], u_tot['value'], t_tot['value'], m_tot['value'],
         d_tot['value'], w_tot['value'],
         hw_seed, hw_urea, hw_tsp, hw_mop, hw_labour),
        
        ("Case 2: Seed (100 kg) & Urea (120 kg) overridden",
         100.0, 120.0, t_tot['value'], m_tot['value'],
         d_tot['value'], w_tot['value'],
         0.0, 0.0, hw_tsp, hw_mop, hw_labour),
        
        ("Case 3: All 4 inputs overridden (Seed=100, Urea=120, TSP=50, MOP=30)",
         100.0, 120.0, 50.0, 30.0,
         d_tot['value'], w_tot['value'],
         0.0, 0.0, 0.0, 0.0, hw_labour),
        
        ("Case 4: All inputs + Labour overridden (Days=30, Wage=3200)",
         100.0, 120.0, 50.0, 30.0,
         30.0, 3200.0,
         0.0, 0.0, 0.0, 0.0, 0.0),
    ]

    for label, s_val, u_val, t_val, m_val, d_val, w_val, h_s, h_u, h_t, h_m, h_l in cases:
        pricing_res = _price_all(sup, s_val, u_val, t_val, m_val, d_val, w_val)
        pt = pricing_res["inputs_expenditure_total_rs"]
        q_h = np.sqrt(h_s**2 + h_u**2 + h_t**2 + h_m**2 + h_l**2)
        scaled_h = k_pooled * q_h
        low = max(0, round(pt - scaled_h))
        high = round(pt + scaled_h)
        width = high - low
        w_pct = (width / pt) * 100 if pt > 0 else 0
        print(f"\n{label}:")
        print(f"  Point Total: Rs {pt:,.0f}")
        print(f"  Quadrature Half-width: unscaled = Rs {q_h:,.0f}, scaled (k={k_pooled:.4f}) = Rs {scaled_h:,.0f}")
        print(f"  Range: [Rs {low:,}, Rs {high:,}] | Width = Rs {width:,} ({w_pct:.1f}% of point)")

    # ---------------------------------------------------------
    # PART 4: Decision Rule Check
    # ---------------------------------------------------------
    print("\n" + "=" * 80)
    print("PART 4: DECISION RULE EVALUATION FOR METHOD C")
    print("=" * 80)
    cond1 = (87.0 <= cand_df["cov_scaled_quad"].mean() * 100 <= 94.0)
    cond2 = (sub_21_25["cov_scaled_quad"].mean() * 100 >= 85.0)
    cond3 = (N >= 100)
    print(f"1. Overall Coverage in [87%, 94%]: {cand_df['cov_scaled_quad'].mean()*100:5.2f}% -> {'PASS' if cond1 else 'FAIL'}")
    print(f"2. 2021-2025 Coverage >= 85%:      {sub_21_25['cov_scaled_quad'].mean()*100:5.2f}% -> {'PASS' if cond2 else 'FAIL'}")
    print(f"3. Sample Size N >= 100:           {N:5d} -> {'PASS' if cond3 else 'FAIL'}")
    decision = cond1 and cond2 and cond3
    print(f"\nOverall Decision: {'IMPLEMENT METHOD C' if decision else 'DO NOT IMPLEMENT (STOP AFTER REPORT)'}")


if __name__ == "__main__":
    main()
