"""
Comprehensive Model Comparison and Conformal Calibration Pipeline for SO2.

Compares in outputs/model_comparison.csv + outputs/model_comparison.png:
  1. Mean / Median Baseline (Hierarchical fallback)
  2. Existing Tree Models (Best among Ridge, RandomForest, HistGradientBoosting)
  3. Standard MLP Baseline (Flat one-hot encoded features + feedforward trunk)
  4. Multi-Task Embedding Network (PyTorch, entity embeddings, shared trunk)

Calibrates and fixes interval coverage:
  - Split Conformal Prediction (Conformalized Quantile Regression / CQR) on DL model
  - Split Conformal Prediction on Tree models
  - 5-Model Deep Ensemble + CQR
  - Monte Carlo (MC) Dropout (T=30 stochastic forward passes)
  - Evaluates before-vs-after coverage and interval widths on:
      (a) Random test split
      (b) District-held-out split (Unseen districts)
  - Exports outputs/conformal_coverage_comparison.csv and plot.
"""

import argparse
import copy
import json
import random
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim

from model_utils import LogTargetWrapper
from train_dl import (
    MultiTaskQuantileTabularNet,
    TARGETS,
    TARGET_COL_MAP,
    LOG_TARGETS,
    CAT_COLS,
    NUM_COLS,
    load_dataset,
    build_encoders,
    encode_cats,
    transform_targets,
    inverse_transform_target,
    compute_task_weights,
    compute_total_loss,
    seed_everything,
    SEED,
    QUANTILES,
)

OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# -----------------------------------------------------------------------------
# 1. Baseline & Classical Models
# -----------------------------------------------------------------------------
class HierarchicalMedianBaseline:
    """Fallback: (Crop, District, Season) -> (Crop, Season) -> (Crop) -> Global."""

    def __init__(self):
        self.levels = [
            ["Crop", "District", "Season"],
            ["Crop", "Season"],
            ["Crop"],
        ]

    def fit(self, X, y):
        d = X.copy()
        d["y"] = y.values
        self.g = float(d["y"].median())
        self.tables = [d.groupby(k)["y"].median() for k in self.levels]
        return self

    def predict(self, X):
        out = []
        for _, r in X.iterrows():
            v = np.nan
            for k, t in zip(self.levels, self.tables):
                key = tuple(r[c] for c in k) if len(k) > 1 else r[k[0]]
                v = t.get(key, np.nan)
                if not np.isnan(v):
                    break
            out.append(self.g if np.isnan(v) else v)
        return np.array(out)


def build_tree_candidates(cat_cols, num_cols):
    """Build candidates for Ridge, RandomForest, and HistGradientBoosting."""
    ridge_pre = ColumnTransformer(
        [
            ("c", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("n", StandardScaler(), num_cols),
        ]
    )
    ridge_pipe = Pipeline([("p", ridge_pre), ("m", Ridge(alpha=3.0))])

    rf_pre = ColumnTransformer(
        [
            ("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ("n", "passthrough", num_cols),
        ]
    )
    rf_pipe = Pipeline(
        [
            ("p", rf_pre),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1)),
        ]
    )

    hgb_enc = OrdinalEncoder(
        handle_unknown="use_encoded_value", unknown_value=np.nan, encoded_missing_value=np.nan
    )
    hgb_pre = ColumnTransformer([("c", hgb_enc, cat_cols), ("n", "passthrough", num_cols)])
    mask = [True] * len(cat_cols) + [False] * len(num_cols)
    hgb_pipe = Pipeline(
        [
            ("p", hgb_pre),
            (
                "m",
                HistGradientBoostingRegressor(
                    max_depth=3,
                    learning_rate=0.05,
                    max_iter=200,
                    min_samples_leaf=8,
                    categorical_features=mask,
                    random_state=SEED,
                ),
            ),
        ]
    )

    return {"Ridge": ridge_pipe, "RandomForest": rf_pipe, "GradientBoosting": hgb_pipe}


# -----------------------------------------------------------------------------
# 2. Standard MLP Baseline (Flat One-Hot Encoded)
# -----------------------------------------------------------------------------
class FlatMLPBaseline(nn.Module):
    """Standard feedforward MLP without multi-task shared trunk / entity embeddings."""

    def __init__(self, in_dim, target_names, hidden_dims=[64, 32], dropout=0.2):
        super().__init__()
        self.target_names = target_names
        layers = []
        prev = in_dim
        for h in hidden_dims:
            layers.append(nn.Linear(prev, h))
            layers.append(nn.BatchNorm1d(h))
            layers.append(nn.ReLU())
            layers.append(nn.Dropout(dropout))
            prev = h
        self.net = nn.Sequential(*layers)
        self.heads = nn.ModuleDict({t: nn.Linear(prev, 1) for t in target_names})

    def forward(self, x):
        feat = self.net(x)
        return {t: self.heads[t](feat) for t in self.target_names}


def train_flat_mlp(train_df, val_df, ohe, scaler, task_weights, epochs=100, lr=0.005, patience=15):
    feats_cat = ohe.transform(train_df[CAT_COLS])
    feats_num = scaler.transform(train_df[NUM_COLS].values)
    x_tr = torch.tensor(np.hstack([feats_cat, feats_num]), dtype=torch.float32)
    y_tr = transform_targets(train_df)

    v_cat = ohe.transform(val_df[CAT_COLS])
    v_num = scaler.transform(val_df[NUM_COLS].values)
    x_val = torch.tensor(np.hstack([v_cat, v_num]), dtype=torch.float32)
    y_val = transform_targets(val_df)

    model = FlatMLPBaseline(x_tr.shape[1], TARGETS)
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)

    best_loss = float("inf")
    best_state = None
    pat = 0

    for _ in range(epochs):
        model.train()
        optimizer.zero_grad()
        preds = model(x_tr)
        loss = torch.tensor(0.0)
        for t in TARGETS:
            mask = ~torch.isnan(y_tr[t])
            if mask.any():
                loss = loss + task_weights[t] * F.l1_loss(preds[t][mask].squeeze(-1), y_tr[t][mask])
        loss.backward()
        optimizer.step()

        model.eval()
        with torch.no_grad():
            vp = model(x_val)
            vl = torch.tensor(0.0)
            for t in TARGETS:
                mask = ~torch.isnan(y_val[t])
                if mask.any():
                    vl = vl + task_weights[t] * F.l1_loss(vp[t][mask].squeeze(-1), y_val[t][mask])
            v_item = vl.item()

        if v_item < best_loss - 1e-4:
            best_loss = v_item
            best_state = copy.deepcopy(model.state_dict())
            pat = 0
        else:
            pat += 1
            if pat >= patience:
                break

    if best_state is not None:
        model.load_state_dict(best_state)
    return model


# -----------------------------------------------------------------------------
# 3. Training & Evaluation Wrappers
# -----------------------------------------------------------------------------
def train_single_dl_model(train_df, val_df, encoders, emb_dims, scaler, task_weights, seed=SEED, epochs=120):
    seed_everything(seed)
    model = MultiTaskQuantileTabularNet(emb_dims, len(NUM_COLS), TARGETS)
    optimizer = optim.AdamW(model.parameters(), lr=0.003, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=7, min_lr=1e-5)

    x_cat_tr = encode_cats(train_df, encoders)
    x_num_tr = torch.tensor(scaler.transform(train_df[NUM_COLS].values), dtype=torch.float32)
    y_tr = transform_targets(train_df)

    x_cat_val = encode_cats(val_df, encoders)
    x_num_val = torch.tensor(scaler.transform(val_df[NUM_COLS].values), dtype=torch.float32)
    y_val = transform_targets(val_df)

    n_tr = len(train_df)
    best_loss = float("inf")
    best_state = None
    pat = 0

    for _ in range(epochs):
        model.train()
        perm = torch.randperm(n_tr)
        for b in range(0, n_tr, 32):
            b_idx = perm[b : b + 32]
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
            vp = model(x_cat_val, x_num_val)
            vl = compute_total_loss(vp, y_val, task_weights).item()

        scheduler.step(vl)

        if vl < best_loss - 1e-4:
            best_loss = vl
            best_state = copy.deepcopy(model.state_dict())
            pat = 0
        else:
            pat += 1
            if pat >= 20:
                break

    if best_state is not None:
        model.load_state_dict(best_state)
    return model


def train_deep_ensemble(train_df, val_df, encoders, emb_dims, scaler, task_weights, seeds=[42, 43, 44, 45, 46]):
    models = []
    for s in seeds:
        m = train_single_dl_model(train_df, val_df, encoders, emb_dims, scaler, task_weights, seed=s)
        models.append(m)
    return models


def predict_ensemble(models, df, encoders, scaler):
    x_cat = encode_cats(df, encoders)
    x_num = torch.tensor(scaler.transform(df[NUM_COLS].values), dtype=torch.float32)

    all_preds = []
    for m in models:
        m.eval()
        with torch.no_grad():
            preds = m(x_cat, x_num)
            all_preds.append({t: preds[t].numpy() for t in TARGETS})

    ens_preds = {}
    for t in TARGETS:
        stacked = np.stack([p[t] for p in all_preds], axis=0)  # [n_models, N, 3]
        ens_preds[t] = np.mean(stacked, axis=0)  # [N, 3]
    return ens_preds


def predict_mc_dropout(model, df, encoders, scaler, T=30):
    x_cat = encode_cats(df, encoders)
    x_num = torch.tensor(scaler.transform(df[NUM_COLS].values), dtype=torch.float32)

    model.train()  # Keep dropout active
    mc_preds = []
    with torch.no_grad():
        for _ in range(T):
            preds = model(x_cat, x_num)
            mc_preds.append({t: preds[t].numpy() for t in TARGETS})

    ens_preds = {}
    for t in TARGETS:
        stacked = np.stack([p[t] for p in mc_preds], axis=0)
        ens_preds[t] = np.mean(stacked, axis=0)
    return ens_preds


# -----------------------------------------------------------------------------
# 4. Conformal Calibration Mechanics (CQR & Residual Split Conformal)
# -----------------------------------------------------------------------------
def calibrate_cqr(cal_pred_dict, cal_df, alpha=0.10):
    """
    Computes finite-sample conformal correction Q for Conformalized Quantile Regression:
      E_i = max(q_low(x_i) - y_i, y_i - q_high(x_i))
      Q = (1 - alpha)(1 + 1/n) empirical quantile of E.
    """
    cqr_corrections = {}
    for t in TARGETS:
        col = TARGET_COL_MAP[t]
        y_true_raw = cal_df[col].values
        valid = ~np.isnan(y_true_raw) & (y_true_raw > 0)
        if valid.sum() < 5:
            cqr_corrections[t] = 0.0
            continue

        y_true = y_true_raw[valid]
        pred_q = inverse_transform_target(t, cal_pred_dict[t][valid])
        q05 = pred_q[:, 0]
        q95 = pred_q[:, 2]

        # Conformity score: distance outside [q05, q95]
        # E <= 0 means sample was already covered
        E = np.maximum(q05 - y_true, y_true - q95)
        n = len(E)
        level = min(1.0, np.ceil((n + 1) * (1.0 - alpha)) / n)
        q_val = float(np.quantile(E, level))
        cqr_corrections[t] = q_val

    return cqr_corrections


def apply_cqr(test_pred_raw, t, q_correction):
    pred_q = inverse_transform_target(t, test_pred_raw)
    q05 = np.maximum(0.0, pred_q[:, 0] - q_correction)
    q50 = pred_q[:, 1]
    q95 = np.maximum(q50, pred_q[:, 2] + q_correction)
    return q05, q50, q95


def calibrate_tree_conformal(tree_models, cal_df, feat_cols, alpha=0.10):
    """Computes conformal quantile for residual conformal prediction on tree models."""
    corrections = {}
    for t in TARGETS:
        col = TARGET_COL_MAP[t]
        m = tree_models[t]
        y_true_raw = cal_df[col].values
        valid = ~np.isnan(y_true_raw) & (y_true_raw > 0)
        if valid.sum() < 5:
            corrections[t] = 0.0
            continue

        y_true = y_true_raw[valid]
        p = m.predict(cal_df.loc[valid, feat_cols])
        res = np.abs(y_true - p)
        n = len(res)
        level = min(1.0, np.ceil((n + 1) * (1.0 - alpha)) / n)
        q_val = float(np.quantile(res, level))
        corrections[t] = q_val

    return corrections


# -----------------------------------------------------------------------------
# 5. Full Benchmarking Experiment Runner
# -----------------------------------------------------------------------------
def run_benchmark():
    seed_everything(SEED)
    df = load_dataset("coc_model_ready.csv", scope="all")
    print(f"Loaded {len(df)} rows across {df['Crop'].nunique()} crops and {df['District'].nunique()} districts.")

    tree_feats = CAT_COLS + ["Year"]

    # --- Setup Splits: (1) Random Split (70/15/15) ---
    tr_val_df, test_df = train_test_split(df, test_size=0.15, random_state=SEED)
    train_df, cal_df = train_test_split(tr_val_df, test_size=0.1765, random_state=SEED)  # ~15% cal
    train_df, cal_df, test_df = (
        train_df.reset_index(drop=True),
        cal_df.reset_index(drop=True),
        test_df.reset_index(drop=True),
    )

    # --- Setup Splits: (2) District-Held-Out Split (Unseen Districts) ---
    districts = sorted(df["District"].unique())
    rng = np.random.RandomState(SEED)
    shuffled_dist = list(districts)
    rng.shuffle(shuffled_dist)
    n_held_out = max(2, int(len(districts) * 0.20))
    held_out_dist = set(shuffled_dist[:n_held_out])
    train_dist = set(shuffled_dist[n_held_out:])

    dist_full_tr = df[df["District"].isin(train_dist)].reset_index(drop=True)
    dist_test_df = df[df["District"].isin(held_out_dist)].reset_index(drop=True)
    dist_train_df, dist_cal_df = train_test_split(dist_full_tr, test_size=0.20, random_state=SEED)
    dist_train_df, dist_cal_df = dist_train_df.reset_index(drop=True), dist_cal_df.reset_index(drop=True)

    experiments = [
        ("random_test", train_df, cal_df, test_df),
        ("district_held_out", dist_train_df, dist_cal_df, dist_test_df),
    ]

    model_comp_rows = []
    conformal_comp_rows = []

    for split_name, tr_d, cal_d, te_d in experiments:
        print(f"\n=======================================================")
        print(f"Running Split: {split_name} (Train={len(tr_d)}, Cal={len(cal_d)}, Test={len(te_d)})")
        print(f"=======================================================")

        # ---------------------------------------------------------------------
        # A. Fit Mean/Median Baseline
        # ---------------------------------------------------------------------
        print("  Fitting Hierarchical Median Baseline...")
        baseline_models = {}
        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            valid = tr_d[col].notna() & (tr_d[col] > 0)
            bm = HierarchicalMedianBaseline()
            bm.fit(tr_d.loc[valid, tree_feats], tr_d.loc[valid, col])
            baseline_models[t] = bm

            # Evaluate on Test
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                p_te = bm.predict(te_d.loc[te_valid, tree_feats])
                mae = float(mean_absolute_error(y_te, p_te))
                rmse = float(mean_squared_error(y_te, p_te) ** 0.5)
                r2 = float(r2_score(y_te, p_te)) if len(y_te) > 2 else np.nan
                mape = float(np.mean(np.abs(y_te - p_te) / np.maximum(y_te, 1e-6)) * 100)
                model_comp_rows.append(
                    {
                        "split": split_name,
                        "model": "Mean/Median Baseline",
                        "target": col,
                        "MAE": round(mae, 4),
                        "RMSE": round(rmse, 4),
                        "R2": round(r2, 4) if not np.isnan(r2) else np.nan,
                        "MAPE": round(mape, 2),
                        "n": int(te_valid.sum()),
                    }
                )

        # ---------------------------------------------------------------------
        # B. Fit Existing Tree Models (Ridge, RF, HistGB with validation selection)
        # ---------------------------------------------------------------------
        print("  Fitting Existing Tree Models...")
        best_trees = {}
        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            valid = tr_d[col].notna() & (tr_d[col] > 0)
            cal_valid = cal_d[col].notna() & (cal_d[col] > 0)

            cands = build_tree_candidates(CAT_COLS, ["Year"])
            best_cand_name = None
            best_cand_mae = float("inf")
            best_cand_pipe = None

            is_log = col == "Wage_rate"
            for cname, pipe in cands.items():
                m = LogTargetWrapper(pipe) if is_log else pipe
                m.fit(tr_d.loc[valid, tree_feats], tr_d.loc[valid, col])
                if cal_valid.sum() > 0:
                    val_p = m.predict(cal_d.loc[cal_valid, tree_feats])
                    val_mae = mean_absolute_error(cal_d.loc[cal_valid, col].values, val_p)
                else:
                    val_mae = 0
                if val_mae < best_cand_mae:
                    best_cand_mae = val_mae
                    best_cand_name = cname
                    best_cand_pipe = m

            best_trees[t] = best_cand_pipe

            # Evaluate on Test
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                p_te = best_cand_pipe.predict(te_d.loc[te_valid, tree_feats])
                mae = float(mean_absolute_error(y_te, p_te))
                rmse = float(mean_squared_error(y_te, p_te) ** 0.5)
                r2 = float(r2_score(y_te, p_te)) if len(y_te) > 2 else np.nan
                mape = float(np.mean(np.abs(y_te - p_te) / np.maximum(y_te, 1e-6)) * 100)
                model_comp_rows.append(
                    {
                        "split": split_name,
                        "model": f"Tree ({best_cand_name})",
                        "target": col,
                        "MAE": round(mae, 4),
                        "RMSE": round(rmse, 4),
                        "R2": round(r2, 4) if not np.isnan(r2) else np.nan,
                        "MAPE": round(mape, 2),
                        "n": int(te_valid.sum()),
                    }
                )

        # Tree Split Conformal Calibration
        tree_conformal_q = calibrate_tree_conformal(best_trees, cal_d, tree_feats, alpha=0.10)
        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                p_te = best_trees[t].predict(te_d.loc[te_valid, tree_feats])
                # Uncalibrated (heuristic +/- 1.645 * residual std)
                cal_v = cal_d[col].notna() & (cal_d[col] > 0)
                std_res = (
                    np.std(cal_d.loc[cal_v, col].values - best_trees[t].predict(cal_d.loc[cal_v, tree_feats]))
                    if cal_v.sum() > 2
                    else 10.0
                )
                raw_hw = 1.645 * std_res
                cov_raw = float(np.mean((y_te >= p_te - raw_hw) & (y_te <= p_te + raw_hw)))

                # Conformal calibrated
                q_conf = tree_conformal_q[t]
                cov_conf = float(np.mean((y_te >= p_te - q_conf) & (y_te <= p_te + q_conf)))

                conformal_comp_rows.append(
                    {
                        "split": split_name,
                        "method": "Tree (Best Model)",
                        "target": col,
                        "coverage_before": round(cov_raw, 4),
                        "width_before": round(2 * raw_hw, 4),
                        "coverage_after_conformal": round(cov_conf, 4),
                        "width_after_conformal": round(2 * q_conf, 4),
                        "n": int(te_valid.sum()),
                    }
                )

        # ---------------------------------------------------------------------
        # C. Fit Flat One-Hot MLP Baseline
        # ---------------------------------------------------------------------
        print("  Fitting Flat MLP Baseline...")
        ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        ohe.fit(tr_d[CAT_COLS])
        mlp_scaler = StandardScaler()
        mlp_scaler.fit(tr_d[NUM_COLS].values)
        task_w = compute_task_weights(tr_d)

        flat_mlp = train_flat_mlp(tr_d, cal_d, ohe, mlp_scaler, task_w, epochs=100)
        flat_mlp.eval()
        with torch.no_grad():
            x_te_flat = torch.tensor(
                np.hstack([ohe.transform(te_d[CAT_COLS]), mlp_scaler.transform(te_d[NUM_COLS].values)]),
                dtype=torch.float32,
            )
            flat_preds = flat_mlp(x_te_flat)

        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                raw_p = flat_preds[t].numpy()[te_valid].squeeze(-1)
                p_te = inverse_transform_target(t, raw_p)
                mae = float(mean_absolute_error(y_te, p_te))
                rmse = float(mean_squared_error(y_te, p_te) ** 0.5)
                r2 = float(r2_score(y_te, p_te)) if len(y_te) > 2 else np.nan
                mape = float(np.mean(np.abs(y_te - p_te) / np.maximum(y_te, 1e-6)) * 100)
                model_comp_rows.append(
                    {
                        "split": split_name,
                        "model": "MLP Baseline (Flat OHE)",
                        "target": col,
                        "MAE": round(mae, 4),
                        "RMSE": round(rmse, 4),
                        "R2": round(r2, 4) if not np.isnan(r2) else np.nan,
                        "MAPE": round(mape, 2),
                        "n": int(te_valid.sum()),
                    }
                )

        # ---------------------------------------------------------------------
        # D. Fit Multi-Task Embedding Network (Single Model)
        # ---------------------------------------------------------------------
        print("  Fitting Multi-Task Embedding Network (Single Model)...")
        encoders, emb_dims = build_encoders(tr_d)
        dl_scaler = StandardScaler()
        dl_scaler.fit(tr_d[NUM_COLS].values)

        single_dl = train_single_dl_model(
            tr_d, cal_d, encoders, emb_dims, dl_scaler, task_w, seed=SEED, epochs=120
        )
        single_dl.eval()

        # Evaluate Single DL on Test
        x_cat_te = encode_cats(te_d, encoders)
        x_num_te = torch.tensor(dl_scaler.transform(te_d[NUM_COLS].values), dtype=torch.float32)
        with torch.no_grad():
            dl_preds_te = single_dl(x_cat_te, x_num_te)

        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                q50_te = inverse_transform_target(t, dl_preds_te[t].numpy()[te_valid, 1])
                mae = float(mean_absolute_error(y_te, q50_te))
                rmse = float(mean_squared_error(y_te, q50_te) ** 0.5)
                r2 = float(r2_score(y_te, q50_te)) if len(y_te) > 2 else np.nan
                mape = float(np.mean(np.abs(y_te - q50_te) / np.maximum(y_te, 1e-6)) * 100)
                model_comp_rows.append(
                    {
                        "split": split_name,
                        "model": "Multi-Task Embedding Network",
                        "target": col,
                        "MAE": round(mae, 4),
                        "RMSE": round(rmse, 4),
                        "R2": round(r2, 4) if not np.isnan(r2) else np.nan,
                        "MAPE": round(mape, 2),
                        "n": int(te_valid.sum()),
                    }
                )

        # Evaluate CQR on Single DL Model
        x_cat_cal = encode_cats(cal_d, encoders)
        x_num_cal = torch.tensor(dl_scaler.transform(cal_d[NUM_COLS].values), dtype=torch.float32)
        with torch.no_grad():
            dl_preds_cal = single_dl(x_cat_cal, x_num_cal)
            cal_pred_dict = {t: dl_preds_cal[t].numpy() for t in TARGETS}

        cqr_q_single = calibrate_cqr(cal_pred_dict, cal_d, alpha=0.10)

        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                raw_te = dl_preds_te[t].numpy()[te_valid]

                # Before CQR (raw quantile output [q05, q95])
                q_raw = inverse_transform_target(t, raw_te)
                cov_before = float(np.mean((y_te >= q_raw[:, 0]) & (y_te <= q_raw[:, 2])))
                w_before = float(np.mean(q_raw[:, 2] - q_raw[:, 0]))

                # After CQR
                q05_cqr, _, q95_cqr = apply_cqr(raw_te, t, cqr_q_single[t])
                cov_after = float(np.mean((y_te >= q05_cqr) & (y_te <= q95_cqr)))
                w_after = float(np.mean(q95_cqr - q05_cqr))

                conformal_comp_rows.append(
                    {
                        "split": split_name,
                        "method": "DL Multi-Task (Single Model + CQR)",
                        "target": col,
                        "coverage_before": round(cov_before, 4),
                        "width_before": round(w_before, 4),
                        "coverage_after_conformal": round(cov_after, 4),
                        "width_after_conformal": round(w_after, 4),
                        "n": int(te_valid.sum()),
                    }
                )

        # ---------------------------------------------------------------------
        # E. 5-Model Deep Ensemble + CQR
        # ---------------------------------------------------------------------
        print("  Fitting 5-Model Deep Ensemble...")
        ensemble_models = train_deep_ensemble(
            tr_d, cal_d, encoders, emb_dims, dl_scaler, task_w, seeds=[42, 43, 44, 45, 46]
        )
        ens_preds_cal = predict_ensemble(ensemble_models, cal_d, encoders, dl_scaler)
        ens_preds_te = predict_ensemble(ensemble_models, te_d, encoders, dl_scaler)

        cqr_q_ens = calibrate_cqr(ens_preds_cal, cal_d, alpha=0.10)

        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                raw_te = ens_preds_te[t][te_valid]

                # Before CQR
                q_raw = inverse_transform_target(t, raw_te)
                cov_before = float(np.mean((y_te >= q_raw[:, 0]) & (y_te <= q_raw[:, 2])))
                w_before = float(np.mean(q_raw[:, 2] - q_raw[:, 0]))

                # After CQR
                q05_cqr, _, q95_cqr = apply_cqr(raw_te, t, cqr_q_ens[t])
                cov_after = float(np.mean((y_te >= q05_cqr) & (y_te <= q95_cqr)))
                w_after = float(np.mean(q95_cqr - q05_cqr))

                conformal_comp_rows.append(
                    {
                        "split": split_name,
                        "method": "5-Model Deep Ensemble + CQR",
                        "target": col,
                        "coverage_before": round(cov_before, 4),
                        "width_before": round(w_before, 4),
                        "coverage_after_conformal": round(cov_after, 4),
                        "width_after_conformal": round(w_after, 4),
                        "n": int(te_valid.sum()),
                    }
                )

        # ---------------------------------------------------------------------
        # F. Monte Carlo (MC) Dropout Evaluation
        # ---------------------------------------------------------------------
        print("  Evaluating MC Dropout (T=30 forward passes)...")
        mc_preds_cal = predict_mc_dropout(single_dl, cal_d, encoders, dl_scaler, T=30)
        mc_preds_te = predict_mc_dropout(single_dl, te_d, encoders, dl_scaler, T=30)
        cqr_q_mc = calibrate_cqr(mc_preds_cal, cal_d, alpha=0.10)

        for t in TARGETS:
            col = TARGET_COL_MAP[t]
            te_valid = te_d[col].notna() & (te_d[col] > 0)
            if te_valid.sum() > 0:
                y_te = te_d.loc[te_valid, col].values
                raw_te = mc_preds_te[t][te_valid]

                q_raw = inverse_transform_target(t, raw_te)
                cov_before = float(np.mean((y_te >= q_raw[:, 0]) & (y_te <= q_raw[:, 2])))
                w_before = float(np.mean(q_raw[:, 2] - q_raw[:, 0]))

                q05_cqr, _, q95_cqr = apply_cqr(raw_te, t, cqr_q_mc[t])
                cov_after = float(np.mean((y_te >= q05_cqr) & (y_te <= q95_cqr)))
                w_after = float(np.mean(q95_cqr - q05_cqr))

                conformal_comp_rows.append(
                    {
                        "split": split_name,
                        "method": "MC Dropout (T=30) + CQR",
                        "target": col,
                        "coverage_before": round(cov_before, 4),
                        "width_before": round(w_before, 4),
                        "coverage_after_conformal": round(cov_after, 4),
                        "width_after_conformal": round(w_after, 4),
                        "n": int(te_valid.sum()),
                    }
                )

    # -------------------------------------------------------------------------
    # 6. Save DataFrames & Generate Publication-Quality Plots
    # -------------------------------------------------------------------------
    model_df = pd.DataFrame(model_comp_rows)
    conformal_df = pd.DataFrame(conformal_comp_rows)

    model_csv = OUTPUT_DIR / "model_comparison.csv"
    conformal_csv = OUTPUT_DIR / "conformal_coverage_comparison.csv"
    model_df.to_csv(model_csv, index=False)
    conformal_df.to_csv(conformal_csv, index=False)
    print(f"\nWrote model comparison table to {model_csv}")
    print(f"Wrote conformal coverage comparison to {conformal_csv}")

    # Generate Model Comparison Bar Chart
    generate_model_comparison_plot(model_df)

    # Generate Conformal Calibration Bar Chart
    generate_conformal_comparison_plot(conformal_df)

    # Print summary tables
    pd.set_option("display.width", 160)
    print("\n=== Summary Table: Model Comparison (outputs/model_comparison.csv) ===")
    print(model_df.to_string(index=False))

    print("\n=== Summary Table: Conformal Coverage Before vs After (outputs/conformal_coverage_comparison.csv) ===")
    print(conformal_df.to_string(index=False))


def generate_model_comparison_plot(df):
    """Generates clean grouped bar chart comparing MAE across model families."""
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=False)

    splits = ["random_test", "district_held_out"]
    titles = ["Random Split Test Set", "Unseen Districts (Held-Out)"]
    palette = ["#94a3b8", "#38bdf8", "#fbbf24", "#10b981"]

    for idx, (split_name, title) in enumerate(zip(splits, titles)):
        sub = df[df["split"] == split_name].copy()
        # Exclude Wage_rate from primary plot or plot normalized MAE so scales don't crush fertilizer
        sub_no_wage = sub[sub["target"] != "Wage_rate"].copy()
        pivot_mae = sub_no_wage.pivot(index="target", columns="model", values="MAE")

        ax = axes[idx]
        pivot_mae.plot(kind="bar", ax=ax, color=palette[: len(pivot_mae.columns)], width=0.82)
        ax.set_title(f"Model Comparison (MAE) — {title}", fontsize=13, fontweight="bold", pad=10)
        ax.set_ylabel("MAE (kg/acre or days/acre)", fontsize=11)
        ax.set_xlabel("Target", fontsize=11)
        ax.tick_params(axis="x", rotation=25)
        ax.legend(title="Model Family", fontsize=9, title_fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.7)

    plt.tight_layout()
    plot_path = OUTPUT_DIR / "model_comparison.png"
    plt.savefig(plot_path, dpi=200)
    plt.close()
    print(f"Saved bar chart plot to {plot_path}")


def generate_conformal_comparison_plot(df):
    """Generates comparison bar chart showing 90% coverage before vs after conformal calibration."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6), sharey=True)

    splits = ["random_test", "district_held_out"]
    titles = ["Random Split Test Set", "Unseen Districts (Held-Out)"]

    for idx, (split_name, title) in enumerate(zip(splits, titles)):
        sub = df[(df["split"] == split_name) & (df["method"] == "5-Model Deep Ensemble + CQR")].copy()
        ax = axes[idx]

        targets = sub["target"].values
        x = np.arange(len(targets))
        width = 0.35

        ax.bar(x - width / 2, sub["coverage_before"] * 100, width, label="Before CQR (Raw Quantiles)", color="#f87171")
        ax.bar(x + width / 2, sub["coverage_after_conformal"] * 100, width, label="After CQR Calibration", color="#10b981")

        ax.axhline(90, color="#1e293b", linestyle="--", linewidth=1.5, label="Nominal 90% Target")
        ax.set_title(f"90% Interval Coverage — {title}", fontsize=13, fontweight="bold", pad=10)
        ax.set_ylabel("Empirical Coverage (%)", fontsize=11)
        ax.set_xticks(x)
        ax.set_xticklabels(targets, rotation=25)
        ax.set_ylim(0, 105)
        ax.legend(loc="lower right", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.7)

    plt.tight_layout()
    cov_plot_path = OUTPUT_DIR / "conformal_coverage_comparison.png"
    plt.savefig(cov_plot_path, dpi=200)
    plt.close()
    print(f"Saved conformal coverage plot to {cov_plot_path}")


if __name__ == "__main__":
    run_benchmark()
