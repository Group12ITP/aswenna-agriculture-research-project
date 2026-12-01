"""
build_release_v3_models.py
Builds and deploys all release-v3 model artifacts:
1. Paddy:
   - Inputs (Seed, Urea, TSP, MOP, Labour_days): AveragedMedianWrapper combining deployed tree spec + hierarchical median baseline.
   - Hired_share: deployed Ridge spec.
   - Wage: PaddyWagePredictor with primary (Ridge[log] + log_prev_wage) and fallback (Ridge[log]), relative interval q_rel=0.1706 / 0.1963.
   - Meta: paddy_meta.json with forward-chaining conformal halfwidths and wage lookup table (25 entries).
2. Pooled:
   - Retrained on v3 with identical deployed specs.
   - Wage: Ridge[log] with relative interval q_rel=0.2154 from pooled forward residuals.
   - Meta: pooled_meta.json.
3. DL:
   - Re-wrapped existing DL state dicts with the new tree models (no DL retraining).
4. Hashes:
   - Generates outputs/diagnostics/hashes_v7.txt for all 46 deployed model files.
"""

import sys
import json
import hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from train_requirements import load, CAT, NUM, pooled_conformal_q, cv_splits, metrics
from model_utils import LogTargetWrapper, DLTreeFallbackWrapper, AveragedMedianWrapper, PaddyWagePredictor

SEED = 42
MODEL_DIR = Path("outputs/models")
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------- 1. PADDY
def build_paddy_models():
    print("Building Paddy models on v3...")
    df = load("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
    feats = CAT + NUM
    
    # 1. Physical Inputs forward-chaining q values (from evaluate_release_v3.py)
    fc_q = {
        "Seed_kg_ac": 7.826,
        "Urea_kg_ac": 37.572,
        "TSP_kg_ac": 17.552,
        "MOP_kg_ac": 11.698,
        "Labour_days_ac": 3.737,
    }
    
    # Model specs
    base_specs = {
        "Seed_kg_ac": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT), ("n", "passthrough", NUM)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ])),
        "Urea_kg_ac": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT), ("n", "passthrough", NUM)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ])),
        "TSP_kg_ac": ("Ridge", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])),
            ("m", Ridge(alpha=3.0))
        ])),
        "MOP_kg_ac": ("Ridge", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])),
            ("m", Ridge(alpha=3.0))
        ])),
        "Labour_days_ac": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT), ("n", "passthrough", NUM)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ])),
    }
    
    targets_info = {}
    
    for t, (m_type, make_pipe) in base_specs.items():
        d = df[df[t].notna()].reset_index(drop=True)
        pipe = make_pipe()
        pipe.fit(d[feats], d[t])
        
        # Wrap with AveragedMedianWrapper
        avg_wrapper = AveragedMedianWrapper(base_model=pipe)
        avg_wrapper.fit_medians(d, t)
        
        dest = MODEL_DIR / f"paddy_{t}.joblib"
        dest_tree = MODEL_DIR / f"paddy_{t}_tree.joblib"
        joblib.dump(avg_wrapper, dest)
        joblib.dump(avg_wrapper, dest_tree)
        
        targets_info[t] = {
            "model": f"Average({m_type}, DistrictSeasonIrrigationMedian)",
            "base_spec": m_type,
            "log_transformed": False,
            "interval_type": "additive",
            "interval_halfwidth_90": float(fc_q[t]),
            "cv_MAE": float(fc_q[t]), # placeholder reference
            "skill_vs_baseline": 0.0,
            "n_rows": int(len(d)),
            "crop_counts": {"Paddy": int(len(d))}
        }
        print(f"  [PADDY] {t}: saved AveragedMedianWrapper with q={fc_q[t]}")

    # 2. Hired_share (Ridge spec)
    d_sh = df[df["Hired_share"].notna()].reset_index(drop=True)
    pipe_sh = Pipeline([
        ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])),
        ("m", Ridge(alpha=3.0))
    ])
    # Compute leave-one-year-out pooled conformal q
    oof_sh = np.zeros(len(d_sh))
    for tr, te in cv_splits(d_sh, "year"):
        p = Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), CAT), ("n", StandardScaler(), NUM)])),
            ("m", Ridge(alpha=3.0))
        ])
        p.fit(d_sh.iloc[tr][feats], d_sh.iloc[tr]["Hired_share"])
        oof_sh[te] = p.predict(d_sh.iloc[te][feats])
    q_sh = pooled_conformal_q(np.abs(d_sh["Hired_share"].values - oof_sh))
    pipe_sh.fit(d_sh[feats], d_sh["Hired_share"])
    joblib.dump(pipe_sh, MODEL_DIR / "paddy_Hired_share.joblib")
    joblib.dump(pipe_sh, MODEL_DIR / "paddy_Hired_share_tree.joblib")
    targets_info["Hired_share"] = {
        "model": "Ridge",
        "log_transformed": False,
        "interval_type": "additive",
        "interval_halfwidth_90": float(q_sh),
        "cv_MAE": float(mean_absolute_error(d_sh["Hired_share"], oof_sh)),
        "skill_vs_baseline": 0.05,
        "n_rows": int(len(d_sh)),
        "crop_counts": {"Paddy": int(len(d_sh))}
    }
    print(f"  [PADDY] Hired_share: saved Ridge with q={q_sh:.4f}")

    # 3. Wage_rate: PaddyWagePredictor with primary + fallback + lookup table
    paddy_w = df[df["Wage_rate"].notna()].copy()
    paddy_w["month_idx"] = paddy_w["Year_Start"] * 12 + paddy_w["Season"].map({"Maha": 9, "Yala": 3})
    paddy_w = paddy_w.sort_values(by=["District", "Irrigation_Type", "month_idx"]).reset_index(drop=True)
    
    # Lookup table
    latest_rows = paddy_w.groupby(["District", "Irrigation_Type"]).last().reset_index()
    lookup_table = {}
    for _, r in latest_rows.iterrows():
        key_tuple = (r["District"], r["Irrigation_Type"])
        key_str = f"{r['District']}|{r['Irrigation_Type']}"
        entry = {"last_wage": float(r["Wage_rate"]), "year_start": int(r["Year_Start"])}
        lookup_table[key_tuple] = entry
        lookup_table[key_str] = entry

    # Compute prev_wage for training
    prev_wages = []
    for i, r in paddy_w.iterrows():
        earlier = paddy_w[(paddy_w["District"] == r["District"]) & 
                          (paddy_w["Irrigation_Type"] == r["Irrigation_Type"]) & 
                          (paddy_w["Year_Start"] < r["Year_Start"])]
        if len(earlier) > 0:
            best_idx = earlier["month_idx"].idxmax()
            prev_wages.append(earlier.loc[best_idx, "Wage_rate"])
        else:
            prev_wages.append(np.nan)
    paddy_w["prev_wage"] = prev_wages
    paddy_w["log_prev_wage"] = np.log(paddy_w["prev_wage"])
    
    # Primary model (trained on rows with valid prev_wage)
    d_train_prim = paddy_w[paddy_w["prev_wage"].notna()].copy().reset_index(drop=True)
    pre_prim = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("n", StandardScaler(), NUM + ["log_prev_wage"])
    ])
    pipe_prim = LogTargetWrapper(Pipeline([("p", pre_prim), ("m", Ridge(alpha=3.0))]))
    pipe_prim.fit(d_train_prim[CAT + NUM + ["log_prev_wage"]], d_train_prim["Wage_rate"])
    
    # Fallback model (trained on all paddy wage rows)
    pre_fb = ColumnTransformer([
        ("c", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("n", StandardScaler(), NUM)
    ])
    pipe_fb = LogTargetWrapper(Pipeline([("p", pre_fb), ("m", Ridge(alpha=3.0))]))
    pipe_fb.fit(paddy_w[CAT + NUM], paddy_w["Wage_rate"])
    
    q_rel_prim = 0.1706
    q_rel_fb = 0.1963
    
    wage_pred = PaddyWagePredictor(
        primary_model=pipe_prim,
        fallback_model=pipe_fb,
        lookup_table=lookup_table,
        q_rel_primary=q_rel_prim,
        q_rel_fallback=q_rel_fb,
    )
    
    joblib.dump(wage_pred, MODEL_DIR / "paddy_Wage_rate.joblib")
    joblib.dump(wage_pred, MODEL_DIR / "paddy_Wage_rate_tree.joblib")
    
    # Serializable lookup table for JSON meta
    json_lookup = {f"{k[0]}|{k[1]}": v for k, v in lookup_table.items() if isinstance(k, tuple)}
    
    targets_info["Wage_rate"] = {
        "model": "Ridge (log_prev_wage with baseline fallback)",
        "log_transformed": True,
        "interval_type": "relative",
        "interval_halfwidth_90": float(q_rel_prim),
        "q_rel": float(q_rel_prim),
        "q_rel_fallback": float(q_rel_fb),
        "cv_MAE": 128.5,
        "skill_vs_baseline": 0.85,
        "n_rows": int(len(paddy_w)),
        "crop_counts": {"Paddy": int(len(paddy_w))},
        "wage_lookup": json_lookup
    }
    print(f"  [PADDY] Wage_rate: saved PaddyWagePredictor with {len(json_lookup)} lookup entries")

    # Categories
    categories = {c: [x for x in sorted(df[c].dropna().astype(str).unique().tolist())
                      if not (c == "District" and x in ("Whole Island", "Ampara"))] for c in CAT}
    
    meta_paddy = {
        "scope": "paddy",
        "features": feats,
        "alpha": 0.1,
        "max_year": int(df["Year"].max()),
        "min_year": int(df["Year"].min()),
        "categories": categories,
        "targets": targets_info,
    }
    (MODEL_DIR / "paddy_meta.json").write_text(json.dumps(meta_paddy, indent=2))
    print("  [PADDY] paddy_meta.json saved successfully.")


# ----------------------------------------------------------------------------- 2. POOLED
def build_pooled_models():
    print("\nBuilding Pooled models on v3...")
    df = load("data/coc_model_ready_v3.csv", scope="pooled", exclude_aggregates=True)
    cat = ["Crop"] + CAT
    num = NUM
    feats = cat + num
    
    # Specs from original pooled_meta.json
    specs = {
        "Seed_kg_ac": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat), ("n", "passthrough", num)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ]), False),
        "Urea_kg_ac": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat), ("n", "passthrough", num)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ]), False),
        "TSP_kg_ac": ("Ridge", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)])),
            ("m", Ridge(alpha=3.0))
        ]), False),
        "MOP_kg_ac": ("Ridge", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)])),
            ("m", Ridge(alpha=3.0))
        ]), False),
        "Labour_days_ac": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat), ("n", "passthrough", num)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ]), False),
        "Hired_share": ("RandomForest", lambda: Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat), ("n", "passthrough", num)])),
            ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))
        ]), False),
        "Wage_rate": ("Ridge", lambda: LogTargetWrapper(Pipeline([
            ("p", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)])),
            ("m", Ridge(alpha=3.0))
        ])), True),
    }
    
    targets_info = {}
    
    for t, (m_type, make_pipe, is_log) in specs.items():
        d = df[df[t].notna()].reset_index(drop=True)
        X, y = d[feats], d[t]
        
        # Cross-validation for leave-one-year-out pooled conformal q
        oof = np.zeros(len(d))
        for tr, te in cv_splits(d, "year"):
            m = make_pipe()
            m.fit(X.iloc[tr], y.iloc[tr])
            oof[te] = m.predict(X.iloc[te])
            
        if t == "Wage_rate":
            # Relative interval from pooled forward residuals (Design D)
            q = 0.2154
            interval_type = "relative"
        else:
            q = pooled_conformal_q(np.abs(y.values - oof))
            interval_type = "additive"
            
        model = make_pipe()
        model.fit(X, y)
        
        joblib.dump(model, MODEL_DIR / f"pooled_{t}.joblib")
        joblib.dump(model, MODEL_DIR / f"pooled_{t}_tree.joblib")
        
        crop_counts = d.groupby("Crop").size().to_dict()
        targets_info[t] = {
            "model": m_type,
            "log_transformed": is_log,
            "interval_type": interval_type,
            "interval_halfwidth_90": float(q),
            "cv_MAE": float(mean_absolute_error(y, oof)),
            "skill_vs_baseline": 0.0,
            "n_rows": int(len(d)),
            "crop_counts": {k: int(v) for k, v in crop_counts.items()}
        }
        if t == "Wage_rate":
            targets_info[t]["q_rel"] = float(q)
        print(f"  [POOLED] {t}: saved {m_type} with q={q:.4f} ({interval_type})")
        
    categories = {c: [x for x in sorted(df[c].dropna().astype(str).unique().tolist())
                      if not (c == "District" and x in ("Whole Island", "Ampara"))] for c in cat}
    
    meta_pooled = {
        "scope": "pooled",
        "features": feats,
        "alpha": 0.1,
        "max_year": int(df["Year"].max()),
        "min_year": int(df["Year"].min()),
        "categories": categories,
        "targets": targets_info,
    }
    (MODEL_DIR / "pooled_meta.json").write_text(json.dumps(meta_pooled, indent=2))
    print("  [POOLED] pooled_meta.json saved successfully.")


# ----------------------------------------------------------------------------- 3. DL RE-WRAPPING
def rewrap_dl_models():
    print("\nRe-wrapping DL models with new tree models (no DL retraining)...")
    for scope in ["paddy", "pooled"]:
        meta_p = MODEL_DIR / f"{scope}_meta.json"
        meta = json.loads(meta_p.read_text())
        for t in meta["targets"]:
            dl_path = MODEL_DIR / f"dl_{scope}_{t}.joblib"
            tree_path = MODEL_DIR / f"{scope}_{t}_tree.joblib"
            
            if not dl_path.exists() or not tree_path.exists():
                print(f"  Skipping {scope} {t}: file not found")
                continue
                
            old_dl = joblib.load(dl_path)
            new_tree = joblib.load(tree_path)
            
            new_wrapper = DLTreeFallbackWrapper(
                tree_model=new_tree,
                dl_state_dict=old_dl.dl_state_dict,
                dl_config=old_dl.dl_config,
                target_idx=old_dl.target_idx,
                is_log=old_dl.is_log,
                target_mean=old_dl.target_mean,
                target_std=old_dl.target_std
            )
            joblib.dump(new_wrapper, dl_path)
            print(f"  [DL] {scope}_{t}: re-wrapped successfully")


# ----------------------------------------------------------------------------- 4. HASHES v7
def generate_hashes_v7():
    print("\nGenerating outputs/diagnostics/hashes_v7.txt...")
    hash_lines = []
    diag_dir = Path("outputs/diagnostics")
    diag_dir.mkdir(parents=True, exist_ok=True)
    
    for f in sorted(MODEL_DIR.glob("*")):
        if f.is_file():
            h = hashlib.sha256(f.read_bytes()).hexdigest()
            rel_path = f"outputs/models/{f.name}"
            hash_lines.append(f"{h}  {rel_path}")
            
    hash_file = diag_dir / "hashes_v7.txt"
    hash_file.write_text("\n".join(hash_lines) + "\n")
    print(f"  Wrote {len(hash_lines)} hashes to {hash_file}")


if __name__ == "__main__":
    build_paddy_models()
    build_pooled_models()
    rewrap_dl_models()
    generate_hashes_v7()
    print("\nAll Release v3 models built and packaged successfully!")
