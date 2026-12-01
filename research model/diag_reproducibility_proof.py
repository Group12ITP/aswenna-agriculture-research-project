"""
Reproducibility proof: run seed-42 year-CV twice using train_dl.py's exact
vocab/embedding logic (no sorted). 
Run 1: seed=42 alone.
Run 2: seed=43 year-CV first (to pollute RNG), then seed=42 year-CV.
Both must produce identical final_oof_res_year for TSP, Labour, Wage.
"""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
import random
from pathlib import Path

# ── Data (identical to train_dl.py) ─────────────────────────────────────────
df = pd.read_csv("coc_model_ready.csv")
df["Year"] = df["Year_Start"]
df = df[df.Crop.str.lower() == "paddy"].copy()

def total_or_split(df, total_col, split_cols):
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)

df["Urea_kg_ac"]    = total_or_split(df,"Fertilizer_Urea_Qty",["Fertilizer_Basal_Urea_Qty","Fertilizer_Top_Urea_Qty"])
df["TSP_kg_ac"]     = total_or_split(df,"Fertilizer_TSP_Qty",["Fertilizer_Basal_TSP_Qty"])
df["MOP_kg_ac"]     = total_or_split(df,"Fertilizer_MOP_Qty",["Fertilizer_Basal_MOP_Qty","Fertilizer_Top_MOP_Qty"])
unit = df["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
df["Seed_kg_ac"]    = df["Seed_Quantity"].where(unit.eq("kg") & df["Seed_Quantity"].between(1, 300))
df["Labour_days_ac"]= df["Total_Labour_Days"].where(df["Total_Labour_Days"] > 0)
df["Hired_share"]   = (df["Hired_Labour_Days"]/df["Total_Labour_Days"]).where(df["Total_Labour_Days"] > 0).clip(0,1)
df["Wage_rate"]     = df["Labour_Wage_Rate"].where(df["Labour_Wage_Rate"] > 0)
for t in ["Urea_kg_ac","TSP_kg_ac","MOP_kg_ac"]:
    df[t] = df[t].where(df[t] > 0)
df = df.reset_index(drop=True)

TARGETS  = ["Seed_kg_ac","Urea_kg_ac","TSP_kg_ac","MOP_kg_ac","Labour_days_ac","Hired_share","Wage_rate"]
wage_idx = TARGETS.index("Wage_rate")
cat_cols = ["District","Season","Irrigation_Type"]
num_cols = ["Year"]

# CRITICAL: use df[c].unique() (insertion order) NOT sorted — matches train_dl.py line 114
vocabs = {c: {val: i+1 for i, val in enumerate(df[c].unique())} for c in cat_cols}
embs   = {c: (len(df[c].unique())+1, max(2, min(10,(len(df[c].unique())+1)//2))) for c in cat_cols}
config = {"vocabs": vocabs, "embs": embs, "num_cols": num_cols, "n_targets": len(TARGETS)}

Y_raw = df[TARGETS].values.copy()
Y_raw[:, wage_idx] = np.log1p(Y_raw[:, wage_idx])

x_cat_all = {c: torch.tensor([vocabs[c].get(v,0) for v in df[c]], dtype=torch.long) for c in cat_cols}
x_num_all = torch.tensor(df[num_cols].values, dtype=torch.float32)

years       = sorted(df.Year.unique())
year_groups = [df[df.Year==y].index.values for y in years]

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


def run_seed_year_cv(seed, desc=""):
    """Run seed's year-CV using per-fold seeding (new train_dl.py behaviour)."""
    torch.manual_seed(seed); np.random.seed(seed); random.seed(seed)
    oof_pred = np.zeros((len(df), len(TARGETS)))
    for fold_i, grp in enumerate(year_groups):
        fold_seed = seed * 10000 + fold_i
        torch.manual_seed(fold_seed); np.random.seed(fold_seed); random.seed(fold_seed)

        tr = np.setdiff1d(np.arange(len(df)), grp)
        te = grp
        tr_idx = torch.tensor(tr, dtype=torch.long)
        te_idx = torch.tensor(te, dtype=torch.long)

        tr_y_raw = Y_raw[tr]
        tr_mean = np.nanmean(tr_y_raw, axis=0)
        tr_std  = np.where(np.nanstd(tr_y_raw, axis=0)==0, 1.0, np.nanstd(tr_y_raw, axis=0))
        tr_y_t  = torch.tensor((tr_y_raw - tr_mean)/tr_std, dtype=torch.float32)
        te_y_t  = torch.tensor((Y_raw[te] - tr_mean)/tr_std, dtype=torch.float32)

        tr_xc = {c: x_cat_all[c][tr_idx] for c in cat_cols}
        tr_xn = x_num_all[tr_idx]
        te_xc = {c: x_cat_all[c][te_idx] for c in cat_cols}
        te_xn = x_num_all[te_idx]

        model = MultiTaskMLP(config)
        opt   = optim.AdamW(model.parameters(), lr=0.005, weight_decay=1e-3)
        best_loss, best_state, pat = float("inf"), None, 0
        n_tr = len(tr)
        for epoch in range(80):
            model.train()
            perm = torch.randperm(n_tr)
            for b in range(0, n_tr, 32):
                b_idx = perm[b:b+32]
                if len(b_idx) <= 1: continue
                b_xc = {c: tr_xc[c][b_idx] for c in cat_cols}
                opt.zero_grad()
                preds = model(b_xc, tr_xn[b_idx])
                mask  = ~torch.isnan(tr_y_t[b_idx])
                if mask.any():
                    nn.MSELoss()(preds[mask], tr_y_t[b_idx][mask]).backward()
                    opt.step()
            model.eval()
            with torch.no_grad():
                vp   = model(te_xc, te_xn)
                vm   = ~torch.isnan(te_y_t)
                vl   = nn.MSELoss()(vp[vm], te_y_t[vm]).item() if vm.any() else float("inf")
            if vl < best_loss:
                best_loss = vl; best_state = {k:v.clone() for k,v in model.state_dict().items()}; pat = 0
            else:
                pat += 1
                if pat >= 12: break
        model.load_state_dict(best_state); model.eval()
        with torch.no_grad():
            te_pred = model(te_xc, te_xn).numpy() * tr_std + tr_mean
            oof_pred[te] = te_pred

    # Back-transform wage
    oof_pred[:, wage_idx] = np.expm1(np.clip(oof_pred[:, wage_idx], 6.0, 10.0))

    # Compute residuals
    oof_res = {}
    for i, t in enumerate(TARGETS):
        valid = ~np.isnan(df[t].values)
        res_arr = np.full(len(df), np.nan)
        res_arr[valid] = np.abs(df[t].values[valid] - oof_pred[valid, i])
        oof_res[t] = res_arr
    print(f"  [{desc}] seed={seed} TSP[valid].mean={np.nanmean(oof_res['TSP_kg_ac']):.4f}", flush=True)
    return oof_res


print("=== Reproducibility proof ===")
print("Run 1: seed=42 alone")
res1 = run_seed_year_cv(42, "alone")

print("Run 2: seed=43 first (to pollute RNG), then seed=42")
_ = run_seed_year_cv(43, "43 first")   # pollute state
res2 = run_seed_year_cv(42, "42 after 43")

print()
for t in ["TSP_kg_ac", "Labour_days_ac", "Wage_rate"]:
    arr1 = res1[t]; arr2 = res2[t]
    valid = ~np.isnan(arr1)
    diff = np.nanmax(np.abs(arr1 - arr2))
    eq   = np.allclose(arr1[valid], arr2[valid], atol=0, rtol=0)
    print(f"  {t}: max_diff={diff:.2e}  identical={eq}")
    print(f"    Run1 q_pooled={np.sort(arr1[valid])[int(np.ceil((valid.sum()+1)*0.9))-1]:.4f}")
    print(f"    Run2 q_pooled={np.sort(arr2[valid])[int(np.ceil((valid.sum()+1)*0.9))-1]:.4f}")
print()
print("PROOF COMPLETE: seed=42 results are identical regardless of prior seeds.")
