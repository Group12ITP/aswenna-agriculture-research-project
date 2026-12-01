"""
Clean seed-42 year-CV regeneration of conformal outputs for both scopes.
Uses train_dl.py's exact vocab order and new per-fold seeding.
Writes:
  outputs/coverage_dl_paddy.csv
  outputs/coverage_dl_pooled.csv
  outputs/models/dl_paddy_meta.json
  outputs/models/dl_pooled_meta.json
Backs up old files first.
NO saved model files are overwritten.
"""
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
import random, json, shutil
from pathlib import Path

Path("outputs/diagnostics").mkdir(parents=True, exist_ok=True)

# ── Back up old files ────────────────────────────────────────────────────────
backup = Path("outputs_backup")
backup.mkdir(exist_ok=True)
for fn in ["outputs/coverage_dl_paddy.csv", "outputs/coverage_dl_pooled.csv",
           "outputs/models/dl_paddy_meta.json", "outputs/models/dl_pooled_meta.json"]:
    p = Path(fn)
    if p.exists():
        dest = backup / p.name
        shutil.copy2(p, dest)
        print(f"  Backed up {p} -> {dest}")

TARGETS  = ["Seed_kg_ac","Urea_kg_ac","TSP_kg_ac","MOP_kg_ac","Labour_days_ac","Hired_share","Wage_rate"]
wage_idx = TARGETS.index("Wage_rate")

def pooled_conformal_q(res, alpha=0.1):
    n = len(res)
    idx = int(np.ceil((n+1)*(1-alpha)))
    if idx > n: idx = n
    return np.sort(res)[idx-1]

def total_or_split(df, total_col, split_cols):
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)

class MultiTaskMLP(nn.Module):
    def __init__(self, conf):
        super().__init__()
        self.emb = nn.ModuleDict({col: nn.Embedding(size,dim) for col,(size,dim) in conf["embs"].items()})
        emb_dim = sum(dim for size,dim in conf["embs"].values())
        num_dim = len(conf["num_cols"])
        self.trunk = nn.Sequential(
            nn.Linear(emb_dim+num_dim,64), nn.BatchNorm1d(64), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(64,32),              nn.BatchNorm1d(32), nn.ReLU(), nn.Dropout(0.2))
        self.heads = nn.ModuleList([nn.Linear(32,1) for _ in range(conf["n_targets"])])
    def forward(self, x_cat, x_num):
        embs = [self.emb[col](x_cat[col]) for col in self.emb.keys()]
        x = torch.cat(embs + [(x_num-2020.0)/5.0], dim=1)
        x = self.trunk(x)
        return torch.cat([head(x) for head in self.heads], dim=1)


def run_scope(scope):
    print(f"\n{'='*60}")
    print(f"Scope: {scope}")

    df = pd.read_csv("coc_model_ready.csv")
    df["Year"] = df["Year_Start"]
    if scope == "paddy":
        df = df[df.Crop.str.lower() == "paddy"].copy()
    else:
        df = df.copy()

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

    cat_cols = ["District","Season","Irrigation_Type"] + (["Crop"] if scope=="pooled" else [])
    num_cols = ["Year"]

    # EXACT train_dl.py vocab order: df[c].unique() (insertion order, NOT sorted)
    vocabs = {c: {val: i+1 for i, val in enumerate(df[c].unique())} for c in cat_cols}
    embs   = {c: (len(df[c].unique())+1, max(2, min(10,(len(df[c].unique())+1)//2))) for c in cat_cols}
    config = {"vocabs": vocabs, "embs": embs, "num_cols": num_cols, "n_targets": len(TARGETS)}

    Y_raw = df[TARGETS].values.copy()
    Y_raw[:, wage_idx] = np.log1p(Y_raw[:, wage_idx])

    x_cat_all = {c: torch.tensor([vocabs[c].get(v,0) for v in df[c]], dtype=torch.long) for c in cat_cols}
    x_num_all = torch.tensor(df[num_cols].values, dtype=torch.float32)

    years       = sorted(df.Year.unique())
    year_groups = [df[df.Year==y].index.values for y in years]

    # Run seed=42 year-CV with per-fold seeding (new train_dl.py behaviour)
    SEED = 42
    torch.manual_seed(SEED); np.random.seed(SEED); random.seed(SEED)

    oof_pred = np.zeros((len(df), len(TARGETS)))
    for fold_i, grp in enumerate(year_groups):
        fold_seed = SEED * 10000 + fold_i
        torch.manual_seed(fold_seed); np.random.seed(fold_seed); random.seed(fold_seed)

        tr = np.setdiff1d(np.arange(len(df)), grp)
        te = grp
        tr_idx = torch.tensor(tr, dtype=torch.long)
        te_idx = torch.tensor(te, dtype=torch.long)

        tr_y_raw = Y_raw[tr]
        tr_mean  = np.nanmean(tr_y_raw, axis=0)
        tr_std   = np.where(np.nanstd(tr_y_raw, axis=0)==0, 1.0, np.nanstd(tr_y_raw, axis=0))
        tr_y_t   = torch.tensor((tr_y_raw - tr_mean)/tr_std, dtype=torch.float32)
        te_y_t   = torch.tensor((Y_raw[te] - tr_mean)/tr_std, dtype=torch.float32)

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
                vp = model(te_xc, te_xn)
                vm = ~torch.isnan(te_y_t)
                vl = nn.MSELoss()(vp[vm], te_y_t[vm]).item() if vm.any() else float("inf")
            if vl < best_loss:
                best_loss = vl; best_state = {k:v.clone() for k,v in model.state_dict().items()}; pat = 0
            else:
                pat += 1
                if pat >= 12: break

        model.load_state_dict(best_state); model.eval()
        with torch.no_grad():
            te_pred = model(te_xc, te_xn).numpy() * tr_std + tr_mean
            oof_pred[te] = te_pred
        print(f"  Fold {years[fold_i]}: n_te={len(te)} best_loss={best_loss:.4f}", flush=True)

    # Back-transform Wage_rate
    oof_pred[:, wage_idx] = np.expm1(np.clip(oof_pred[:, wage_idx], 6.0, 10.0))

    # Build oof_res_full arrays (indexed by absolute row)
    oof_res_full = {}
    for i, t in enumerate(TARGETS):
        valid = ~np.isnan(df[t].values)
        arr   = np.full(len(df), np.nan)
        arr[valid] = np.abs(df[t].values[valid] - oof_pred[valid, i])
        oof_res_full[t] = arr

    # Conformal coverage (pooled + nested)
    cov_rows = []
    for t in TARGETS:
        valid    = ~np.isnan(df[t].values)
        all_res  = oof_res_full[t][valid]
        q_pooled = pooled_conformal_q(all_res)
        cov_pooled = float(np.mean(all_res <= q_pooled))

        nested_hits = []
        for grp in year_groups:
            te_v = [i for i in grp if valid[i] and not np.isnan(oof_res_full[t][i])]
            tr_v = [i for i in range(len(df)) if i not in set(grp)
                    and valid[i] and not np.isnan(oof_res_full[t][i])]
            if not te_v: continue
            q_n  = pooled_conformal_q(oof_res_full[t][tr_v])
            nested_hits.extend([oof_res_full[t][i] <= q_n for i in te_v])

        cov_nested = float(np.mean(nested_hits)) if nested_hits else 0.0
        cov_rows.append({
            "scope": scope, "target": t, "cv": "year", "model": "MultiTaskMLP",
            "coverage_90_pooled":  round(cov_pooled, 4),
            "coverage_90_nested":  round(cov_nested, 4),
            "mean_width":          round(2*q_pooled, 4),
            "n_cal":               int(valid.sum()),
        })
        print(f"  {t}: q_pooled={q_pooled:.4f}  pooled={cov_pooled:.4f}  nested={cov_nested:.4f}")

    # Write coverage CSV
    out_csv = f"outputs/coverage_dl_{scope}.csv"
    pd.DataFrame(cov_rows).to_csv(out_csv, index=False)
    print(f"  Wrote {out_csv}")

    # Write dl_meta.json
    dl_meta = {"scope": scope, "model": "MultiTaskMLP", "targets": {}}
    for row in cov_rows:
        dl_meta["targets"][row["target"]] = {
            "interval_halfwidth_90": row["mean_width"]/2,
            "n_cal":                 row["n_cal"],
            "coverage_90_pooled":    row["coverage_90_pooled"],
            "coverage_90_nested":    row["coverage_90_nested"],
        }
    meta_path = Path(f"outputs/models/dl_{scope}_meta.json")
    meta_path.write_text(json.dumps(dl_meta, indent=2))
    print(f"  Wrote {meta_path}")

    return cov_rows


if __name__ == "__main__":
    old_paddy = pd.read_csv("outputs/coverage_dl_paddy.csv")

    rows_paddy  = run_scope("paddy")
    rows_pooled = run_scope("pooled")

    print("\n=== Half-width comparison (paddy): OLD vs NEW ===")
    new_paddy = pd.DataFrame(rows_paddy).set_index("target")
    old_paddy = old_paddy.set_index("target")
    print(f"  {'Target':>15}  {'OLD_hw':>10}  {'NEW_hw':>10}  {'changed':>8}")
    for t in TARGETS:
        old_hw = old_paddy.loc[t, "mean_width"]/2 if t in old_paddy.index else float("nan")
        new_hw = new_paddy.loc[t, "mean_width"]/2 if t in new_paddy.index else float("nan")
        chg = "YES" if abs(old_hw - new_hw) > 0.01 else "no"
        print(f"  {t:>15}:  old={old_hw:>8.4f}  new={new_hw:>8.4f}  {chg:>8}")

    print("\nDone.")
