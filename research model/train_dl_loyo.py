import argparse
import json
import random
import time
from pathlib import Path
import pandas as pd
import numpy as np
import joblib

import torch
import torch.nn as nn
import torch.optim as optim

from model_utils import DLTreeFallbackWrapper

TARGETS = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac", "Hired_share", "Wage_rate"]

def pooled_conformal_q(res, alpha=0.1):
    n = len(res)
    idx = int(np.ceil((n + 1) * (1 - alpha)))
    if idx > n: idx = n
    return np.sort(res)[idx - 1]

class MultiTaskMLP(nn.Module):
    def __init__(self, conf):
        super().__init__()
        self.emb = nn.ModuleDict({
            col: nn.Embedding(size, dim) 
            for col, (size, dim) in conf['embs'].items()
        })
        emb_dim = sum(dim for size, dim in conf['embs'].values())
        num_dim = len(conf['num_cols'])
        
        self.trunk = nn.Sequential(
            nn.Linear(emb_dim + num_dim, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Dropout(0.2)
        )
        self.heads = nn.ModuleList([nn.Linear(32, 1) for _ in range(conf['n_targets'])])

    def forward(self, x_cat, x_num):
        embs = [self.emb[col](x_cat[col]) for col in self.emb.keys()]
        # Shift and scale Year
        x = torch.cat(embs + [(x_num - 2020.0) / 5.0], dim=1)
        x = self.trunk(x)
        return torch.cat([head(x) for head in self.heads], dim=1)

def fit_model(config, x_cat, x_num, y_scaled, cat_cols, seed_value, epochs=50, cat_dropout=0.1):
    torch.manual_seed(seed_value); np.random.seed(seed_value); random.seed(seed_value)
    model = MultiTaskMLP(config)
    opt = optim.AdamW(model.parameters(), lr=0.005, weight_decay=1e-3)
    n = len(y_scaled)
    for _ in range(epochs):
        model.train()
        perm = torch.randperm(n)
        for b in range(0, n, 32):
            idx = perm[b:b+32]
            if len(idx) <= 1: continue
            xc = {c: x_cat[c][idx].clone() for c in cat_cols}
            for c in cat_cols:
                xc[c][torch.rand(len(idx)) < cat_dropout] = 0   # trains the "unknown" index 0
            yb = y_scaled[idx]; mask = ~torch.isnan(yb)
            if not mask.any(): continue
            opt.zero_grad()
            nn.MSELoss()(model(xc, x_num[idx])[mask], yb[mask]).backward(); opt.step()
    model.eval(); return model

def total_or_split(df, total_col, split_cols):
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)

class MedianBaseline:
    """Median baseline with fair fall-back chain:
    (crop, district, season) -> (crop, season) -> (crop) -> global."""
    def __init__(self, use_crop=False):
        c = ["Crop"] if use_crop else []
        self.levels = [c + ["District", "Season"], c + ["Season"]] + ([c] if c else [])

    def fit(self, X, y):
        d = X.copy(); d["y"] = y.values
        self.g = d["y"].median()
        self.tables = [d.groupby(k)["y"].median() for k in self.levels]
        return self

    def predict(self, X):
        out = []
        for _, r in X.iterrows():
            v = np.nan
            for k, t in zip(self.levels, self.tables):
                key = tuple(r[c] for c in k) if len(k) > 1 else r[k[0]]
                v = t.get(key, np.nan)
                if not np.isnan(v): break
            out.append(self.g if np.isnan(v) else v)
        return np.array(out)

EXCLUDE_AGGREGATES = True

def train_dl(args):
    start_time = time.time()
    
    # 1. Load Data
    df = pd.read_csv(args.csv)
    df["Year"] = df["Year_Start"]
    if args.scope == "paddy":
        df = df[df.Crop.str.lower() == "paddy"].copy()
    else:
        df = df.copy()

    exclude_agg = getattr(args, "exclude_aggregates", EXCLUDE_AGGREGATES)
    if exclude_agg:
        # Drop Whole Island (aggregate) and the single Ampara row from modelling data, CV, and calibration
        # Mahaweli systems (Mahaweli System B, C, H) are retained as survey regions;
        # any Mahaweli-to-district mapping is marked as unverified.
        df = df[df["District"] != "Whole Island"]
        if args.scope == "paddy":
            df = df[df["District"] != "Ampara"]
        else:
            df = df[~((df["Crop"].str.lower() == "paddy") & (df["District"] == "Ampara"))]

    df["Urea_kg_ac"] = total_or_split(df, "Fertilizer_Urea_Qty", ["Fertilizer_Basal_Urea_Qty", "Fertilizer_Top_Urea_Qty"])
    df["TSP_kg_ac"] = total_or_split(df, "Fertilizer_TSP_Qty", ["Fertilizer_Basal_TSP_Qty"])
    df["MOP_kg_ac"] = total_or_split(df, "Fertilizer_MOP_Qty", ["Fertilizer_Basal_MOP_Qty", "Fertilizer_Top_MOP_Qty"])
    unit = df["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
    df["Seed_kg_ac"] = df["Seed_Quantity"].where(unit.eq("kg") & df["Seed_Quantity"].between(1, 300))
    df["Labour_days_ac"] = df["Total_Labour_Days"].where(df["Total_Labour_Days"] > 0)
    df["Hired_share"] = (df["Hired_Labour_Days"] / df["Total_Labour_Days"]).where(df["Total_Labour_Days"] > 0).clip(0, 1)
    df["Wage_rate"] = df["Labour_Wage_Rate"].where(df["Labour_Wage_Rate"] > 0)
    for t in ["Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac"]:
        df[t] = df[t].where(df[t] > 0)

    cat_cols = ["District", "Season", "Irrigation_Type"]
    if args.scope == "pooled":
        cat_cols.append("Crop")
    num_cols = ["Year"]
    feats = cat_cols + num_cols
    df = df.reset_index(drop=True)
    
    # 2. Config & Vocabs
    vocabs = {}
    embs = {}
    for c in cat_cols:
        uniq = df[c].unique()
        vocabs[c] = {val: i+1 for i, val in enumerate(uniq)}
        size = len(uniq) + 1
        dim = max(2, min(10, size // 2))
        embs[c] = (size, dim)

    config = {
        'vocabs': vocabs,
        'embs': embs,
        'num_cols': num_cols,
        'n_targets': len(TARGETS)
    }

    # Transform targets: log1p for Wage_rate
    Y_raw = df[TARGETS].values.copy()
    wage_idx = TARGETS.index("Wage_rate")
    Y_raw[:, wage_idx] = np.log1p(Y_raw[:, wage_idx])

    # Pre-tensors for fast indexing
    x_cat_all = {c: torch.tensor([vocabs[c].get(v, 0) for v in df[c]], dtype=torch.long) for c in cat_cols}
    x_num_all = torch.tensor(df[num_cols].values, dtype=torch.float32)

    # 3. Training Loop over Seeds
    SEEDS = [42, 43, 44, 45, 46]
    cv_schemes = [
        ("year", [df[df.Year == y].index.values for y in sorted(df.Year.unique())]),
        ("district", [df[df.District == d].index.values for d in sorted(df.District.unique())])
    ]

    seed_results = []
    final_oof_res_year = {t: np.full(len(df), np.nan) for t in TARGETS}
    final_oof_res_district = {t: np.full(len(df), np.nan) for t in TARGETS}

    use_crop = (args.scope == "pooled")
    baseline_model_name = "DistrictSeasonCropMedian" if use_crop else "DistrictSeasonMedian"

    # Precalculate baseline OOF predictions per scheme
    baseline_oof = {}
    for scheme_name, groups in cv_schemes:
        baseline_oof[scheme_name] = {}
        for t in TARGETS:
            valid_mask = ~np.isnan(df[t].values)
            b_pred = np.full(len(df), np.nan)
            base = MedianBaseline(use_crop=use_crop)
            for te in groups:
                te_v = [idx for idx in te if valid_mask[idx]]
                if not te_v: continue
                tr = np.setdiff1d(np.arange(len(df)), te)
                tr_v = [idx for idx in tr if valid_mask[idx]]
                base.fit(df.iloc[tr_v][feats], df.iloc[tr_v][t])
                b_pred[te_v] = base.predict(df.iloc[te_v][feats])
            baseline_oof[scheme_name][t] = b_pred

    for seed in SEEDS:
        # Reset ALL three RNGs at the start of each seed's run.
        # This ensures seed=42 gives identical OOF residuals whether it runs
        # alone or after other seeds (43-46 do not pollute seed=42's state).
        torch.manual_seed(seed)
        np.random.seed(seed)
        random.seed(seed)

        for scheme_name, groups in cv_schemes:
            splits = []
            for te in groups:
                if len(te) == 0: continue
                tr = np.setdiff1d(np.arange(len(df)), te)
                if len(tr) == 0: continue
                splits.append((tr, te))
            
            oof_pred = np.zeros((len(df), len(TARGETS)))
            print(f"[{args.scope} seed={seed} {scheme_name}] {len(splits)} folds...")
            
            for fold_i, (tr, te) in enumerate(splits):
                # Per-fold seed: makes each fold deterministic independent of
                # how many folds ran before it in this or prior seed runs.
                fold_seed = seed * 10000 + fold_i

                tr_idx = torch.tensor(tr, dtype=torch.long)
                te_idx = torch.tensor(te, dtype=torch.long)

                # Target standardization on train fold
                tr_y_raw = Y_raw[tr]
                tr_mean = np.nanmean(tr_y_raw, axis=0)
                tr_std = np.nanstd(tr_y_raw, axis=0)
                tr_std = np.where(tr_std == 0, 1.0, tr_std)

                tr_y_scaled = (tr_y_raw - tr_mean) / tr_std
                tr_y_t = torch.tensor(tr_y_scaled, dtype=torch.float32)

                tr_xc = {c: x_cat_all[c][tr_idx] for c in cat_cols}
                tr_xn = x_num_all[tr_idx]

                model = fit_model(
                    config=config,
                    x_cat=tr_xc,
                    x_num=tr_xn,
                    y_scaled=tr_y_t,
                    cat_cols=cat_cols,
                    seed_value=fold_seed,
                    epochs=50,
                    cat_dropout=args.cat_dropout,
                )

                te_xc = {c: x_cat_all[c][te_idx] for c in cat_cols}
                te_xn = x_num_all[te_idx]

                with torch.no_grad():
                    te_pred_scaled = model(te_xc, te_xn).numpy()
                    te_pred_unscaled = te_pred_scaled * tr_std + tr_mean
                    oof_pred[te] = te_pred_unscaled

            # Back-transform Wage_rate
            oof_pred[:, wage_idx] = np.clip(oof_pred[:, wage_idx], 6.0, 10.0)
            oof_pred[:, wage_idx] = np.expm1(oof_pred[:, wage_idx])

            for i, t in enumerate(TARGETS):
                y_true = df[t].values
                valid = ~np.isnan(y_true)
                y_t = y_true[valid]
                pred = oof_pred[valid, i]
                res = np.abs(y_t - pred)

                mae = float(np.mean(res))
                rmse = float(np.sqrt(np.mean(res**2)))
                mape = float(np.mean(res / np.maximum(np.abs(y_t), 1e-9)) * 100)
                ss_tot = np.sum((y_t - np.mean(y_t))**2)
                r2 = float(1 - np.sum(res**2) / ss_tot) if ss_tot > 0 else np.nan

                # Fair baseline MAE
                b_pred = baseline_oof[scheme_name][t][valid]
                base_mae = float(np.mean(np.abs(y_t - b_pred)))
                skill = float(1 - mae / base_mae) if base_mae > 0 else 0.0

                seed_results.append({
                    "scope": args.scope, "seed": seed, "cv": scheme_name, "target": t,
                    "MAE": mae, "RMSE": rmse, "MAPE": mape, "R2": r2,
                    "baseline_MAE": base_mae, "skill_vs_baseline": skill
                })

                if seed == 42:
                    if scheme_name == "year":
                        final_oof_res_year[t][valid] = res
                    elif scheme_name == "district":
                        final_oof_res_district[t][valid] = res

    # Save per-seed detailed results
    suffix = f"_dropout{args.cat_dropout}" if args.cat_dropout != 0.1 else ""
    seeds_df = pd.DataFrame(seed_results)
    seeds_df.to_csv(f"outputs/results_dl_seeds_{args.scope}{suffix}.csv", index=False)

    # 4. Final Model on FULL Data (Seed 42)
    full_mean = np.nanmean(Y_raw, axis=0)
    full_std = np.nanstd(Y_raw, axis=0)
    full_std = np.where(full_std == 0, 1.0, full_std)
    full_y_scaled = (Y_raw - full_mean) / full_std
    full_y_t = torch.tensor(full_y_scaled, dtype=torch.float32)

    final_model = fit_model(
        config=config,
        x_cat=x_cat_all,
        x_num=x_num_all,
        y_scaled=full_y_t,
        cat_cols=cat_cols,
        seed_value=42,
        epochs=50,
        cat_dropout=args.cat_dropout,
    )

    final_state_numpy = {
        k: v.detach().cpu().numpy()
        for k, v in final_model.state_dict().items()
    }
    param_count = sum(p.numel() for p in final_model.parameters() if p.requires_grad)

    # 5. Aggregate Results Across Seeds
    agg_df = seeds_df.groupby(["cv", "target"]).agg(
        MAE=("MAE", "mean"), RMSE=("RMSE", "mean"), MAPE=("MAPE", "mean"),
        R2=("R2", "mean"), skill_vs_baseline=("skill_vs_baseline", "mean"),
        skill_std=("skill_vs_baseline", "std")
    ).reset_index()
    agg_df.insert(0, "scope", args.scope)
    agg_df.insert(3, "model", "MultiTaskMLP")
    agg_df["n"] = len(df)
    agg_df.to_csv(f"outputs/results_dl_{args.scope}{suffix}.csv", index=False)

    # 6. Conformal Coverage for SEED 42 (Year and District CV)
    cov_rows = []
    cv_coverage_configs = [
        ("year", [df[df.Year == y].index.values for y in sorted(df.Year.unique())], final_oof_res_year),
        ("district", [df[df.District == d].index.values for d in sorted(df.District.unique())], final_oof_res_district),
    ]
    for cv_name, groups, oof_dict in cv_coverage_configs:
        for t in TARGETS:
            y_true = df[t].values
            valid = ~np.isnan(y_true)
            res = oof_dict[t][valid]
            q_pooled = pooled_conformal_q(res)
            cov_pooled = float(np.mean(res <= q_pooled))

            nested_covs = []
            for te in groups:
                te_valid = [idx for idx in te if valid[idx]]
                if not te_valid: continue
                tr = np.setdiff1d(np.arange(len(df)), te)
                tr_valid = [idx for idx in tr if valid[idx]]
                q_nested = pooled_conformal_q(oof_dict[t][tr_valid])
                nested_covs.extend(list(oof_dict[t][te_valid] <= q_nested))
            cov_nested = float(np.mean(nested_covs)) if nested_covs else 0.0

            cov_rows.append({
                "scope": args.scope, "target": t, "cv": cv_name, "model": "MultiTaskMLP",
                "coverage_90_pooled": round(cov_pooled, 4),
                "coverage_90_nested": round(cov_nested, 4),
                "mean_width": round(2 * q_pooled, 4),
                "n_cal": len(res)
            })

    if args.cat_dropout == 0.1:
        pd.DataFrame(cov_rows).to_csv(f"outputs/coverage_dl_{args.scope}.csv", index=False)

        # Write dl_{scope}_meta.json with DL-specific halfwidths for app.py
        dl_meta = {"scope": args.scope, "model": "MultiTaskMLP", "targets": {}}
        for row in cov_rows:
            if row["cv"] == "year":
                dl_meta["targets"][row["target"]] = {
                    "interval_halfwidth_90": row["mean_width"] / 2,
                    "n_cal": row["n_cal"],
                    "coverage_90_pooled": row["coverage_90_pooled"],
                    "coverage_90_nested": row["coverage_90_nested"],
                }
        import json as _json
        Path(f"outputs/models/dl_{args.scope}_meta.json").write_text(_json.dumps(dl_meta, indent=2))

        # 7. Model Comparison Table (Year CV side-by-side)
        try:
            old_res = pd.read_csv(f"outputs/results_{args.scope}.csv")
            year_res = old_res[old_res.cv == "year"]
            trees_only = year_res[~year_res.model.isin(["GlobalMedian", "DistrictSeasonMedian", "DistrictSeasonCropMedian"])]
            best_trees = trees_only.loc[trees_only.groupby("target")["MAE"].idxmin()].copy()
            
            # Baselines
            baselines = year_res[year_res.model == "DistrictSeasonMedian"].copy()
            if use_crop:
                baselines["model"] = "DistrictSeasonCropMedian"

            dl_year = agg_df[agg_df.cv == "year"].copy()
            # Rename column for consistency
            dl_year = dl_year.rename(columns={"skill_vs_baseline": "skill_vs_DSmedian"})

            comp_df = pd.concat([baselines, best_trees, dl_year], ignore_index=True).sort_values(["target", "MAE"])
            comp_df.to_csv(f"outputs/model_comparison_{args.scope}.csv", index=False)
        except Exception as e:
            print("Comparison generation note:", e)

        # 8. Wrap and Save deployed DL models (dl_{scope}_{target}.joblib)
        for i, t in enumerate(TARGETS):
            tree_path = Path(f"outputs/models/{args.scope}_{t}_tree.joblib")
            if not tree_path.exists():
                raise FileNotFoundError(f"Required tree model not found: {tree_path}")
            tree_model = joblib.load(tree_path)
            # Unwrap if already wrapped
            if hasattr(tree_model, "tree_model"):
                tree_model = getattr(tree_model, "tree_model")

            is_log = (t == "Wage_rate")
            wrapper = DLTreeFallbackWrapper(
                tree_model=tree_model,
                dl_state_dict=final_state_numpy,
                dl_config=config,
                target_idx=i,
                is_log=is_log,
                target_mean=full_mean[i],
                target_std=full_std[i]
            )
            out_dl_path = Path(f"outputs/models/dl_{args.scope}_{t}.joblib")
            joblib.dump(wrapper, out_dl_path)

    elapsed = time.time() - start_time
    print(f"DL {args.scope} training complete in {elapsed:.1f}s")
    print(f"Parameters: {param_count}")
    print("\nMean Skill Score (across 5 seeds) vs Fair Baseline:")
    print(agg_df[agg_df.cv == "year"].pivot(index="target", columns="model", values="skill_vs_baseline").round(3).to_string())

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--scope", required=True, choices=["paddy", "pooled"])
    parser.add_argument("--cat-dropout", type=float, default=0.1, help="Categorical feature dropout probability during training")
    parser.add_argument("--exclude-aggregates", action=argparse.BooleanOptionalAction, default=True)
    train_dl(parser.parse_args())
