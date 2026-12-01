"""
scripts/reproduce_method_b.py
Reproduces method b on the 80-row test set through the deployed app code path.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import numpy as np
import math

from train_requirements import load, CAT, NUM, pooled_conformal_q
from model_utils import LogTargetWrapper
from app import compute_expenditure_range, _price_all

def main():
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    fc = df[df["Year_Start"].between(2018, 2025)].copy()

    # Forward chaining predictions for all paddy rows across 2018..2025
    from sklearn.linear_model import Ridge
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from scripts.evaluate_range_v1 import MODEL_CONSTRUCTORS, predict_median_hierarchy

    feats = CAT + NUM
    input_targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    input_preds = {}
    input_q = {}
    for target in input_targets:
        valid_df = df[df[target].notna()].copy()
        test_dfs, res_list = [], []
        for T in range(2018, 2026):
            tr = valid_df[valid_df["Year_Start"] < T]
            te = fc[fc["Year_Start"] == T].copy()
            if len(te) == 0: continue
            model = MODEL_CONSTRUCTORS[target]()
            model.fit(tr[feats], tr[target])
            p_m = model.predict(te[feats])
            p_med = predict_median_hierarchy(tr, te, target)
            te[f"pred_{target}"] = 0.5 * (p_m + p_med)
            has_tgt = te[target].notna()
            res_list.extend(np.abs(te.loc[has_tgt, target] - te.loc[has_tgt, f"pred_{target}"]).values)
            test_dfs.append(te[[f"pred_{target}"]])
        input_preds[target] = pd.concat(test_dfs)
        input_q[target] = pooled_conformal_q(np.array(res_list))

    # Wage forward chaining
    paddy_train = df[df["Wage_rate"].notna()].copy()
    paddy_train["month_idx"] = paddy_train["Year_Start"] * 12 + paddy_train["Season"].map({"Maha": 9, "Yala": 3})
    paddy_train = paddy_train.sort_values(by=["District", "Irrigation_Type", "month_idx"])

    fc["month_idx"] = fc["Year_Start"] * 12 + fc["Season"].map({"Maha": 9, "Yala": 3})
    prev_wages = []
    for i, r in fc.iterrows():
        earlier = paddy_train[(paddy_train["District"] == r["District"]) & 
                              (paddy_train["Irrigation_Type"] == r["Irrigation_Type"]) & 
                              (paddy_train["Year_Start"] < r["Year_Start"])]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_wages.append(earlier.loc[best_idx, "Wage_rate"])
        else:
            prev_wages.append(np.nan)
    fc["prev_wage"] = prev_wages
    fc["log_prev_wage"] = np.log(fc["prev_wage"])

    wage_test_dfs = []
    for T in range(2018, 2026):
        tr = paddy_train[paddy_train["Year_Start"] < T].copy()
        te = fc[fc["Year_Start"] == T].copy()
        if len(te) == 0: continue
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
    for target in input_targets:
        fc[f"pred_{target}"] = input_preds[target][f"pred_{target}"]
    fc["pred_wage"] = wage_all["pred_wage"]
    fc["has_prev_wage"] = wage_all["has_prev_wage"]

    # Filter to 80-row candidate set
    cand_cond = (
        (fc["Seed_kg_ac"] > 0) &
        (fc["Urea_kg_ac"] > 0) &
        (fc["TSP_kg_ac"] > 0) &
        (fc["MOP_kg_ac"] > 0) &
        (fc["Labour_Cost"] > 0)
    )
    cand = fc[cand_cond].copy().reset_index(drop=True)
    N = len(cand)

    # Impute prices with that Year_Start's median of positive prices
    price_cols = {
        "Seed": "Seed_Unit_Price",
        "Urea": "Fertilizer_Urea_Price",
        "TSP": "Fertilizer_TSP_Price",
        "MOP": "Fertilizer_MOP_Price"
    }
    year_meds = {
        inp: fc.groupby("Year_Start").apply(lambda g: g.loc[g[col] > 0, col].median()).to_dict()
        for inp, col in price_cols.items()
    }
    for inp, col in price_cols.items():
        cand[f"{inp}_p"] = cand.apply(
            lambda r: year_meds[inp][r["Year_Start"]] if (pd.isna(r[col]) or r[col] <= 0) else r[col],
            axis=1
        )

    cand["obs_total"] = (
        cand["Seed_kg_ac"] * cand["Seed_p"] +
        cand["Urea_kg_ac"] * cand["Urea_p"] +
        cand["TSP_kg_ac"] * cand["TSP_p"] +
        cand["MOP_kg_ac"] * cand["MOP_p"] +
        cand["Labour_Cost"]
    )

    q_wage_primary = 0.1706
    q_wage_fb = 0.1963

    covered_list = []
    width_list = []
    methods_list = []

    for i, r in cand.iterrows():
        # Cost point
        seed_cost_pt = r["pred_Seed_kg_ac"] * r["Seed_p"]
        urea_cost_pt = r["pred_Urea_kg_ac"] * r["Urea_p"]
        tsp_cost_pt = r["pred_TSP_kg_ac"] * r["TSP_p"]
        mop_cost_pt = r["pred_MOP_kg_ac"] * r["MOP_p"]
        lab_cost_pt = r["pred_Labour_days_ac"] * r["pred_wage"]
        pt = seed_cost_pt + urea_cost_pt + tsp_cost_pt + mop_cost_pt + lab_cost_pt

        # Cost bounds per item
        seed_low = max(0.0, r["pred_Seed_kg_ac"] - input_q["Seed_kg_ac"]) * r["Seed_p"]
        seed_high = (r["pred_Seed_kg_ac"] + input_q["Seed_kg_ac"]) * r["Seed_p"]

        urea_low = max(0.0, r["pred_Urea_kg_ac"] - input_q["Urea_kg_ac"]) * r["Urea_p"]
        urea_high = (r["pred_Urea_kg_ac"] + input_q["Urea_kg_ac"]) * r["Urea_p"]

        tsp_low = max(0.0, r["pred_TSP_kg_ac"] - input_q["TSP_kg_ac"]) * r["TSP_p"]
        tsp_high = (r["pred_TSP_kg_ac"] + input_q["TSP_kg_ac"]) * r["TSP_p"]

        mop_low = max(0.0, r["pred_MOP_kg_ac"] - input_q["MOP_kg_ac"]) * r["MOP_p"]
        mop_high = (r["pred_MOP_kg_ac"] + input_q["MOP_kg_ac"]) * r["MOP_p"]

        q_w = q_wage_primary if r["has_prev_wage"] else q_wage_fb
        days_low = max(0.0, r["pred_Labour_days_ac"] - input_q["Labour_days_ac"])
        days_high = r["pred_Labour_days_ac"] + input_q["Labour_days_ac"]
        wage_low = r["pred_wage"] * np.exp(-q_w)
        wage_high = r["pred_wage"] * np.exp(q_w)
        lab_low = days_low * wage_low
        lab_high = days_high * wage_high

        # Format pricing_lo and pricing_hi exactly as returned by bound_pricing in app.py
        pricing_lo = {
            "items": {
                "seed": {"cost_rs": seed_low},
                "urea": {"cost_rs": urea_low},
                "tsp": {"cost_rs": tsp_low},
                "mop": {"cost_rs": mop_low},
            },
            "labour": {"cost_rs": lab_low},
            "inputs_expenditure_total_rs": seed_low + urea_low + tsp_low + mop_low + lab_low,
        }
        pricing_hi = {
            "items": {
                "seed": {"cost_rs": seed_high},
                "urea": {"cost_rs": urea_high},
                "tsp": {"cost_rs": tsp_high},
                "mop": {"cost_rs": mop_high},
            },
            "labour": {"cost_rs": lab_high},
            "inputs_expenditure_total_rs": seed_high + urea_high + tsp_high + mop_high + lab_high,
        }

        # Call deployed app function
        rng_dict, range_method = compute_expenditure_range("paddy", pricing_lo, pricing_hi, pt)
        lo, hi = rng_dict["low"], rng_dict["high"]

        covered = (lo <= r["obs_total"] <= hi)
        covered_list.append(covered)
        width_list.append((hi - lo) / pt * 100)
        methods_list.append(range_method)

    cand["covered_app_quad"] = covered_list
    cand["width_app_quad"] = width_list

    cov_overall = cand["covered_app_quad"].mean() * 100
    sub_21_25 = cand[cand["Year_Start"].between(2021, 2025)]
    cov_21_25 = sub_21_25["covered_app_quad"].mean() * 100
    med_width = cand["width_app_quad"].median()

    print("=" * 80)
    print("REPRODUCTION OF METHOD B THROUGH THE DEPLOYED APP CODE PATH (N = 80)")
    print("=" * 80)
    print(f"Overall Coverage:   {cov_overall:5.2f}% ({cand['covered_app_quad'].sum()}/{N})")
    print(f"2021-2025 Coverage: {cov_21_25:5.2f}% ({sub_21_25['covered_app_quad'].sum()}/{len(sub_21_25)})")
    print(f"Median Width:       {med_width:5.2f}% of point")
    print(f"Range method:       {set(methods_list)}")
    print("\nCoverage per T:")
    for T, grp in cand.groupby("Year_Start"):
        print(f"  T={T:4d}: {grp['covered_app_quad'].mean()*100:5.1f}% ({grp['covered_app_quad'].sum():2d}/{len(grp):2d}), width = {grp['width_app_quad'].median():5.1f}%")

if __name__ == "__main__":
    main()

