"""Tree per-fold conformal analysis for side-by-side with DL."""
import numpy as np
import pandas as pd
import joblib

df = pd.read_csv("coc_model_ready.csv")
df = df[df.Crop.str.lower() == "paddy"].copy().reset_index(drop=True)
df["Year"] = df["Year_Start"]

def total_or_split(df, total_col, split_cols):
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)

df["Urea_kg_ac"]    = total_or_split(df,"Fertilizer_Urea_Qty",["Fertilizer_Basal_Urea_Qty","Fertilizer_Top_Urea_Qty"])
df["TSP_kg_ac"]     = total_or_split(df,"Fertilizer_TSP_Qty",["Fertilizer_Basal_TSP_Qty"])
df["MOP_kg_ac"]     = total_or_split(df,"Fertilizer_MOP_Qty",["Fertilizer_Basal_MOP_Qty","Fertilizer_Top_MOP_Qty"])
unit = df["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
df["Seed_kg_ac"]    = df["Seed_Quantity"].where(unit.eq("kg") & df["Seed_Quantity"].between(1,300))
df["Labour_days_ac"]= df["Total_Labour_Days"].where(df["Total_Labour_Days"]>0)
df["Hired_share"]   = (df["Hired_Labour_Days"]/df["Total_Labour_Days"]).where(df["Total_Labour_Days"]>0).clip(0,1)
df["Wage_rate"]     = df["Labour_Wage_Rate"].where(df["Labour_Wage_Rate"]>0)
for t in ["Urea_kg_ac","TSP_kg_ac","MOP_kg_ac"]:
    df[t] = df[t].where(df[t]>0)
df = df.reset_index(drop=True)

years       = sorted(df.Year.unique())
year_groups = [df[df.Year==y].index.values for y in years]
feats       = ["District","Season","Irrigation_Type","Year"]

def pooled_conformal_q(res, alpha=0.1):
    n = len(res)
    idx = int(np.ceil((n+1)*(1-alpha)))
    if idx > n: idx = n
    return np.sort(res)[idx-1]

SHOW = ["TSP_kg_ac", "Labour_days_ac", "Wage_rate"]
print("=== TREE model paddy year-CV — per-fold conformal ===")

for t in SHOW:
    m = joblib.load(f"outputs/models/paddy_{t}_tree.joblib")
    valid  = ~np.isnan(df[t].values)
    y_true = df[t].values

    oof_res_full = np.full(len(df), np.nan)
    for grp in year_groups:
        te_v = [i for i in grp if valid[i]]
        if not te_v:
            continue
        preds = m.predict(df.iloc[te_v][feats])
        for k, idx in enumerate(te_v):
            oof_res_full[idx] = abs(y_true[idx] - preds[k])

    all_res   = oof_res_full[valid & ~np.isnan(oof_res_full)]
    q_pooled  = pooled_conformal_q(all_res)
    cov_pooled = float(np.mean(all_res <= q_pooled))

    print(f"\n{t}  n_valid={valid.sum()}  q_pooled={q_pooled:.4f}  pooled_cov={cov_pooled:.4f}")
    hdr = f"  {'Year':>6}  {'n_te':>5}  {'q_nested':>10}  {'q_pooled':>10}  {'fold_cov':>9}"
    print(hdr)

    q_nested_vals = []
    nested_hits   = []
    for yi, grp in enumerate(year_groups):
        te_v = [i for i in grp if valid[i] and not np.isnan(oof_res_full[i])]
        tr_v = [i for i in range(len(df)) if i not in set(grp)
                and valid[i] and not np.isnan(oof_res_full[i])]
        if not te_v:
            continue
        q_n  = pooled_conformal_q(oof_res_full[tr_v])
        q_nested_vals.append(q_n)
        hits = [oof_res_full[i] <= q_n for i in te_v]
        nested_hits.extend(hits)
        fc   = float(np.mean(hits))
        print(f"  {years[yi]:>6}  {len(te_v):>5}  {q_n:>10.4f}  {q_pooled:>10.4f}  {fc:>9.3f}")

    cov_nested = float(np.mean(nested_hits)) if nested_hits else 0.0
    print(f"  SUMMARY: pooled_cov={cov_pooled:.4f}  nested_cov={cov_nested:.4f}")
    print(f"  11 q_nested: {[round(q,4) for q in q_nested_vals]}")
    print(f"  equal to q_pooled? {all(abs(q-q_pooled)<1e-6 for q in q_nested_vals)}")

print("\nDone.")
