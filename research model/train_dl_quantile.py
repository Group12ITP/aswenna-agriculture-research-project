"""
SO2 - Multi-Task Tabular Quantile Network in PyTorch.
Predicts agricultural input requirements:
  - seed (Seed_kg_ac)
  - urea (Urea_kg_ac)
  - TSP (TSP_kg_ac)
  - MOP (MOP_kg_ac)
  - labour_days (Labour_days_ac)
  - wage_rate (Wage_rate)

Features:
  - Categorical embeddings: Crop, District, Season, Irrigation_Type
  - Scaled numerical features: area_acres, Year (StandardScaler)
  - Shared trunk: 3 layers with BatchNorm1d and Dropout
  - Separate heads per target predicting 3 quantiles: 5%, 50%, 95% via Pinball (Quantile) loss
  - Monotonic non-crossing quantiles via softplus parametrization
  - Log1p transformations on skewed targets
  - Per-task variance-normalized loss weighting
  - Early stopping on validation pinball loss
  - Seeded random train/val/test split + district-held-out (unseen district) evaluation
  - Artifacts saved to models/dl/
  - Metrics exported to outputs/results_dl.csv and outputs/coverage_dl.csv
"""

import argparse
import copy
import json
import random
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim

SEED = 42
QUANTILES = [0.05, 0.50, 0.95]

TARGETS = ["seed", "urea", "TSP", "MOP", "labour_days", "wage_rate"]

TARGET_COL_MAP = {
    "seed": "Seed_kg_ac",
    "urea": "Urea_kg_ac",
    "TSP": "TSP_kg_ac",
    "MOP": "MOP_kg_ac",
    "labour_days": "Labour_days_ac",
    "wage_rate": "Wage_rate",
}

INV_TARGET_COL_MAP = {v: k for k, v in TARGET_COL_MAP.items()}

# Right-skewed targets that benefit from log1p transform
LOG_TARGETS = {"urea", "TSP", "MOP", "labour_days", "wage_rate"}

CAT_COLS = ["Crop", "District", "Season", "Irrigation_Type"]
NUM_COLS = ["area_acres", "Year"]


def seed_everything(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# -----------------------------------------------------------------------------
# Data Loading & Preparation
# -----------------------------------------------------------------------------
def total_or_split(df, total_col, split_cols):
    """Use reported total; fall back to basal + top sum if missing."""
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)


def load_dataset(csv_path, scope="all"):
    df = pd.read_csv(csv_path)
    df["Year"] = df["Year_Start"].astype(float)
    # Historical Cost of Cultivation records are on a per-acre basis
    df["area_acres"] = 1.0

    if scope == "paddy":
        df = df[df["Crop"].astype(str).str.strip().str.lower() == "paddy"].copy()

    df["Urea_kg_ac"] = total_or_split(
        df, "Fertilizer_Urea_Qty", ["Fertilizer_Basal_Urea_Qty", "Fertilizer_Top_Urea_Qty"]
    )
    df["TSP_kg_ac"] = total_or_split(df, "Fertilizer_TSP_Qty", ["Fertilizer_Basal_TSP_Qty"])
    df["MOP_kg_ac"] = total_or_split(
        df, "Fertilizer_MOP_Qty", ["Fertilizer_Basal_MOP_Qty", "Fertilizer_Top_MOP_Qty"]
    )

    unit = df["Seed_Unit"].astype(str).str.lower().str.strip().str.rstrip("./")
    df["Seed_kg_ac"] = df["Seed_Quantity"].where(unit.eq("kg") & df["Seed_Quantity"].between(1, 300))
    df["Labour_days_ac"] = df["Total_Labour_Days"].where(df["Total_Labour_Days"] > 0)
    df["Wage_rate"] = df["Labour_Wage_Rate"].where(df["Labour_Wage_Rate"] > 0)

    for t in ["Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac"]:
        df[t] = df[t].where(df[t] > 0)

    for c in CAT_COLS:
        df[c] = df[c].fillna("Unspecified").astype(str).str.strip()

    return df.reset_index(drop=True)


# -----------------------------------------------------------------------------
# PyTorch Multi-Task Quantile Tabular Network
# -----------------------------------------------------------------------------
class MultiTaskQuantileTabularNet(nn.Module):
    """
    Multi-task network with categorical embeddings, scaled numerical inputs,
    shared trunk with BatchNorm + Dropout, and separate quantile prediction heads
    (tau = 0.05, 0.50, 0.95).
    Guarantees non-crossing quantiles via softplus offsets:
      q50 = head(x)[:, 1]
      q05 = q50 - softplus(head(x)[:, 0])
      q95 = q50 + softplus(head(x)[:, 2])
    """

    def __init__(
        self,
        emb_dims,
        num_features,
        target_names,
        hidden_dims=[128, 64, 32],
        dropout_rates=[0.2, 0.2, 0.1],
    ):
        super().__init__()
        self.target_names = target_names
        self.embeddings = nn.ModuleDict(
            {col: nn.Embedding(num_classes, dim) for col, (num_classes, dim) in emb_dims.items()}
        )
        total_emb_dim = sum(dim for _, dim in emb_dims.values())
        in_dim = total_emb_dim + num_features

        layers = []
        prev_dim = in_dim
        for h_dim, drop in zip(hidden_dims, dropout_rates):
            layers.append(nn.Linear(prev_dim, h_dim))
            layers.append(nn.BatchNorm1d(h_dim))
            layers.append(nn.ReLU())
            if drop > 0:
                layers.append(nn.Dropout(drop))
            prev_dim = h_dim
        self.trunk = nn.Sequential(*layers)

        # Separate heads for each target, outputting 3 raw values
        self.heads = nn.ModuleDict(
            {
                t: nn.Sequential(nn.Linear(prev_dim, 16), nn.ReLU(), nn.Linear(16, 3))
                for t in target_names
            }
        )

    def forward(self, x_cat, x_num):
        emb_list = [self.embeddings[col](x_cat[col]) for col in self.embeddings.keys()]
        x = torch.cat(emb_list + [x_num], dim=1)
        feat = self.trunk(x)

        preds = {}
        for t in self.target_names:
            raw = self.heads[t](feat)
            q50 = raw[:, 1:2]
            q05 = q50 - F.softplus(raw[:, 0:1])
            q95 = q50 + F.softplus(raw[:, 2:3])
            preds[t] = torch.cat([q05, q50, q95], dim=1)
        return preds


# -----------------------------------------------------------------------------
# Loss Functions & Target Transformations
# -----------------------------------------------------------------------------
def compute_pinball_loss(preds, y, quantiles=QUANTILES):
    """
    Computes pinball (quantile) loss over non-NaN observations:
      L_q(y, p) = max(q * (y - p), (q - 1) * (y - p))
    """
    mask = ~torch.isnan(y)
    if not mask.any():
        return torch.tensor(0.0, device=preds.device)

    p = preds[mask]
    target = y[mask].unsqueeze(1)
    losses = []
    for i, q in enumerate(quantiles):
        err = target - p[:, i : i + 1]
        loss = torch.max(q * err, (q - 1.0) * err)
        losses.append(loss)
    return torch.cat(losses, dim=1).mean()


def compute_total_loss(preds_dict, targets_dict, task_weights):
    total = torch.tensor(0.0, device=next(iter(preds_dict.values())).device)
    for t, weight in task_weights.items():
        loss_t = compute_pinball_loss(preds_dict[t], targets_dict[t])
        total = total + weight * loss_t
    return total


def transform_targets(df):
    target_tensors = {}
    for name in TARGETS:
        col = TARGET_COL_MAP[name]
        vals = df[col].values.astype(np.float32).copy()
        if name in LOG_TARGETS:
            valid = ~np.isnan(vals) & (vals >= 0)
            vals[valid] = np.log1p(vals[valid])
            vals[~valid] = np.nan
        target_tensors[name] = torch.tensor(vals, dtype=torch.float32)
    return target_tensors


def inverse_transform_target(name, preds_arr):
    """Back-transform predictions from log space to original unit space."""
    if name in LOG_TARGETS:
        return np.maximum(0.0, np.expm1(preds_arr))
    return np.maximum(0.0, preds_arr)


def compute_task_weights(train_df):
    """
    Normalize task loss contributions using inverse target standard deviation.
    Tasks with larger variance receive proportionally lower weights.
    """
    weights = {}
    for name in TARGETS:
        col = TARGET_COL_MAP[name]
        vals = train_df[col].dropna().values.astype(np.float32)
        if len(vals) > 1:
            if name in LOG_TARGETS:
                vals = np.log1p(np.maximum(0.0, vals))
            std = float(np.std(vals))
            weights[name] = 1.0 / max(std, 0.05)
        else:
            weights[name] = 1.0

    mean_w = np.mean(list(weights.values()))
    return {k: v / mean_w for k, v in weights.items()}


# -----------------------------------------------------------------------------
# Encoding & Training Helpers
# -----------------------------------------------------------------------------
def build_encoders(train_df):
    encoders = {}
    emb_dims = {}
    for c in CAT_COLS:
        unique_vals = sorted(train_df[c].dropna().unique())
        # Index 0 is reserved for unseen/unknown categories
        vocab = {val: i + 1 for i, val in enumerate(unique_vals)}
        encoders[c] = vocab
        num_classes = len(unique_vals) + 1
        emb_dim = min(16, max(4, num_classes // 2))
        emb_dims[c] = (num_classes, emb_dim)
    return encoders, emb_dims


def encode_cats(df, encoders):
    encoded = {}
    for c, vocab in encoders.items():
        indices = [vocab.get(val, 0) for val in df[c]]
        encoded[c] = torch.tensor(indices, dtype=torch.long)
    return encoded


def train_model(
    train_df,
    val_df,
    encoders,
    emb_dims,
    scaler,
    task_weights,
    epochs=120,
    batch_size=32,
    lr=0.003,
    patience=20,
):
    model = MultiTaskQuantileTabularNet(emb_dims, len(NUM_COLS), TARGETS)
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=0.5, patience=7, min_lr=1e-5
    )

    x_cat_tr = encode_cats(train_df, encoders)
    x_num_tr = torch.tensor(scaler.transform(train_df[NUM_COLS].values), dtype=torch.float32)
    y_tr = transform_targets(train_df)

    x_cat_val = encode_cats(val_df, encoders)
    x_num_val = torch.tensor(scaler.transform(val_df[NUM_COLS].values), dtype=torch.float32)
    y_val = transform_targets(val_df)

    n_tr = len(train_df)
    best_loss = float("inf")
    best_state = None
    patience_cnt = 0

    for epoch in range(epochs):
        model.train()
        perm = torch.randperm(n_tr)
        for b in range(0, n_tr, batch_size):
            b_idx = perm[b : b + batch_size]
            if len(b_idx) <= 1:
                continue
            b_cat = {c: x_cat_tr[c][b_idx] for c in encoders}
            b_num = x_num_tr[b_idx]
            b_y = {t: y_tr[t][b_idx] for t in TARGETS}

            optimizer.zero_grad()
            preds = model(b_cat, b_num)
            loss = compute_total_loss(preds, b_y, task_weights)
            loss.backward()
            optimizer.step()

        model.eval()
        with torch.no_grad():
            val_preds = model(x_cat_val, x_num_val)
            val_loss = compute_total_loss(val_preds, y_val, task_weights).item()

        scheduler.step(val_loss)

        if val_loss < best_loss - 1e-4:
            best_loss = val_loss
            best_state = copy.deepcopy(model.state_dict())
            patience_cnt = 0
        else:
            patience_cnt += 1
            if patience_cnt >= patience:
                break

    if best_state is not None:
        model.load_state_dict(best_state)
    return model


def evaluate_model(model, test_df, encoders, scaler, split_name):
    """
    Evaluates predictions and 90% prediction intervals on held-out test data.
    Median (50%) outputs provide point estimates for MAE, RMSE, R2, MAPE.
    Quantile bounds [5%, 95%] provide native 90% interval coverage.
    """
    model.eval()
    x_cat = encode_cats(test_df, encoders)
    x_num = torch.tensor(scaler.transform(test_df[NUM_COLS].values), dtype=torch.float32)

    with torch.no_grad():
        preds = model(x_cat, x_num)

    results_rows = []
    coverage_rows = []

    for t in TARGETS:
        col = TARGET_COL_MAP[t]
        y_true_raw = test_df[col].values
        valid_mask = ~np.isnan(y_true_raw) & (y_true_raw > 0)
        n_valid = int(valid_mask.sum())
        if n_valid == 0:
            continue

        y_true = y_true_raw[valid_mask]
        pred_q_raw = preds[t].numpy()[valid_mask]
        pred_q = inverse_transform_target(t, pred_q_raw)

        q05 = pred_q[:, 0]
        q50 = pred_q[:, 1]
        q95 = pred_q[:, 2]

        # Accuracy metrics on median point prediction
        res = np.abs(y_true - q50)
        mae = float(np.mean(res))
        rmse = float(np.sqrt(np.mean(res**2)))
        mape = float(np.mean(res / np.maximum(y_true, 1e-6)) * 100)
        ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
        r2 = float(1.0 - np.sum(res**2) / ss_tot) if ss_tot > 0 else np.nan

        # Coverage metrics (90% interval = [q05, q95])
        in_interval = (y_true >= q05) & (y_true <= q95)
        cov_90 = float(np.mean(in_interval))
        width = q95 - q05
        mean_w = float(np.mean(width))
        med_w = float(np.median(width))

        results_rows.append(
            {
                "split": split_name,
                "target": col,
                "MAE": round(mae, 4),
                "RMSE": round(rmse, 4),
                "R2": round(r2, 4) if not np.isnan(r2) else np.nan,
                "MAPE": round(mape, 2),
                "n": n_valid,
            }
        )

        coverage_rows.append(
            {
                "split": split_name,
                "target": col,
                "coverage_90": round(cov_90, 4),
                "mean_width": round(mean_w, 4),
                "median_width": round(med_w, 4),
                "n": n_valid,
            }
        )

    return results_rows, coverage_rows


# -----------------------------------------------------------------------------
# Main Execution Pipeline
# -----------------------------------------------------------------------------
def run(args):
    seed_everything(SEED)
    df = load_dataset(args.csv, scope=args.scope)
    print(f"[train_dl] Loaded {len(df)} rows from {args.csv} (scope={args.scope}).")

    out_dir = Path(args.out)
    models_dl_dir = Path("models/dl")
    out_dir.mkdir(parents=True, exist_ok=True)
    models_dl_dir.mkdir(parents=True, exist_ok=True)

    all_results = []
    all_coverage = []

    # =========================================================================
    # 1. Seeded Random Train / Val / Test Split (70 / 15 / 15)
    # =========================================================================
    print("\n--- 1. Seeded Random Train/Val/Test Split (70 / 15 / 15) ---")
    train_val_df, test_df = train_test_split(df, test_size=0.15, random_state=SEED)
    train_df, val_df = train_test_split(train_val_df, test_size=0.1765, random_state=SEED)  # ~15% of total
    train_df = train_df.reset_index(drop=True)
    val_df = val_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    encoders, emb_dims = build_encoders(train_df)
    scaler = StandardScaler()
    scaler.fit(train_df[NUM_COLS].values)
    task_weights = compute_task_weights(train_df)

    random_split_model = train_model(
        train_df=train_df,
        val_df=val_df,
        encoders=encoders,
        emb_dims=emb_dims,
        scaler=scaler,
        task_weights=task_weights,
        epochs=args.epochs,
    )

    res_random, cov_random = evaluate_model(
        random_split_model, test_df, encoders, scaler, split_name="random_test"
    )
    all_results.extend(res_random)
    all_coverage.extend(cov_random)

    # Save artifacts from the primary random split model to models/dl/
    def _safe_dl_save(path, label="artifact"):
        """Guard: DL artifacts must only go to dl_* or models/dl/ paths."""
        p = Path(path)
        if "models/dl" not in str(p).replace("\\", "/") and not p.name.startswith("dl_"):
            raise RuntimeError(
                f"BUG: DL {label} being written to non-DL path {p}. "
                "DL artifacts must only go to dl_* or models/dl/ paths."
            )

    _safe_dl_save(models_dl_dir / "model.pt", "model weights")
    torch.save(random_split_model.state_dict(), models_dl_dir / "model.pt")
    _safe_dl_save(models_dl_dir / "encoders.joblib", "encoders")
    joblib.dump(encoders, models_dl_dir / "encoders.joblib")
    _safe_dl_save(models_dl_dir / "scaler.joblib", "scaler")
    joblib.dump(scaler, models_dl_dir / "scaler.joblib")

    config = {
        "target_names": TARGETS,
        "target_col_map": TARGET_COL_MAP,
        "log_targets": sorted(list(LOG_TARGETS)),
        "cat_cols": CAT_COLS,
        "num_cols": NUM_COLS,
        "emb_dims": {c: [dim[0], dim[1]] for c, dim in emb_dims.items()},
        "hidden_dims": [128, 64, 32],
        "quantiles": QUANTILES,
        "task_weights": {k: round(v, 4) for k, v in task_weights.items()},
        "scope": args.scope,
        "seed": SEED,
    }
    (models_dl_dir / "config.json").write_text(json.dumps(config, indent=2))
    print(f"Saved model, encoders, scaler, and config to {models_dl_dir}/")

    # =========================================================================
    # 2. District-Held-Out Evaluation (Unseen Districts)
    # =========================================================================
    print("\n--- 2. District-Held-Out Evaluation (Unseen Districts) ---")
    districts = sorted(df["District"].unique())
    rng = np.random.RandomState(SEED)
    shuffled_districts = list(districts)
    rng.shuffle(shuffled_districts)

    n_held_out = max(2, int(len(districts) * 0.20))
    held_out_districts = set(shuffled_districts[:n_held_out])
    train_districts = set(shuffled_districts[n_held_out:])

    print(f"Held-out test districts ({len(held_out_districts)}): {sorted(list(held_out_districts))}")
    print(f"Train districts ({len(train_districts)}): {sorted(list(train_districts))}")

    dist_train_full = df[df["District"].isin(train_districts)].reset_index(drop=True)
    dist_test_df = df[df["District"].isin(held_out_districts)].reset_index(drop=True)

    dist_train_df, dist_val_df = train_test_split(dist_train_full, test_size=0.15, random_state=SEED)
    dist_train_df = dist_train_df.reset_index(drop=True)
    dist_val_df = dist_val_df.reset_index(drop=True)

    dist_encoders, dist_emb_dims = build_encoders(dist_train_df)
    dist_scaler = StandardScaler()
    dist_scaler.fit(dist_train_df[NUM_COLS].values)
    dist_task_weights = compute_task_weights(dist_train_df)

    district_split_model = train_model(
        train_df=dist_train_df,
        val_df=dist_val_df,
        encoders=dist_encoders,
        emb_dims=dist_emb_dims,
        scaler=dist_scaler,
        task_weights=dist_task_weights,
        epochs=args.epochs,
    )

    res_dist, cov_dist = evaluate_model(
        district_split_model,
        dist_test_df,
        dist_encoders,
        dist_scaler,
        split_name="district_held_out",
    )
    all_results.extend(res_dist)
    all_coverage.extend(cov_dist)

    # =========================================================================
    # 3. Save Summary CSVs & Display Results
    # =========================================================================
    results_df = pd.DataFrame(all_results)
    coverage_df = pd.DataFrame(all_coverage)

    results_csv_path = out_dir / "results_dl.csv"
    coverage_csv_path = out_dir / "coverage_dl.csv"
    results_df.to_csv(results_csv_path, index=False)
    coverage_df.to_csv(coverage_csv_path, index=False)

    print(f"\nWrote results to {results_csv_path}")
    print(f"Wrote coverage to {coverage_csv_path}\n")

    pd.set_option("display.width", 160)
    print("=== Deep Learning Evaluation Results (results_dl.csv) ===")
    print(results_df.to_string(index=False))

    print("\n=== Native 90% Quantile Interval Coverage (coverage_dl.csv) ===")
    print(coverage_df.to_string(index=False))

    # Also backfill dl_{scope}_meta.json in outputs/models so app.py has immediate metadata
    dl_meta_path = Path("outputs/models") / f"dl_{args.scope}_meta.json"
    dl_meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta_data = {"scope": args.scope, "model": "MultiTaskQuantileTabularNet", "targets": {}}
    for row in cov_random:
        meta_data["targets"][row["target"]] = {
            "interval_halfwidth_90": round(row["mean_width"] / 2.0, 4),
            "coverage_90_native": row["coverage_90"],
            "mean_width": row["mean_width"],
            "n_cal": row["n"],
        }
    dl_meta_path.write_text(json.dumps(meta_data, indent=2))
    print(f"\nUpdated {dl_meta_path} with native quantile intervals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train multi-task tabular network in PyTorch.")
    parser.add_argument("--csv", default="coc_model_ready.csv", help="Path to input CSV.")
    parser.add_argument(
        "--scope",
        default="all",
        choices=["all", "paddy", "pooled"],
        help="Scope: 'all' (default), 'paddy', or 'pooled'.",
    )
    parser.add_argument("--epochs", type=int, default=120, help="Max training epochs.")
    parser.add_argument("--out", default="outputs", help="Output directory for CSVs.")
    run(parser.parse_args())
