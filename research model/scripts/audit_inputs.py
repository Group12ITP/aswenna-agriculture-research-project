"""
Data audit for physical input targets in paddy (coc_model_ready_v2.csv):
1. Farthest rows from district-season-irrigation median in MAD units for:
   Seed_kg_ac, Urea_kg_ac, TSP_kg_ac, MOP_kg_ac
2. Seed_kg_ac rows for Year_Start 2024 next to 2023 and 2025.
3. Unit price consistency checks vs neighbours' median.
4. TASK 1:
   a. Per Year_Start: Seed_Quantity present with Seed_Unit missing vs Seed_Unit = 'kg'.
      Print min, median, max of Seed_Quantity and Seed_Unit_Price.
   b. List rows where Seed_Unit_Price is negative or < 100, and where Urea, TSP, MOP
      quantities are all equal or all >= 90.
   c. Candidate v3 dataset generator and outputs/v3_change_log.csv.
   d. Seed_kg_ac forward chaining rerun on v2 vs candidate v3.
"""

import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error

from train_requirements import load, CAT, NUM

def audit_seed_by_year(csv_path="data/coc_model_ready_v2.csv"):
    df = pd.read_csv(csv_path)
    paddy = df[df["Crop"] == "Paddy"].copy()
    paddy["unit_norm"] = paddy["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
    
    rows = []
    for yr in sorted(paddy["Year_Start"].unique()):
        sub_yr = paddy[paddy["Year_Start"] == yr]
        
        # Group 1: Seed_Quantity present but Seed_Unit missing
        g_miss = sub_yr[sub_yr["Seed_Quantity"].notna() & sub_yr["Seed_Unit"].isna()]
        n_miss = len(g_miss)
        q_miss_min = g_miss["Seed_Quantity"].min() if n_miss > 0 else np.nan
        q_miss_med = g_miss["Seed_Quantity"].median() if n_miss > 0 else np.nan
        q_miss_max = g_miss["Seed_Quantity"].max() if n_miss > 0 else np.nan
        p_miss_min = g_miss["Seed_Unit_Price"].min() if n_miss > 0 else np.nan
        p_miss_med = g_miss["Seed_Unit_Price"].median() if n_miss > 0 else np.nan
        p_miss_max = g_miss["Seed_Unit_Price"].max() if n_miss > 0 else np.nan
        
        # Group 2: Seed_Unit == 'kg'
        g_kg = sub_yr[sub_yr["unit_norm"] == "kg"]
        n_kg = len(g_kg)
        q_kg_min = g_kg["Seed_Quantity"].min() if n_kg > 0 else np.nan
        q_kg_med = g_kg["Seed_Quantity"].median() if n_kg > 0 else np.nan
        q_kg_max = g_kg["Seed_Quantity"].max() if n_kg > 0 else np.nan
        p_kg_min = g_kg["Seed_Unit_Price"].min() if n_kg > 0 else np.nan
        p_kg_med = g_kg["Seed_Unit_Price"].median() if n_kg > 0 else np.nan
        p_kg_max = g_kg["Seed_Unit_Price"].max() if n_kg > 0 else np.nan
        
        rows.append({
            "Year_Start": yr,
            "Missing_Unit_N": n_miss,
            "Missing_Qty_Min": q_miss_min,
            "Missing_Qty_Med": q_miss_med,
            "Missing_Qty_Max": q_miss_max,
            "Missing_Price_Min": p_miss_min,
            "Missing_Price_Med": p_miss_med,
            "Missing_Price_Max": p_miss_max,
            "Kg_Unit_N": n_kg,
            "Kg_Qty_Min": q_kg_min,
            "Kg_Qty_Med": q_kg_med,
            "Kg_Qty_Max": q_kg_max,
            "Kg_Price_Min": p_kg_min,
            "Kg_Price_Med": p_kg_med,
            "Kg_Price_Max": p_kg_max,
        })
    return pd.DataFrame(rows)

def audit_seed_price_and_fert_patterns(csv_path="data/coc_model_ready_v2.csv"):
    df = pd.read_csv(csv_path)
    paddy = df[df["Crop"] == "Paddy"].copy()
    
    # 1. Negative or below 100 Seed_Unit_Price
    low_seed_price = paddy[(paddy["Seed_Unit_Price"] < 100) & paddy["Seed_Unit_Price"].notna()].copy()
    
    # 2. Fertilizer quantities all equal or all >= 90
    u = paddy["Fertilizer_Urea_Qty"]
    t = paddy["Fertilizer_TSP_Qty"]
    m = paddy["Fertilizer_MOP_Qty"]
    
    all_equal = (u.notna() & t.notna() & m.notna()) & (u == t) & (t == m)
    all_ge90 = (u >= 90) & (t >= 90) & (m >= 90)
    fert_pattern = paddy[all_equal | all_ge90].copy()
    
    return low_seed_price, fert_pattern

def generate_v3_candidate_dataset():
    v2 = pd.read_csv("data/coc_model_ready_v2.csv")
    unit_v2 = v2["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
    seed_kg_v2 = v2["Seed_Quantity"].where(unit_v2.eq("kg") & v2["Seed_Quantity"].between(1, 300))
    
    v3 = v2.copy()
    v3["Seed_kg_ac"] = seed_kg_v2.copy()
    
    change_log = []
    
    # Rule (i): blank Seed_Unit treated as kg only when Seed_Unit_Price in [100, 400] and Seed_Quantity in [20, 120]
    blank_mask = v3["Seed_Unit"].isna() | v3["Seed_Unit"].astype(str).str.strip().eq("")
    rule1_mask = blank_mask & v3["Seed_Unit_Price"].between(100, 400) & v3["Seed_Quantity"].between(20, 120)
    
    for idx in v3[rule1_mask].index:
        r = v3.loc[idx]
        v3.loc[idx, "Seed_Unit"] = "kg"
        v3.loc[idx, "Seed_kg_ac"] = r["Seed_Quantity"]
        change_log.append({
            "Row_Index": idx,
            "Crop": r["Crop"],
            "District": r["District"],
            "Season": r["Season"],
            "Irrigation_Type": r["Irrigation_Type"],
            "Year_Start": r["Year_Start"],
            "Rule": "Rule (i): Blank Seed_Unit treated as kg (price 100-400, qty 20-120)",
            "Seed_Quantity": r["Seed_Quantity"],
            "Seed_Unit_Price": r["Seed_Unit_Price"],
            "Seed_Unit_old": r["Seed_Unit"],
            "Seed_Unit_new": "kg",
            "Seed_kg_ac_old": r["Seed_kg_ac"],
            "Seed_kg_ac_new": r["Seed_Quantity"],
        })
        
    # Rule (ii): Seed_kg_ac set to NaN where Seed_Unit_Price negative or below 100
    rule2_price_mask = (v3["Seed_Unit_Price"] < 100)
    for idx in v3[rule2_price_mask].index:
        r = v3.loc[idx]
        old_val = r["Seed_kg_ac"]
        v3.loc[idx, "Seed_kg_ac"] = np.nan
        if pd.notna(old_val):
            change_log.append({
                "Row_Index": idx,
                "Crop": r["Crop"],
                "District": r["District"],
                "Season": r["Season"],
                "Irrigation_Type": r["Irrigation_Type"],
                "Year_Start": r["Year_Start"],
                "Rule": "Rule (ii): Seed_kg_ac set to NaN (Seed_Unit_Price negative or below 100)",
                "Seed_Quantity": r["Seed_Quantity"],
                "Seed_Unit_Price": r["Seed_Unit_Price"],
                "Seed_Unit_old": r["Seed_Unit"],
                "Seed_Unit_new": r["Seed_Unit"],
                "Seed_kg_ac_old": old_val,
                "Seed_kg_ac_new": np.nan,
            })
            
    df_log = pd.DataFrame(change_log)
    os.makedirs("outputs", exist_ok=True)
    df_log.to_csv("outputs/v3_change_log.csv", index=False)
    
    with open("data/coc_model_ready_v3_candidate.csv", "w", encoding="utf-8") as f:
        f.write(v3.to_csv(index=False))
        
    return len(v3[rule1_mask]), len(v3[rule2_price_mask]), len(df_log)

def generate_v3b_candidate_dataset():
    v2 = pd.read_csv("data/coc_model_ready_v2.csv")
    v3b = v2.copy()
    
    paddy = v2[v2["Crop"] == "Paddy"].copy()
    paddy["unit_norm"] = paddy["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
    med_paddy = paddy[paddy["unit_norm"] == "kg"].groupby("Year_Start")["Seed_Unit_Price"].median()
    
    change_log = []
    
    # Rule (i): blank Seed_Unit with Seed_Quantity in [20, 120] and Seed_Unit_Price in [0.5*med, 2*med] of that year
    rule1_mask = []
    for idx, r in v3b.iterrows():
        if r["Crop"] != "Paddy":
            rule1_mask.append(False)
            continue
        yr = r["Year_Start"]
        med = med_paddy.get(yr, np.nan)
        blank_unit = pd.isna(r["Seed_Unit"]) or str(r["Seed_Unit"]).strip() == ""
        q = r["Seed_Quantity"]
        p = r["Seed_Unit_Price"]
        if blank_unit and pd.notna(q) and pd.notna(p) and 20 <= q <= 120 and (0.5 * med <= p <= 2.0 * med):
            rule1_mask.append(True)
            v3b.loc[idx, "Seed_Unit"] = "kg"
            change_log.append({
                "Row_Index": idx,
                "District": r["District"],
                "Season": r["Season"],
                "Irrigation_Type": r["Irrigation_Type"],
                "Year_Start": yr,
                "Rule": "Rule (i): Blank Seed_Unit treated as kg",
                "Column_Changed": "Seed_Unit",
                "Old_Value": r["Seed_Unit"],
                "New_Value": "kg",
            })
        else:
            rule1_mask.append(False)
            
    # Rule (ii): Seed_kg_ac set to NaN where Seed_Unit_Price is negative or below 0.5x that year's median
    for idx, r in v3b.iterrows():
        if r["Crop"] != "Paddy":
            continue
        yr = r["Year_Start"]
        med = med_paddy.get(yr, np.nan)
        p = r["Seed_Unit_Price"]
        if pd.notna(p) and (p < 0 or p < 0.5 * med):
            curr_unit = str(r["Seed_Unit"]).lower().strip().rstrip("./")
            if curr_unit == "kg":
                v3b.loc[idx, "Seed_Unit"] = np.nan
                change_log.append({
                    "Row_Index": idx,
                    "District": r["District"],
                    "Season": r["Season"],
                    "Irrigation_Type": r["Irrigation_Type"],
                    "Year_Start": yr,
                    "Rule": "Rule (ii): Seed_kg_ac set to NaN (price < 0.5x median or negative)",
                    "Column_Changed": "Seed_Unit",
                    "Old_Value": r["Seed_Unit"],
                    "New_Value": np.nan,
                })
                
    # Rule (iii): Urea, TSP, MOP quantities set to NaN where all 3 are equal or all 3 >= 90
    fert_cols = [
        "Fertilizer_Urea_Qty", "Fertilizer_Basal_Urea_Qty", "Fertilizer_Top_Urea_Qty",
        "Fertilizer_TSP_Qty", "Fertilizer_Basal_TSP_Qty",
        "Fertilizer_MOP_Qty", "Fertilizer_Basal_MOP_Qty", "Fertilizer_Top_MOP_Qty"
    ]
    for idx, r in v3b.iterrows():
        if r["Crop"] != "Paddy":
            continue
        yr = r["Year_Start"]
        u, t, m = r["Fertilizer_Urea_Qty"], r["Fertilizer_TSP_Qty"], r["Fertilizer_MOP_Qty"]
        if pd.notna(u) and pd.notna(t) and pd.notna(m):
            if (u == t == m) or (u >= 90 and t >= 90 and m >= 90):
                for fc in fert_cols:
                    v3b.loc[idx, fc] = np.nan
                change_log.append({
                    "Row_Index": idx,
                    "District": r["District"],
                    "Season": r["Season"],
                    "Irrigation_Type": r["Irrigation_Type"],
                    "Year_Start": yr,
                    "Rule": "Rule (iii): Urea, TSP, MOP quantities set to NaN (all equal or >= 90)",
                    "Column_Changed": "Fertilizer Quantities (Urea, TSP, MOP)",
                    "Old_Value": f"Urea={u}, TSP={t}, MOP={m}",
                    "New_Value": "NaN",
                })
                
    v3b.to_csv("data/coc_model_ready_v3b_candidate.csv", index=False)
    df_log_b = pd.DataFrame(change_log)
    df_log_b.to_csv("outputs/v3b_change_log.csv", index=False)
    return len(df_log_b)

def make_rf():
    pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT), ("n", "passthrough", NUM)])
    return Pipeline([("p", pre), ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=42, n_jobs=-1))])

def predict_baseline_a(train_df, test_df, target):
    preds = []
    g_median = train_df[target].median()
    for _, r in test_df.iterrows():
        sub = train_df[(train_df["District"] == r["District"]) & 
                       (train_df["Season"] == r["Season"]) & 
                       (train_df["Irrigation_Type"] == r["Irrigation_Type"])]
        if len(sub) > 0 and sub[target].notna().sum() > 0:
            val = sub[target].median()
        else:
            sub2 = train_df[(train_df["District"] == r["District"]) & (train_df["Season"] == r["Season"])]
            if len(sub2) > 0 and sub2[target].notna().sum() > 0:
                val = sub2[target].median()
            else:
                sub3 = train_df[train_df["District"] == r["District"]]
                if len(sub3) > 0 and sub3[target].notna().sum() > 0:
                    val = sub3[target].median()
                else:
                    val = g_median
        preds.append(val)
    return np.array(preds)

def eval_seed_fc(csv_path):
    df = load(csv_path, scope="paddy", exclude_aggregates=True)
    target = "Seed_kg_ac"
    valid_df = df[df[target].notna()].copy().reset_index(drop=True)
    feats = CAT + NUM
    
    per_T = []
    all_y = []
    all_m = []
    all_a = []
    
    for T in range(2018, 2026):
        train_df = valid_df[valid_df["Year_Start"] < T]
        test_df = valid_df[valid_df["Year_Start"] == T]
        if len(test_df) == 0:
            continue
            
        if len(train_df) == 0 or train_df[target].notna().sum() == 0:
            per_T.append({
                "T": T,
                "n": len(test_df),
                "mae_model": np.nan,
                "mae_median": np.nan,
                "status": "Skipped (0 training rows)"
            })
            continue
            
        model = make_rf()
        model.fit(train_df[feats], train_df[target])
        pred_m = model.predict(test_df[feats])
        pred_a = predict_baseline_a(train_df, test_df, target)
        
        y_true = test_df[target].values
        all_y.extend(y_true)
        all_m.extend(pred_m)
        all_a.extend(pred_a)
        
        per_T.append({
            "T": T,
            "n": len(test_df),
            "mae_model": mean_absolute_error(y_true, pred_m),
            "mae_median": mean_absolute_error(y_true, pred_a),
            "status": "OK"
        })
        
    df_per_T = pd.DataFrame(per_T)
    N = len(all_y)
    rw_m = mean_absolute_error(all_y, all_m) if N > 0 else np.nan
    rw_a = mean_absolute_error(all_y, all_a) if N > 0 else np.nan
    return N, rw_m, rw_a, df_per_T

if __name__ == "__main__":
    print("=" * 80)
    print("1a. SEED DATA AUDIT PER YEAR_START (PADDY)")
    print("=" * 80)
    audit_yr = audit_seed_by_year()
    print(audit_yr.to_string(index=False))
    
    print("\n" + "=" * 80)
    print("1b. ROWS WHERE SEED_UNIT_PRICE < 100 OR FERTILIZER ALL EQUAL / ALL >= 90")
    print("=" * 80)
    low_price, fert_pat = audit_seed_price_and_fert_patterns()
    print(f"\nSeed_Unit_Price < 100 (Total {len(low_price)} rows):")
    cols_s = ["District", "Season", "Irrigation_Type", "Year_Start", "Seed_Quantity", "Seed_Unit", "Seed_Unit_Price"]
    print(low_price[cols_s].to_string())
    
    print(f"\nFertilizer Quantities All Equal or All >= 90 (Total {len(fert_pat)} rows):")
    cols_f = ["District", "Season", "Irrigation_Type", "Year_Start", "Fertilizer_Urea_Qty", "Fertilizer_TSP_Qty", "Fertilizer_MOP_Qty"]
    print(fert_pat[cols_f].to_string())
    
    print("\n" + "=" * 80)
    print("1c. GENERATING CANDIDATE V3 AND CHANGE LOG")
    print("=" * 80)
    r1_n, r2_p_n, log_n = generate_v3_candidate_dataset()
    print(f"Rule (i) changed: {r1_n} rows.")
    print(f"Rule (ii) price matched: {r2_p_n} rows.")
    print(f"Total rows logged in outputs/v3_change_log.csv: {log_n} rows.")
    
    print("\n" + "=" * 80)
    print("1d. FORWARD CHAINING RERUN ON V2 vs CANDIDATE V3")
    print("=" * 80)
    n_v2, rw_m_v2, rw_a_v2, df_v2 = eval_seed_fc("data/coc_model_ready_v2.csv")
    n_v3, rw_m_v3, rw_a_v3, df_v3 = eval_seed_fc("data/coc_model_ready_v3_candidate.csv")
    
    print(f"\nv2 (Original): N={n_v2}, Row MAE (Model)={rw_m_v2:.3f}, Row MAE (Median)={rw_a_v2:.3f}")
    print(df_v2.to_string(index=False))
    
    print(f"\nv3 (Candidate): N={n_v3}, Row MAE (Model)={rw_m_v3:.3f}, Row MAE (Median)={rw_a_v3:.3f}")
    print(df_v3.to_string(index=False))
