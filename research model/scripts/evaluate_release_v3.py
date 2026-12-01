"""
evaluate_release_v3.py
Computes all numbers needed for Release v3 report:
1. Paddy inputs forward chaining (T in 2018..2025) on v3:
   - Row-weighted MAE: new averaged predictor, median, old model
   - New q (finite-sample conformal quantile from pooled forward residuals)
   - Empirical coverage overall, for T in 2021..2025, and per T
2. Paddy wage forward chaining (T in 2018..2025) on v3:
   - Primary prev-wage model vs fallback baseline
   - q_rel (90th percentile of |log(y / y_hat)|)
   - Coverage per T, coverage for 2023..2025, median width in Rs at T=2025
3. Labour budget range under forward chaining:
   - Coverage of observed Labour_Cost inside [days_low * wage_low, days_high * wage_high]
   - Overall and for 2023..2025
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

from train_requirements import load, CAT, NUM, pooled_conformal_q
from model_utils import LogTargetWrapper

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

def evaluate_paddy_inputs():
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    feats = CAT + NUM
    targets = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac"]
    
    print("=" * 90)
    print("REPORT 2: PADDY INPUTS FORWARD CHAINING (T in 2018..2025 on v3)")
    print("=" * 90)
    
    results = {}
    for target in targets:
        valid_df = df[df[target].notna()].copy().reset_index(drop=True)
        all_test_rows = []
        per_T_list = []
        
        for T in range(2018, 2026):
            train_df = valid_df[valid_df["Year_Start"] < T]
            test_df = valid_df[valid_df["Year_Start"] == T].copy()
            if len(test_df) == 0:
                continue
                
            model = MODEL_CONSTRUCTORS[target]()
            model.fit(train_df[feats], train_df[target])
            pred_m = model.predict(test_df[feats])
            pred_med = predict_median_hierarchy(train_df, test_df, target)
            pred_avg = 0.5 * (pred_m + pred_med)
            
            test_df["pred_m"] = pred_m
            test_df["pred_med"] = pred_med
            test_df["pred_avg"] = pred_avg
            test_df["res_m"] = np.abs(test_df[target] - pred_m)
            test_df["res_med"] = np.abs(test_df[target] - pred_med)
            test_df["res_avg"] = np.abs(test_df[target] - pred_avg)
            all_test_rows.append(test_df)
            
            per_T_list.append({
                "T": T,
                "n": len(test_df),
                "mae_model": mean_absolute_error(test_df[target], pred_m),
                "mae_med": mean_absolute_error(test_df[target], pred_med),
                "mae_avg": mean_absolute_error(test_df[target], pred_avg),
            })
            
        full_test = pd.concat(all_test_rows, ignore_index=True)
        N = len(full_test)
        
        # Row-weighted MAEs
        rw_mae_avg = float(full_test["res_avg"].mean())
        rw_mae_med = float(full_test["res_med"].mean())
        rw_mae_m = float(full_test["res_m"].mean())
        
        # Conformal q from pooled forward absolute residuals of averaged predictor
        abs_res_avg = full_test["res_avg"].values
        q = pooled_conformal_q(abs_res_avg)
        
        # Coverage
        full_test["covered"] = abs_res_avg <= q
        cov_overall = float(full_test["covered"].mean())
        
        # Coverage for 2021-2025
        t21_25 = full_test[full_test["Year_Start"].between(2021, 2025)]
        cov_21_25 = float(t21_25["covered"].mean()) if len(t21_25) > 0 else 0.0
        
        # Coverage per T
        cov_per_T = {}
        for T, grp in full_test.groupby("Year_Start"):
            cov_per_T[int(T)] = (float(grp["covered"].mean()), len(grp))
            
        results[target] = {
            "N": N,
            "rw_mae_avg": rw_mae_avg,
            "rw_mae_med": rw_mae_med,
            "rw_mae_m": rw_mae_m,
            "skill_vs_med": 1.0 - (rw_mae_avg / rw_mae_med),
            "q": q,
            "cov_overall": cov_overall,
            "cov_21_25": cov_21_25,
            "cov_per_T": cov_per_T,
            "full_test": full_test,
            "per_T_df": pd.DataFrame(per_T_list),
        }
        
        print(f"\nTarget: {target:15s} | N={N:3d}")
        print(f"  Row-weighted MAE: Averaged={rw_mae_avg:7.3f} | Median={rw_mae_med:7.3f} | Old Model={rw_mae_m:7.3f}")
        print(f"  Skill vs Median:  {results[target]['skill_vs_med']*100:+6.2f}%")
        print(f"  Conformal q (90%): {q:7.3f}")
        print(f"  Coverage Overall: {cov_overall*100:5.2f}% ({full_test['covered'].sum()}/{N})")
        print(f"  Coverage 2021-2025: {cov_21_25*100:5.2f}% ({t21_25['covered'].sum()}/{len(t21_25)})")
        print("  Coverage per T:")
        for T in sorted(cov_per_T.keys()):
            c, cnt = cov_per_T[T]
            print(f"    T={T}: {c*100:5.1f}% (n={cnt})")
            
    return results

def evaluate_paddy_wage():
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    paddy = df[df["Wage_rate"].notna()].copy()
    paddy["month_idx"] = paddy["Year_Start"] * 12 + paddy["Season"].map({"Maha": 9, "Yala": 3})
    paddy = paddy.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)
    
    # Compute strict prev_wage
    prev_wages, months_since = [], []
    for i, r in paddy.iterrows():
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
    paddy["log_prev_wage"] = np.log(paddy["prev_wage"])
    paddy["months_since"] = months_since
    
    print("\n" + "=" * 90)
    print("REPORT 3: PADDY WAGE FORWARD CHAINING (T in 2018..2025 on v3)")
    print("=" * 90)
    
    # 1. Primary prev-wage model (common rows where prev_wage is valid)
    d_prev = paddy[paddy["prev_wage"].notna()].copy().reset_index(drop=True)
    
    # Evaluate primary model
    test_rows_prev = []
    for T in range(2018, 2026):
        tr = d_prev[d_prev["Year_Start"] < T]
        te = d_prev[d_prev["Year_Start"] == T].copy()
        if len(te) == 0: continue
        
        pre = ColumnTransformer([
            ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
            ("n", StandardScaler(), NUM + ["log_prev_wage"])
        ])
        pipe = Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])
        m = LogTargetWrapper(pipe)
        m.fit(tr[CAT + NUM + ["log_prev_wage"]], tr["Wage_rate"])
        te["pred_primary"] = m.predict(te[CAT + NUM + ["log_prev_wage"]])
        test_rows_prev.append(te)
        
    full_prev = pd.concat(test_rows_prev, ignore_index=True)
    full_prev["log_res"] = np.abs(np.log(full_prev["Wage_rate"] / full_prev["pred_primary"]))
    
    # Quantiles
    q_rel_90_prev = float(np.percentile(full_prev["log_res"], 90))
    q_rel_conf_prev = pooled_conformal_q(full_prev["log_res"].values)
    
    print(f"Primary prev-wage model (N={len(full_prev)}):")
    print(f"  q_rel 90th percentile = {q_rel_90_prev:.4f} (exp(+q)={np.exp(q_rel_90_prev):.4f}x)")
    print(f"  q_rel conformal (n+1) = {q_rel_conf_prev:.4f} (exp(+q)={np.exp(q_rel_conf_prev):.4f}x)")
    
    # Evaluate fallback model on full paddy data
    test_rows_fb = []
    for T in range(2018, 2026):
        tr = paddy[paddy["Year_Start"] < T]
        te = paddy[paddy["Year_Start"] == T].copy()
        if len(te) == 0: continue
        
        pre = ColumnTransformer([
            ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
            ("n", StandardScaler(), NUM)
        ])
        pipe = Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])
        m = LogTargetWrapper(pipe)
        m.fit(tr[CAT + NUM], tr["Wage_rate"])
        te["pred_fb"] = m.predict(te[CAT + NUM])
        test_rows_fb.append(te)
        
    full_fb = pd.concat(test_rows_fb, ignore_index=True)
    full_fb["log_res"] = np.abs(np.log(full_fb["Wage_rate"] / full_fb["pred_fb"]))
    
    q_rel_90_fb = float(np.percentile(full_fb["log_res"], 90))
    q_rel_conf_fb = pooled_conformal_q(full_fb["log_res"].values)
    
    print(f"\nFallback baseline model (N={len(full_fb)}):")
    print(f"  q_rel 90th percentile = {q_rel_90_fb:.4f} (exp(+q)={np.exp(q_rel_90_fb):.4f}x)")
    print(f"  q_rel conformal (n+1) = {q_rel_conf_fb:.4f} (exp(+q)={np.exp(q_rel_conf_fb):.4f}x)")
    
    # Coverage using 90th percentile q_rel
    for name, df_eval, q_use in [("Prev-Wage Model", full_prev, q_rel_90_prev),
                                 ("Fallback Model", full_fb, q_rel_90_fb)]:
        df_eval["covered"] = df_eval["log_res"] <= q_use
        cov_all = float(df_eval["covered"].mean())
        t23_25 = df_eval[df_eval["Year_Start"].between(2023, 2025)]
        cov_23_25 = float(t23_25["covered"].mean())
        
        pred_col = "pred_primary" if "pred_primary" in df_eval.columns else "pred_fb"
        t25 = df_eval[df_eval["Year_Start"] == 2025]
        widths_t25 = t25[pred_col] * (np.exp(q_use) - np.exp(-q_use))
        med_width_25 = float(widths_t25.median())
        
        print(f"\nCoverage & Width: {name}")
        print(f"  Overall Coverage:    {cov_all*100:5.2f}% ({df_eval['covered'].sum()}/{len(df_eval)})")
        print(f"  2023-2025 Coverage:  {cov_23_25*100:5.2f}% ({t23_25['covered'].sum()}/{len(t23_25)})")
        print(f"  Median width at T=2025: Rs. {med_width_25:.2f} (n={len(t25)}, med pred={t25[pred_col].median():.1f})")
        print("  Per-T Coverage:")
        for T, grp in df_eval.groupby("Year_Start"):
            print(f"    T={T}: {grp['covered'].mean()*100:5.1f}% ({grp['covered'].sum()}/{len(grp)})")
            
    return {
        "full_prev": full_prev,
        "full_fb": full_fb,
        "q_rel_prev": q_rel_90_prev,
        "q_rel_fb": q_rel_90_fb,
        "paddy_full": paddy,
    }

def evaluate_labour_budget_range(input_results, wage_results):
    import json
    from datetime import datetime, timezone
    print("\n" + "=" * 90)
    print("REPORT 4: LABOUR BUDGET RANGE UNDER FORWARD CHAINING")
    print("=" * 90)
    
    lab_test = input_results["Labour_days_ac"]["full_test"]
    q_days = input_results["Labour_days_ac"]["q"]
    
    # Merge labour days predictions with wage predictions
    # We can match on (District, Season, Irrigation_Type, Year_Start)
    full_prev = wage_results["full_prev"].set_index(["District", "Season", "Irrigation_Type", "Year_Start"])
    full_fb = wage_results["full_fb"].set_index(["District", "Season", "Irrigation_Type", "Year_Start"])
    q_wage_prev = wage_results["q_rel_prev"]
    q_wage_fb = wage_results["q_rel_fb"]
    
    records = []
    widths_pct = []
    for _, r in lab_test.iterrows():
        key = (r["District"], r["Season"], r["Irrigation_Type"], r["Year_Start"])
        obs_days = r["Labour_days_ac"]
        pred_days = r["pred_avg"]
        d_low = max(0.0, pred_days - q_days)
        d_high = pred_days + q_days
        
        # Determine which wage model is active
        if key in full_prev.index:
            w_row = full_prev.loc[key]
            if isinstance(w_row, pd.DataFrame): w_row = w_row.iloc[0]
            pred_wage = w_row["pred_primary"]
            q_w = q_wage_prev
            model_used = "prev_wage"
            obs_wage = w_row["Wage_rate"]
        elif key in full_fb.index:
            w_row = full_fb.loc[key]
            if isinstance(w_row, pd.DataFrame): w_row = w_row.iloc[0]
            pred_wage = w_row["pred_fb"]
            q_w = q_wage_fb
            model_used = "fallback"
            obs_wage = w_row["Wage_rate"]
        else:
            continue
            
        w_low = pred_wage * np.exp(-q_w)
        w_high = pred_wage * np.exp(q_w)
        
        budget_low = d_low * w_low
        budget_high = d_high * w_high
        pt = pred_days * pred_wage
        
        widths_pct.append((budget_high - budget_low) / pt * 100.0)
        
        # Observed labour cost
        obs_cost = r["Labour_Cost"] if pd.notna(r.get("Labour_Cost")) else (obs_days * obs_wage)
        
        inside = (budget_low <= obs_cost <= budget_high)
        records.append({
            "District": r["District"],
            "Season": r["Season"],
            "Irrigation_Type": r["Irrigation_Type"],
            "Year_Start": r["Year_Start"],
            "obs_cost": obs_cost,
            "budget_low": budget_low,
            "budget_high": budget_high,
            "inside": inside,
            "model_used": model_used
        })
        
    df_budget = pd.DataFrame(records)
    cov_all = float(df_budget["inside"].mean())
    df_21_25 = df_budget[df_budget["Year_Start"].between(2021, 2025)]
    cov_21_25 = float(df_21_25["inside"].mean())
    df_23_25 = df_budget[df_budget["Year_Start"].between(2023, 2025)]
    cov_23_25 = float(df_23_25["inside"].mean())
    med_width_pct = float(np.median(widths_pct))
    
    cov_by_year = {str(int(T)): round(float(grp["inside"].mean()) * 100.0, 1) for T, grp in df_budget.groupby("Year_Start")}
    
    print(f"Total evaluated rows: N={len(df_budget)}")
    print(f"Overall Coverage:   {cov_all*100:5.2f}% ({df_budget['inside'].sum()}/{len(df_budget)})")
    print(f"2021-2025 Coverage: {cov_21_25*100:5.2f}% ({df_21_25['inside'].sum()}/{len(df_21_25)})")
    print(f"2023-2025 Coverage: {cov_23_25*100:5.2f}% ({df_23_25['inside'].sum()}/{len(df_23_25)})")
    print(f"Median Width:       {med_width_pct:5.2f}% of point")
    print("\nPer-T Labour Budget Coverage:")
    for T, grp in df_budget.groupby("Year_Start"):
        print(f"  T={T}: {grp['inside'].mean()*100:5.1f}% ({grp['inside'].sum()}/{len(grp)})")
        
    out_dir = Path("outputs/report/sources")
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "n_labour_budget": len(df_budget),
        "cov_labour_budget_all": round(cov_all * 100.0, 2),
        "cov_labour_budget_2125": round(cov_21_25 * 100.0, 2),
        "cov_labour_budget_2325": round(cov_23_25 * 100.0, 2),
        "med_width_labour_budget_pct": round(med_width_pct, 2),
        "cov_by_year": cov_by_year,
        "generated_by": "scripts/evaluate_release_v3.py::evaluate_labour_budget_range()",
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
    with open(out_dir / "labour_budget_metrics.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"  Saved computed source: {out_dir / 'labour_budget_metrics.json'}")
    return payload

if __name__ == "__main__":
    inp_res = evaluate_paddy_inputs()
    wage_res = evaluate_paddy_wage()
    evaluate_labour_budget_range(inp_res, wage_res)
