"""
4b diagnostic: Re-run seed-42 year-CV for paddy DL model.
No saved model files are overwritten. Outputs go to outputs/diagnostics/.
"""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from pathlib import Path

Path("outputs/diagnostics").mkdir(parents=True, exist_ok=True)

# ---- Data ---------------------------------------------------------------
df = pd.read_csv("coc_model_ready.csv")
df = df[df.Crop.str.lower() == "paddy"].copy().reset_index(drop=True)
df["Year"] = df["Year_Start"]

def total_or_split(df, total_col, split_cols):
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)

df["Urea_kg_ac"]   = total_or_split(df,"Fertilizer_Urea_Qty",["Fertilizer_Basal_Urea_Qty","Fertilizer_Top_Urea_Qty"])
df["TSP_kg_ac"]    = total_or_split(df,"Fertilizer_TSP_Qty",["Fertilizer_Basal_TSP_Qty"])
df["MOP_kg_ac"]    = total_or_split(df,"Fertilizer_MOP_Qty",["Fertilizer_Basal_MOP_Qty","Fertilizer_Top_MOP_Qty"])
unit = df["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
df["Seed_kg_ac"]    = df["Seed_Quantity"].where(unit.eq("kg") & df["Seed_Quantity"].between(1,300))
df["Labour_days_ac"]= df["Total_Labour_Days"].where(df["Total_Labour_Days"]>0)
df["Hired_share"]   = (df["Hired_Labour_Days"]/df["Total_Labour_Days"]).where(df["Total_Labour_Days"]>0).clip(0,1)
df["Wage_rate"]     = df["Labour_Wage_Rate"].where(df["Labour_Wage_Rate"]>0)
for t in ["Urea_kg_ac","TSP_kg_ac","MOP_kg_ac"]:
    df[t] = df[t].where(df[t]>0)
df = df.reset_index(drop=True)

TARGETS  = ["Seed_kg_ac","Urea_kg_ac","TSP_kg_ac","MOP_kg_ac","Labour_days_ac","Hired_share","Wage_rate"]
wage_idx = TARGETS.index("Wage_rate")
cat_cols = ["District","Season","Irrigation_Type"]
num_cols = ["Year"]

Y_raw = df[TARGETS].values.copy()
Y_raw[:, wage_idx] = np.log1p(Y_raw[:, wage_idx])

# ---- Embeddings (must match saved model config) -------------------------
vocabs = {c: {val: i+1 for i, val in enumerate(sorted(df[c].unique()))} for c in cat_cols}
embs   = {c: (len(df[c].unique())+1, max(2, min(10,(len(df[c].unique())+1)//2))) for c in cat_cols}
config = {"vocabs": vocabs, "embs": embs, "num_cols": num_cols, "n_targets": len(TARGETS)}

x_cat_all = {c: torch.tensor([vocabs[c].get(v,0) for v in df[c]], dtype=torch.long) for c in cat_cols}
x_num_all = torch.tensor(df[num_cols].values, dtype=torch.float32)

# ---- Model (identical architecture) ------------------------------------
class MultiTaskMLP(nn.Module):
    def __init__(self, conf):
        super().__init__()
        self.emb = nn.ModuleDict({col: nn.Embedding(size,dim) for col,(size,dim) in conf["embs"].items()})
        emb_dim = sum(dim for size,dim in conf["embs"].values())
        self.trunk = nn.Sequential(
            nn.Linear(emb_dim+1,64), nn.BatchNorm1d(64), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(64,32),        nn.BatchNorm1d(32), nn.ReLU(), nn.Dropout(0.2))
        self.heads = nn.ModuleList([nn.Linear(32,1) for _ in range(conf["n_targets"])])
    def forward(self, x_cat, x_num):
        embs = [self.emb[col](x_cat[col]) for col in self.emb.keys()]
        x = torch.cat(embs + [(x_num-2020.0)/5.0], dim=1)
        x = self.trunk(x)
        return torch.cat([head(x) for head in self.heads], dim=1)

# ---- Year-CV (seed=42 only) --------------------------------------------
torch.manual_seed(42)
np.random.seed(42)

years       = sorted(df.Year.unique())
year_groups = [df[df.Year==y].index.values for y in years]

oof_pred = np.zeros((len(df), len(TARGETS)))

print(f"Running seed-42 year-CV ({len(years)} folds)...", flush=True)
for fold_i, te in enumerate(year_groups):
    tr = np.setdiff1d(np.arange(len(df)), te)
    tr_idx = torch.tensor(tr, dtype=torch.long)
    te_idx = torch.tensor(te, dtype=torch.long)

    tr_y_raw = Y_raw[tr]
    tr_mean  = np.nanmean(tr_y_raw, axis=0)
    tr_std   = np.nanstd(tr_y_raw,  axis=0)
    tr_std   = np.where(tr_std==0, 1.0, tr_std)

    tr_y_scaled = (tr_y_raw        - tr_mean) / tr_std
    te_y_scaled = (Y_raw[te]       - tr_mean) / tr_std

    tr_y_t = torch.tensor(tr_y_scaled, dtype=torch.float32)
    te_y_t = torch.tensor(te_y_scaled, dtype=torch.float32)

    tr_xc = {c: x_cat_all[c][tr_idx] for c in cat_cols}
    tr_xn = x_num_all[tr_idx]
    te_xc = {c: x_cat_all[c][te_idx] for c in cat_cols}
    te_xn = x_num_all[te_idx]

    model     = MultiTaskMLP(config)
    optimizer = optim.AdamW(model.parameters(), lr=0.005, weight_decay=1e-3)
    n_tr = len(tr); batch_size = 32
    best_loss = float("inf"); best_state = None; pat = 0

    for epoch in range(80):
        model.train()
        perm = torch.randperm(n_tr)
        for b in range(0, n_tr, batch_size):
            b_idx = perm[b:b+batch_size]
            if len(b_idx) <= 1: continue
            b_xc = {c: tr_xc[c][b_idx] for c in cat_cols}
            b_xn = tr_xn[b_idx]; b_y = tr_y_t[b_idx]
            optimizer.zero_grad()
            preds = model(b_xc, b_xn)
            mask  = ~torch.isnan(b_y)
            if mask.any():
                nn.MSELoss()(preds[mask], b_y[mask]).backward()
                optimizer.step()
        model.eval()
        with torch.no_grad():
            vp   = model(te_xc, te_xn)
            vm   = ~torch.isnan(te_y_t)
            vloss = nn.MSELoss()(vp[vm], te_y_t[vm]).item() if vm.any() else float("inf")
        if vloss < best_loss:
            best_loss = vloss; best_state = {k:v.clone() for k,v in model.state_dict().items()}; pat = 0
        else:
            pat += 1
            if pat >= 12: break

    model.load_state_dict(best_state); model.eval()
    with torch.no_grad():
        te_pred_scaled  = model(te_xc, te_xn).numpy()
        te_pred_unscaled = te_pred_scaled * tr_std + tr_mean
        oof_pred[te] = te_pred_unscaled
    print(f"  Fold {years[fold_i]}: n_te={len(te)}, best_loss={best_loss:.4f}", flush=True)

# Back-transform Wage_rate
oof_pred[:, wage_idx] = np.clip(oof_pred[:, wage_idx], 6.0, 10.0)
oof_pred[:, wage_idx] = np.expm1(oof_pred[:, wage_idx])

# ---- Save OOF residuals -------------------------------------------------
rows = []
for i, t in enumerate(TARGETS):
    y_true = df[t].values
    valid  = ~np.isnan(y_true)
    for row_i in np.where(valid)[0]:
        rows.append({
            "target": t,
            "Year":   int(df.loc[row_i, "Year"]),
            "row_idx": int(row_i),
            "y_true": float(y_true[row_i]),
            "y_pred": float(oof_pred[row_i, i]),
            "abs_res": float(abs(y_true[row_i] - oof_pred[row_i, i])),
        })
oof_df = pd.DataFrame(rows)
oof_df.to_csv("outputs/diagnostics/dl_oof_residuals_paddy.csv", index=False)
print(f"\nSaved {len(oof_df)} rows to outputs/diagnostics/dl_oof_residuals_paddy.csv")

# ---- Conformal analysis -------------------------------------------------
def pooled_conformal_q(res, alpha=0.1):
    n = len(res)
    idx = int(np.ceil((n+1)*(1-alpha)))
    if idx > n: idx = n
    return np.sort(res)[idx-1]

print("\n=== DL seed-42 paddy year-CV — per-fold conformal analysis ===")
SHOW = ["TSP_kg_ac", "Labour_days_ac", "Wage_rate"]

for t in SHOW:
    y_true = df[t].values
    valid  = ~np.isnan(y_true)
    # Build oof_res array indexed same as df
    oof_res_full = np.full(len(df), np.nan)
    ti = TARGETS.index(t)
    for row_i in np.where(valid)[0]:
        oof_res_full[row_i] = abs(y_true[row_i] - oof_pred[row_i, ti])

    all_res  = oof_res_full[valid]
    q_pooled = pooled_conformal_q(all_res)
    cov_pooled = float(np.mean(all_res <= q_pooled))

    print(f"\n{t}  n_valid={valid.sum()}  q_pooled={q_pooled:.4f}  pooled_cov={cov_pooled:.4f}")
    print(f"  {'Year':>6}  {'n_te':>5}  {'q_nested':>10}  {'q_pooled':>10}  {'fold_cov':>9}")

    q_nested_vals = []
    nested_hits   = []
    for yi, grp in enumerate(year_groups):
        te_v = [idx for idx in grp if valid[idx] and not np.isnan(oof_res_full[idx])]
        tr_v = [idx for idx in range(len(df)) if idx not in set(grp) and valid[idx] and not np.isnan(oof_res_full[idx])]
        if not te_v: continue
        q_n = pooled_conformal_q(oof_res_full[tr_v])
        q_nested_vals.append(q_n)
        hits = [oof_res_full[idx] <= q_n for idx in te_v]
        nested_hits.extend(hits)
        fc = float(np.mean(hits))
        print(f"  {years[yi]:>6}  {len(te_v):>5}  {q_n:>10.4f}  {q_pooled:>10.4f}  {fc:>9.3f}")

    cov_nested = float(np.mean(nested_hits)) if nested_hits else 0.0
    print(f"  SUMMARY: pooled_cov={cov_pooled:.4f}  nested_cov={cov_nested:.4f}")
    print(f"  11 q_nested values: {[round(q,4) for q in q_nested_vals]}")
    print(f"  equal to q_pooled? {all(abs(q-q_pooled)<1e-6 for q in q_nested_vals)}")

print("\nDone.")
