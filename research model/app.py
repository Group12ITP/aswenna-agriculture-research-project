"""
SO2 API - Pre-cultivation input requirement prediction.
Run:   uvicorn app:app --reload        (docs at http://127.0.0.1:8000/docs)
Needs: outputs/models/{paddy,pooled}_*.joblib and *_meta.json  (created by train_requirements.py)
"""
import functools
import json
import math
from pathlib import Path
from typing import Optional

import io
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

import pricing

from model_utils import LogTargetWrapper, AveragedMedianWrapper, PaddyWagePredictor


MODEL_DIR = Path(__file__).parent / "outputs" / "models"
DL_DIR = Path(__file__).parent / "quantile_dl" / "dl"
if not DL_DIR.exists():
    DL_DIR = Path(__file__).parent / "models" / "dl"
OUTPUT_DIR = Path(__file__).parent / "outputs"
WEB_DIR = Path(__file__).parent / "web"
LOW_DATA_ROWS = 15  # fewer training rows than this for a crop => low-confidence warning
WORKING_DAYS_NOTE = "workers_needed = ceil(total labour-days / working_days)"

app = FastAPI(title="SO2 Input Requirement Prediction API", version="0.1.0", docs_url=None)


@app.exception_handler(Exception)
async def unhandled(request, exc):
    """Return the error as JSON so it is visible in /docs instead of a bare 'Internal Server Error'."""
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=500, content={"error": type(exc).__name__, "message": str(exc)})

# ----------------------------------------------------------------------------- model stores
# STORE: scope -> {"meta": dict, "models": {target: tree-only pipeline}}
# DL_STORE: scope -> {"models": {target: DLTreeFallbackWrapper}, "meta": dict, "error": Optional[str]} (lazily loaded for model_type='dl')
STORE = {}
DL_STORE = {}
DL_CONFIG = None
DL_ENCODERS = None
DL_SCALER = None
DL_SINGLE_MODEL = None
DL_ENSEMBLE_MODELS = []


def _patch_njobs(pipeline_or_model, n_jobs=1):
    """Recursively set n_jobs=1 on any RandomForest/joblib-parallel estimator inside a pipeline.
    This avoids the per-call multiprocessing pool spin-up/teardown cost (~270 ms on Windows)
    that dominates API latency. Single-threaded prediction is fast enough here since inputs
    are tiny (1 row) and predictions take <1 ms of actual computation.
    """
    try:
        from sklearn.pipeline import Pipeline
        from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
        obj = pipeline_or_model
        # Walk pipeline steps
        if isinstance(obj, Pipeline):
            for _, step in obj.steps:
                _patch_njobs(step, n_jobs)
        # Patch any RF estimator
        if hasattr(obj, "n_jobs") and isinstance(obj, (RandomForestRegressor, RandomForestClassifier)):
            obj.n_jobs = n_jobs
        # Also patch estimators inside ColumnTransformer
        if hasattr(obj, "transformers"):
            for _, trans, _ in obj.transformers:
                _patch_njobs(trans, n_jobs)
        if hasattr(obj, "base_model"):
            _patch_njobs(obj.base_model, n_jobs)
        if hasattr(obj, "tree_model"):
            _patch_njobs(obj.tree_model, n_jobs)
        if hasattr(obj, "primary_model"):
            _patch_njobs(obj.primary_model, n_jobs)
        if hasattr(obj, "fallback_model"):
            _patch_njobs(obj.fallback_model, n_jobs)
    except Exception:
        pass


def load_store():
    for scope in ("paddy", "pooled"):
        meta_path = MODEL_DIR / f"{scope}_meta.json"
        if not meta_path.exists():
            continue
        meta = json.loads(meta_path.read_text())
        missing = [k for k in ("scope", "categories", "min_year", "max_year", "features") if k not in meta]
        missing += [f"{t}.crop_counts" for t, v in meta.get("targets", {}).items() if "crop_counts" not in v]
        if missing:
            raise RuntimeError(
                f"{meta_path.name} is from an older train_requirements.py (missing: {', '.join(missing[:4])}). "
                "Replace train_requirements.py with the latest version and re-run it for BOTH scopes:\n"
                "  python train_requirements.py --csv coc_model_ready.csv --scope paddy\n"
                "  python train_requirements.py --csv coc_model_ready.csv --scope pooled")
        models = {}
        for t in meta["targets"]:
            # Prefer _tree.joblib (plain tree, no torch dependency); fall back to legacy name
            tree_f = MODEL_DIR / f"{scope}_{t}_tree.joblib"
            legacy_f = MODEL_DIR / f"{scope}_{t}.joblib"
            f = tree_f if tree_f.exists() else legacy_f
            if f.exists():
                m = joblib.load(f)
                _patch_njobs(m)   # force single-threaded predict (eliminates pool overhead)
                models[t] = m
        STORE[scope] = {"meta": meta, "models": models}
    if not STORE:
        raise RuntimeError(f"No models found in {MODEL_DIR}. Run train_requirements.py first.")


def _ensure_dl_store(scope):
    """Lazily load LOYO DL wrapper models and DL-specific halfwidths for a scope. Cached once per scope."""
    if scope in DL_STORE:
        return DL_STORE[scope]
    entry = {"models": {}, "meta": {}, "error": None}
    DL_STORE[scope] = entry

    if scope not in STORE:
        entry["error"] = f"scope '{scope}' not in store"
        return entry

    meta = STORE[scope]["meta"]
    # Load DL-specific halfwidths once from dl_{scope}_meta.json
    dl_meta_path = MODEL_DIR / f"dl_{scope}_meta.json"
    if dl_meta_path.exists():
        try:
            entry["meta"] = json.loads(dl_meta_path.read_text()).get("targets", {})
        except Exception as e:
            entry["error"] = f"failed to parse dl_{scope}_meta.json: {e}"
    else:
        entry["error"] = f"dl_{scope}_meta.json not found"

    for t in meta["targets"]:
        dl_f = MODEL_DIR / f"dl_{scope}_{t}.joblib"
        if dl_f.exists():
            try:
                m = joblib.load(dl_f)
                _patch_njobs(m)
                entry["models"][t] = m
            except Exception as e:
                if not entry["error"]:
                    entry["error"] = f"failed to load dl_{scope}_{t}.joblib: {e}"
        else:
            if not entry["error"]:
                entry["error"] = f"dl_{scope}_{t}.joblib not found"
    return entry


def load_dl_artifacts():
    """Load deep learning single model and deep ensemble artifacts at startup for quantile predictions."""
    global DL_CONFIG, DL_ENCODERS, DL_SCALER, DL_SINGLE_MODEL, DL_ENSEMBLE_MODELS
    try:
        import torch
        try:
            from train_dl_quantile import MultiTaskQuantileTabularNet
        except ImportError:
            from train_dl import MultiTaskQuantileTabularNet

        cfg_path = DL_DIR / "config.json"
        enc_path = DL_DIR / "encoders.joblib"
        scl_path = DL_DIR / "scaler.joblib"
        model_path = DL_DIR / "model.pt"
        ens_path = DL_DIR / "ensemble.pt"

        if not (cfg_path.exists() and enc_path.exists() and scl_path.exists()):
            return

        DL_CONFIG = json.loads(cfg_path.read_text())
        DL_ENCODERS = joblib.load(enc_path)
        DL_SCALER = joblib.load(scl_path)

        if model_path.exists():
            single_m = MultiTaskQuantileTabularNet(
                DL_CONFIG["emb_dims"],
                len(DL_CONFIG["num_cols"]),
                DL_CONFIG["target_names"],
                DL_CONFIG["hidden_dims"],
            )
            single_m.load_state_dict(torch.load(model_path, weights_only=True, map_location="cpu"))
            single_m.eval()
            DL_SINGLE_MODEL = single_m

        if ens_path.exists():
            ens_weights = torch.load(ens_path, weights_only=False, map_location="cpu")
            DL_ENSEMBLE_MODELS = []
            for _, state_dict in ens_weights.items():
                m = MultiTaskQuantileTabularNet(
                    DL_CONFIG["emb_dims"],
                    len(DL_CONFIG["num_cols"]),
                    DL_CONFIG["target_names"],
                    DL_CONFIG["hidden_dims"],
                )
                m.load_state_dict(state_dict)
                m.eval()
                DL_ENSEMBLE_MODELS.append(m)
    except Exception as e:
        print(f"Warning: Failed to load DL quantile artifacts at startup: {e}")


load_store()
load_dl_artifacts()


def infer_dl_quantile(crop: str, district: str, season: str, irrigation: str, year: float, model_type: str = "dl_quantile"):
    """Run forward pass for quantile DL single model or ensemble across all multi-task targets."""
    if model_type == "dl_quantile" and DL_SINGLE_MODEL is None:
        return {}
    if model_type == "ensemble" and not DL_ENSEMBLE_MODELS:
        return {}

    try:
        import torch
        try:
            from train_dl_quantile import TARGET_COL_MAP, inverse_transform_target
        except ImportError:
            from train_dl import TARGET_COL_MAP, inverse_transform_target

        def _encode_val(vocab, val):
            if not val:
                return 0
            val_str = str(val).strip()
            if val_str in vocab:
                return vocab[val_str]
            for k, v in vocab.items():
                if k.lower() == val_str.lower():
                    return v
            return 0

        x_cat = {
            "Crop": torch.tensor([_encode_val(DL_ENCODERS["Crop"], crop)], dtype=torch.long),
            "District": torch.tensor([_encode_val(DL_ENCODERS["District"], district)], dtype=torch.long),
            "Season": torch.tensor([_encode_val(DL_ENCODERS["Season"], season)], dtype=torch.long),
            "Irrigation_Type": torch.tensor([_encode_val(DL_ENCODERS["Irrigation_Type"], irrigation)], dtype=torch.long),
        }
        x_num = torch.tensor(DL_SCALER.transform([[1.0, float(year)]]), dtype=torch.float32)

        with torch.no_grad():
            if model_type == "ensemble":
                all_preds = [m(x_cat, x_num) for m in DL_ENSEMBLE_MODELS]
                preds = {}
                for t in DL_CONFIG["target_names"]:
                    preds[t] = torch.stack([p[t] for p in all_preds], dim=0).mean(dim=0)
            else:
                preds = DL_SINGLE_MODEL(x_cat, x_num)

        out = {}
        for t in DL_CONFIG["target_names"]:
            raw = preds[t].numpy()[0]  # shape (3,): [q05, q50, q95]
            inv = inverse_transform_target(t, raw)
            col = TARGET_COL_MAP[t]
            # inv[0] is lo (q05), inv[1] is p (q50), inv[2] is hi (q95)
            out[col] = (float(inv[1]), float(inv[0]), float(inv[2]))
        return out
    except Exception as e:
        print(f"DL quantile inference error: {e}")
        return {}


# ----------------------------------------------------------------------------- schemas
class RequirementRequest(BaseModel):
    crop: str = Field(..., examples=["Paddy"])
    district: str = Field(..., examples=["Anuradhapura"])
    season: str = Field(..., examples=["Maha"])
    irrigation: str = Field("Unspecified", examples=["Irrigated"])
    area_acres: float = Field(1.0, gt=0, le=500)
    year: Optional[int] = Field(None, description="Cultivation year. Default: latest year in training data.")
    working_days: Optional[int] = Field(None, gt=0, description="Days available to finish the work (workforce calculation).")
    seed_unit_price: Optional[float] = Field(None, ge=0, description="Rs per kg (optional, enables seed cost)")
    urea_unit_price: Optional[float] = Field(None, ge=0, description="Rs per kg")
    tsp_unit_price: Optional[float] = Field(None, ge=0, description="Rs per kg")
    mop_unit_price: Optional[float] = Field(None, ge=0, description="Rs per kg")
    model: Optional[str] = Field("tree", description="Model selector: 'tree' (default), 'dl', 'dl_quantile', or 'ensemble'")
    model_type: Optional[str] = Field(None, description="Model selector alias for 'model'")


# ----------------------------------------------------------------------------- helpers
def pick_scope(crop: str):
    """Paddy has its own model; every other crop uses the pooled model."""
    if crop.strip().lower() == "paddy" and "paddy" in STORE:
        return "paddy"
    if "pooled" in STORE:
        return "pooled"
    return next(iter(STORE))


def pred_range(store, target, row, dl_preds=None, lo_clip=0.0, hi_clip=None, model="tree", scope=None, fallback_collector=None):
    model_choice = str(model).strip().lower()

    if model_choice == "dl":
        dl_entry = _ensure_dl_store(scope) if scope else {}
        dl_models = dl_entry.get("models", {})
        dl_hw = dl_entry.get("meta", {}).get(target, {}).get("interval_halfwidth_90", None)

        if target in dl_models:
            m = dl_models[target]
            q = dl_hw if dl_hw is not None else store["meta"]["targets"][target]["interval_halfwidth_90"]
            try:
                import torch
                if hasattr(m, "_init_dl") and getattr(m, "_dl_model", None) is None:
                    if not m._init_dl():
                        raise RuntimeError("Failed to initialize PyTorch DL weights")
                preds = m.predict(row, use_dl=True)
                p = float(preds[0])
            except Exception as e:
                if fallback_collector is not None:
                    fallback_collector.append(f"DL predict failed on {target}: {e}")
                m = store["models"][target]
                q = store["meta"]["targets"][target]["interval_halfwidth_90"]
                p = float(m.predict(row)[0])
        else:
            reason = dl_entry.get("error") or f"dl_{scope}_{target}.joblib not found"
            if fallback_collector is not None:
                fallback_collector.append(reason)
            m = store["models"][target]
            q = store["meta"]["targets"][target]["interval_halfwidth_90"]
            p = float(m.predict(row)[0])

    elif model_choice in ("dl_quantile", "ensemble"):
        if dl_preds and target in dl_preds:
            p, lo, hi = dl_preds[target]
            lo, p = max(lo_clip, lo), max(lo_clip, p)
            if hi_clip is not None:
                lo, p, hi = min(lo, hi_clip), min(p, hi_clip), min(hi, hi_clip)
            return p, lo, hi
        else:
            # Target not modeled by quantile net (e.g. Hired_share); use tree model for this target
            if not dl_preds and fallback_collector is not None:
                fallback_collector.append(f"{model_choice} artifacts not available")
            m = store["models"][target]
            q = store["meta"]["targets"][target]["interval_halfwidth_90"]
            p = float(m.predict(row)[0])
    else:
        # Default: pure tree model path
        m = store["models"][target]
        q = store["meta"]["targets"][target]["interval_halfwidth_90"]
        if target == "Wage_rate" and hasattr(m, "get_q_rel"):
            d = row["District"].iloc[0] if hasattr(row, "iloc") else (row.get("District") if isinstance(row, dict) else row["District"])
            irr = row["Irrigation_Type"].iloc[0] if hasattr(row, "iloc") else (row.get("Irrigation_Type") if isinstance(row, dict) else row["Irrigation_Type"])
            q = m.get_q_rel(d, irr)
        p = float(m.predict(row)[0])

    tgt_meta = store["meta"]["targets"].get(target, {})
    if (tgt_meta.get("interval_type") == "relative" or target == "Wage_rate") and model_choice != "dl":
        lo = p * math.exp(-q)
        hi = p * math.exp(q)
    else:
        lo = p - q
        hi = p + q
    lo, p = max(lo_clip, lo), max(lo_clip, p)
    if hi_clip is not None:
        lo, p, hi = min(lo, hi_clip), min(p, hi_clip), min(hi, hi_clip)
    return p, lo, hi


def block(p, lo, hi, area, nd=1):
    return {
        "per_acre": {"value": round(p, nd), "low": round(lo, nd), "high": round(hi, nd)},
        "total": {"value": round(p * area, nd), "low": round(lo * area, nd), "high": round(hi * area, nd)},
    }


def cost(blk, price):
    if price is None:
        return None
    t = blk["total"]
    return {"value": round(t["value"] * price), "low": round(t["low"] * price), "high": round(t["high"] * price)}


def target_warnings(store, target, crop, label):
    info = store["meta"]["targets"].get(target)
    if info is None or target not in store["models"]:
        return None, [f"{label}: no model available."]
    n = info["crop_counts"].get(crop, info["crop_counts"].get(crop.title(), 0))
    if n == 0 and store["meta"]["scope"] == "pooled":
        return None, [f"{label}: no training data for {crop}; not predicted."]
    if n < LOW_DATA_ROWS:
        return True, [f"{label}: low confidence ({n} training rows for {crop})."]
    return True, []


# ----------------------------------------------------------------------------- endpoints
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def root():
    index_path = WEB_DIR / "index.html"
    if index_path.exists():
        return HTMLResponse(content=index_path.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>SO2 Model API</h1><p>Visit <a href='/docs'>/docs</a></p>")


@app.get("/docs", include_in_schema=False)
def docs():
    html = """<!DOCTYPE html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SO2 Input Requirement Prediction API - Swagger UI</title>
    <link rel="stylesheet" type="text/css" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
    <style>
      body { margin: 0; padding: 0; font-family: system-ui, sans-serif; background: #0b111e; color: #f1f5f9; }
      #swagger-offline-banner {
        display: none;
        padding: 1.5rem;
        background: #131d2e;
        border-bottom: 2px solid #10b981;
        text-align: center;
      }
      #swagger-offline-banner a {
        display: inline-block;
        margin-top: 0.75rem;
        padding: 0.5rem 1rem;
        background: #10b981;
        color: #fff;
        border-radius: 6px;
        text-decoration: none;
        font-weight: 600;
      }
    </style>
</head>
<body>
    <div id="swagger-offline-banner">
        <h3>💡 External CDN Could Not Be Loaded</h3>
        <p>The public Swagger UI library could not be fetched from the internet on this machine.</p>
        <a href="/">👉 Open the Built-in Agricultural Simulator & API Explorer</a>
    </div>
    <div id="swagger-ui"></div>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
    <script>
      setTimeout(function() {
        if (!window.SwaggerUIBundle) {
          document.getElementById('swagger-offline-banner').style.display = 'block';
        }
      }, 1000);
      window.onload = function() {
        if (window.SwaggerUIBundle) {
          window.ui = SwaggerUIBundle({
            url: '/openapi.json',
            dom_id: '#swagger-ui',
            deepLinking: true,
            presets: [
              SwaggerUIBundle.presets.apis,
              SwaggerUIBundle.SwaggerUIStandalonePreset
            ]
          });
        }
      };
    </script>
</body>
</html>"""
    return HTMLResponse(content=html)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "scopes_loaded": list(STORE),
        "dl_loaded": DL_SINGLE_MODEL is not None,
        "ensemble_members": len(DL_ENSEMBLE_MODELS),
    }


@app.get("/metadata")
def metadata():
    out = {}
    for scope, s in STORE.items():
        m = s["meta"]
        # Hide Whole Island and Ampara aggregates from metadata district lists (change values only, no field changes)
        # Note: Mahaweli systems are kept as survey regions; Mahaweli-to-district mapping is unverified.
        cats = {}
        for k, v in m["categories"].items():
            if k == "District":
                cats[k] = [d for d in v if d not in ("Whole Island", "Ampara")]
            else:
                cats[k] = v
        out[scope] = {
            "years": [m["min_year"], m["max_year"]],
            "categories": cats,
            "targets": {t: {"model": v["model"], "cv_MAE": round(v["cv_MAE"], 3),
                            "skill_vs_baseline": round(v["skill_vs_baseline"], 3),
                            "interval_halfwidth_90": round(v["interval_halfwidth_90"], 3),
                            "crop_counts": v.get("crop_counts", {})}
                        for t, v in m["targets"].items()},
        }
    return out


def load_test_metrics():
    """Load test evaluation and calibration metrics from CSV files."""
    comp_f = OUTPUT_DIR / "model_comparison.csv"
    cov_f = OUTPUT_DIR / "coverage_dl.csv"
    conf_f = OUTPUT_DIR / "conformal_coverage_comparison.csv"

    out = {"tree": {}, "dl": {}, "ensemble": {}}
    loyo_f = OUTPUT_DIR / "model_comparison_loyo.csv"
    if loyo_f.exists():
        try:
            df_loyo = pd.read_csv(loyo_f)
            for _, r in df_loyo.iterrows():
                cv_val = str(r["cv"])
                split = f"{cv_val}_cv" if not cv_val.endswith("_cv") else cv_val
                tgt = str(r["target"])
                scope = str(r["scope"])
                entry = {
                    "n_folds": int(r["n_folds"]),
                    "baseline_name": str(r["baseline_name"]),
                    "model": str(r["best_tree"]),
                    "best_tree": str(r["best_tree"]),
                    "skill": round(float(r["best_tree_skill"]), 4),
                    "deployed_tree_skill": round(float(r["best_tree_skill"]), 4),
                    "scope": scope,
                }
                out["tree"].setdefault(split, {})
                if scope == "paddy" or tgt not in out["tree"][split]:
                    out["tree"][split][tgt] = entry
                out["tree"][split][f"{scope}_{tgt}"] = entry
                out["tree"][split].setdefault(scope, {})[tgt] = entry
        except Exception:
            pass

    if comp_f.exists():
        try:
            df_comp = pd.read_csv(comp_f)
            for _, r in df_comp.iterrows():
                split = str(r["split"])
                tgt = str(r["target"])
                mname = str(r["model"])
                if mname.startswith("Tree"):
                    out["tree"].setdefault(split, {})[tgt] = {
                        "model": mname,
                        "MAE": round(float(r["MAE"]), 4),
                        "RMSE": round(float(r["RMSE"]), 4),
                        "R2": round(float(r["R2"]), 4) if pd.notna(r["R2"]) else None,
                        "MAPE": round(float(r["MAPE"]), 2),
                    }
                elif mname == "Multi-Task Embedding Network":
                    out["dl"].setdefault(split, {})[tgt] = {
                        "MAE": round(float(r["MAE"]), 4),
                        "RMSE": round(float(r["RMSE"]), 4),
                        "R2": round(float(r["R2"]), 4) if pd.notna(r["R2"]) else None,
                        "MAPE": round(float(r["MAPE"]), 2),
                    }
        except Exception:
            pass

    if cov_f.exists():
        try:
            df_cov = pd.read_csv(cov_f)
            for _, r in df_cov.iterrows():
                split = str(r["split"])
                tgt = str(r["target"])
                if split in out["dl"] and tgt in out["dl"][split]:
                    out["dl"][split][tgt]["coverage_90"] = round(float(r["coverage_90"]), 4)
                    out["dl"][split][tgt]["interval_width"] = round(float(r["mean_width"]), 4)
        except Exception:
            pass

    if conf_f.exists():
        try:
            df_conf = pd.read_csv(conf_f)
            for _, r in df_conf.iterrows():
                split = str(r["split"])
                tgt = str(r["target"])
                mth = str(r["method"])
                if "Ensemble" in mth:
                    out["ensemble"].setdefault(split, {})[tgt] = {
                        "coverage_before": round(float(r["coverage_before"]), 4),
                        "width_before": round(float(r["width_before"]), 4),
                        "coverage_after_cqr": round(float(r["coverage_after_conformal"]), 4),
                        "width_after_cqr": round(float(r["width_after_conformal"]), 4),
                    }
                if "Tree" in mth and split in out["tree"] and tgt in out["tree"][split]:
                    out["tree"][split][tgt]["coverage_90"] = round(float(r["coverage_before"]), 4)
                    out["tree"][split][tgt]["interval_width"] = round(float(r["width_before"]), 4)
        except Exception:
            pass

    return out


@app.get("/models")
def get_models():
    """Report loaded model families, status, architecture details, and comprehensive test metrics."""
    metrics = load_test_metrics()
    return {
        "status": "ok",
        "default": "tree",
        "available_selectors": ["tree", "dl", "ensemble"],
        "models": {
            "tree": {
                "name": "Tree-based Regressors (RandomForest / Ridge / HistGradientBoosting)",
                "loaded": bool(STORE),
                "scopes": list(STORE.keys()),
                "description": "Baseline classical ML models with leave-one-year-out empirical 90% error intervals",
                "test_metrics": metrics.get("tree", {}),
            },
            "dl": {
                "name": "Multi-Task MLP (LOYO Conformal DL)",
                "loaded": bool(DL_STORE) or (MODEL_DIR / "dl_paddy_meta.json").exists(),
                "scopes": list(DL_STORE.keys()) if DL_STORE else ["paddy", "pooled"],
                "description": "Shared trunk MLP with categorical embeddings, 50-epoch AdamW training, and LOYO conformal intervals",
                "test_metrics": metrics.get("dl", {}),
            },
            "dl_quantile": {
                "name": "Multi-Task Quantile Tabular Network (PyTorch)",
                "loaded": DL_SINGLE_MODEL is not None,
                "architecture": "Entity Embeddings (Crop, District, Season, Irrigation) + Shared Trunk (128-64-32) + 6 Quantile Heads (5%, 50%, 95%)",
                "loss": "Pinball (Quantile) Loss with inverse-variance task weights",
                "test_metrics": metrics.get("dl", {}),
            },
            "ensemble": {
                "name": "5-Model Deep Ensemble (PyTorch)",
                "loaded": len(DL_ENSEMBLE_MODELS) > 0,
                "num_members": len(DL_ENSEMBLE_MODELS),
                "description": "Ensemble of 5 MultiTaskQuantileTabularNet models across distinct seeds (42-46)",
                "test_metrics": metrics.get("ensemble", {}),
            },
        },
    }


@functools.lru_cache(maxsize=256)
def _predict_profile(scope: str, crop: str, district: str, season: str, irrigation: str, year: int, model_choice: str):
    store = STORE[scope]
    meta = store["meta"]

    row = {"District": district, "Season": season, "Irrigation_Type": irrigation, "Year": year}
    if "Crop" in meta["features"]:
        row["Crop"] = crop
    X = pd.DataFrame([row])[meta["features"]]

    model_warnings = []
    dl_preds = {}
    fallback_collector = []
    if model_choice in ("dl_quantile", "ensemble"):
        dl_preds = infer_dl_quantile(crop, district, season, irrigation, year, model_type=model_choice)
        if not dl_preds:
            fallback_collector.append(f"{model_choice} artifacts not available")

    def get(target, label, **kw):
        ok, w = target_warnings(store, target, crop, label)
        if model_choice in ("dl_quantile", "ensemble") and dl_preds and target in dl_preds:
            for msg in w:
                if "no model available" not in msg and "not predicted" not in msg:
                    model_warnings.append(msg)
            return pred_range(store, target, X, dl_preds=dl_preds, model=model_choice, scope=scope, fallback_collector=fallback_collector, **kw)
        else:
            model_warnings.extend(w)
            if not ok:
                return None
            return pred_range(store, target, X, dl_preds=dl_preds, model=model_choice, scope=scope, fallback_collector=fallback_collector, **kw)

    s = get("Seed_kg_ac", "Seed")
    fert = {}
    for key, tgt in [("urea", "Urea_kg_ac"), ("tsp", "TSP_kg_ac"), ("mop", "MOP_kg_ac")]:
        fert[key] = get(tgt, key.upper())
    lab = get("Labour_days_ac", "Labour-days")
    sh = get("Hired_share", "Hired share", hi_clip=1.0)
    wg = get("Wage_rate", "Wage rate")

    if scope == "paddy":
        m_wage = store["models"].get("Wage_rate")
        has_hist = True
        if hasattr(m_wage, "has_history"):
            has_hist = m_wage.has_history(district, irrigation)
        elif "wage_lookup" in meta.get("targets", {}).get("Wage_rate", {}):
            w_lookup = meta["targets"]["Wage_rate"]["wage_lookup"]
            has_hist = (district, irrigation) in w_lookup or f"{district}|{irrigation}" in w_lookup
        if not has_hist:
            model_warnings.append(f"Wage rate: no prior wage history for {district} ({irrigation}); using baseline model without previous wage.")

    if model_choice == "dl":
        if fallback_collector:
            model_used = f"tree (fallback: {fallback_collector[0]})"
            model_warnings.append(f"Model 'dl' requested; falling back to tree model ({fallback_collector[0]})")
        else:
            model_used = "dl"
    elif model_choice == "dl_quantile":
        if fallback_collector:
            model_used = f"tree (fallback: {fallback_collector[0]})"
            model_warnings.append(f"Model 'dl_quantile' requested; falling back to tree model ({fallback_collector[0]})")
        else:
            model_used = "dl_quantile"
    elif model_choice == "ensemble":
        if fallback_collector:
            model_used = f"tree (fallback: {fallback_collector[0]})"
            model_warnings.append(f"Model 'ensemble' requested; falling back to tree model ({fallback_collector[0]})")
        else:
            model_used = "ensemble"
    else:
        model_used = "tree"

    if model_used == "dl":
        model_warnings.append("Experimental: the DL model did not outperform the tree models in validation; the tree model is the default.")

    if model_choice == "dl" and model_used == "dl":
        model_info = {
            "model_selected": "dl",
            "intervals": "LOYO 90% empirical conformal prediction intervals; per-acre ranges scaled by area",
            "architecture": "MultiTaskMLP (PyTorch) with categorical embeddings, trained with AdamW and cat-dropout 0.1",
            "targets": {t: "MultiTaskMLP" for t in meta["targets"]},
            "disclaimer": "Typical input use estimated from district-level historical averages, not agronomic recommendations.",
        }
    elif model_choice == "dl_quantile" and model_used == "dl_quantile":
        model_info = {
            "model_selected": "dl_quantile",
            "intervals": "Native 90% prediction intervals (5th and 95th quantiles) via pinball loss; per-acre ranges scaled by area",
            "architecture": "Multi-Task Quantile Tabular Network (PyTorch)",
            "targets": {t: "MultiTaskQuantileTabularNet (Single)" if t in dl_preds else meta["targets"].get(t, {}).get("model", "tree") for t in meta["targets"]},
            "disclaimer": "Typical input use estimated from district-level historical averages, not agronomic recommendations.",
        }
    elif model_choice == "ensemble" and model_used == "ensemble":
        model_info = {
            "model_selected": "ensemble",
            "intervals": "5-Model Deep Ensemble 90% prediction intervals (averaged 5th and 95th quantiles); per-acre ranges scaled by area",
            "architecture": "5-Model Deep Ensemble (PyTorch)",
            "targets": {t: "5-Model Deep Ensemble" if t in dl_preds else meta["targets"].get(t, {}).get("model", "tree") for t in meta["targets"]},
            "disclaimer": "Typical input use estimated from district-level historical averages, not agronomic recommendations.",
        }
    else:
        model_info = {
            "model_selected": "tree",
            "intervals": "90% ranges = 90th percentile of absolute leave-one-year-out errors (constant width per target); per-acre ranges scaled by area",
            "targets": {t: meta["targets"][t]["model"] for t in meta["targets"]},
            "disclaimer": "Typical input use estimated from district-level historical averages, not agronomic recommendations.",
        }

    return {
        "s": s,
        "fert": fert,
        "lab": lab,
        "sh": sh,
        "wg": wg,
        "model_warnings": tuple(model_warnings),
        "model_used": model_used,
        "model_info": model_info,
    }


@app.post("/predict-requirements")
def predict_requirements(req: RequirementRequest):
    scope = pick_scope(req.crop)
    store = STORE[scope]
    meta = store["meta"]
    cats = meta["categories"]

    crop = next((c for c in STORE.get("pooled", store)["meta"]["categories"].get("Crop", ["Paddy"])
                 if c.lower() == req.crop.strip().lower()), None)
    if scope == "pooled" and crop is None:
        raise HTTPException(422, detail={"error": f"Unknown crop '{req.crop}'",
                                         "allowed": STORE["pooled"]["meta"]["categories"]["Crop"]})
    crop = crop or "Paddy"

    season = next((s for s in cats["Season"] if s.lower() == req.season.strip().lower()), None)
    if season is None:
        raise HTTPException(422, detail={"error": f"Unknown season '{req.season}'", "allowed": cats["Season"]})

    warnings = []
    district = next((d for d in cats["District"] if d.lower() == req.district.strip().lower()), None)
    if district is None:
        district = req.district.strip()
        warnings.append(f"District '{req.district}' not in training data; prediction uses season/year/crop effects only.")
    irrigation = next((i for i in cats["Irrigation_Type"] if i.lower() == req.irrigation.strip().lower()), None)
    if irrigation is None:
        irrigation = req.irrigation.strip()
        warnings.append(f"Irrigation type '{req.irrigation}' not seen in training data.")

    year = req.year if req.year is not None else meta["max_year"]
    if year > meta["max_year"]:
        warnings.append(f"Year {year} is beyond training data (up to {meta['max_year']}); "
                        "wage and other predictions are extrapolated (tree models hold the latest level, linear models extrapolate the trend).")
    if year < meta["min_year"]:
        warnings.append(f"Year {year} is before training data ({meta['min_year']}).")

    area = req.area_acres

    model_choice = "tree"
    if getattr(req, "model_type", None) is not None and str(req.model_type).strip():
        model_choice = str(req.model_type).strip().lower()
    elif getattr(req, "model", None) is not None and str(req.model).strip():
        model_choice = str(req.model).strip().lower()

    if model_choice not in ("tree", "dl", "dl_quantile", "ensemble"):
        raise HTTPException(422, detail={
            "error": f"Unknown model '{model_choice}'",
            "allowed": ["tree", "dl", "dl_quantile", "ensemble"]
        })

    cached = _predict_profile(scope, crop, district, season, irrigation, year, model_choice)
    warnings.extend(cached["model_warnings"])
    model_used = cached["model_used"]

    result = {"request": {"crop": crop, "district": district, "season": season,
                          "irrigation": irrigation, "area_acres": area, "year": year,
                          "model": model_choice},
              "model_scope": scope}

    # seed (kg only; models are trained on kg-unit records)
    s = cached["s"]
    if s:
        b = block(*s, area); b["unit"] = "kg"; b["expected_cost_rs"] = cost(b, req.seed_unit_price)
        result["seed"] = b
    else:
        result["seed"] = None

    # fertilizer
    fert = {}
    for key, price in [("urea", req.urea_unit_price),
                       ("tsp", req.tsp_unit_price),
                       ("mop", req.mop_unit_price)]:
        f = cached["fert"][key]
        if f:
            b = block(*f, area); b["unit"] = "kg"; b["expected_cost_rs"] = cost(b, price)
            fert[key] = b
        else:
            fert[key] = None
    result["fertilizer"] = fert

    # labour
    lab = cached["lab"]
    sh = cached["sh"]
    wg = cached["wg"]
    if lab:
        days, dlo, dhi = lab
        share = sh[0] if sh else None
        labour = {"total_labour_days": block(days, dlo, dhi, area)}
        if share is not None:
            labour["hired_share"] = {"value": round(share, 2), "low": round(sh[1], 2), "high": round(sh[2], 2)}
            labour["hired_labour_days_total"] = round(days * share * area, 1)
            labour["family_labour_days_total"] = round(days * (1 - share) * area, 1)
        if wg:
            w, wlo, whi = wg
            labour["wage_rate_rs_per_day"] = {"value": round(w), "low": round(wlo), "high": round(whi)}
            tot = days * area
            labour["expected_labour_cost_rs"] = {
                "value": round(tot * w), "low": round(dlo * area * wlo), "high": round(dhi * area * whi),
                "note": "total labour-days x wage; low/high combine both lower/upper bounds (conservative)."}
        if req.working_days:
            labour["workers_needed"] = math.ceil(days * area / req.working_days)
            labour["workforce_rule"] = WORKING_DAYS_NOTE
        result["labour"] = labour
    else:
        result["labour"] = None

    result["model_used"] = model_used
    result["year_used"] = year
    result["warnings"] = warnings
    result["model_info"] = dict(cached["model_info"])
    return result


# ============================================================================= tier pricing + simulator
class PriceRequest(BaseModel):
    supplier: str = Field("default", description="Key in tiers.json")
    seed_kg: Optional[float] = Field(None, ge=0)
    urea_kg: Optional[float] = Field(None, ge=0)
    tsp_kg: Optional[float] = Field(None, ge=0)
    mop_kg: Optional[float] = Field(None, ge=0)
    labour_days: Optional[float] = Field(None, ge=0)
    wage_rate: Optional[float] = Field(None, ge=0, description="Rs per labour-day")
    working_days: Optional[int] = Field(None, gt=0)


def _supplier(name):
    cfg = pricing.load_tiers()  # re-read each call so edits to tiers.json apply immediately
    if name not in cfg["suppliers"]:
        raise HTTPException(422, detail={"error": f"Unknown supplier '{name}'", "allowed": list(cfg["suppliers"])})
    return cfg, cfg["suppliers"][name]


def _price_all(supplier, seed=None, urea=None, tsp=None, mop=None, days=None, wage=None, working_days=None):
    items = pricing.price_basket({"seed": seed, "urea": urea, "tsp": tsp, "mop": mop}, supplier)
    labour = None
    if days is not None and wage is not None:
        labour = {"labour_days": round(days, 1), "wage_rate_rs_per_day": round(wage), "cost_rs": round(days * wage)}
        if working_days:
            labour["workers_needed"] = math.ceil(days / working_days)
    total = sum(v["cost_rs"] for v in items.values()) + (labour["cost_rs"] if labour else 0)
    saving = sum(v["discount_saving_rs"] for v in items.values())
    return {"items": items, "labour": labour, "inputs_expenditure_total_rs": total,
            "bulk_discount_saving_rs": saving,
            "note": "Seed + fertilizer + labour expenditure only - NOT total production cost (machinery, fuel, etc. are outside this component)."}


@app.get("/tiers")
def get_tiers():
    return pricing.load_tiers()


@app.post("/price-simulation")
def price_simulation(req: PriceRequest):
    """Slider endpoint: given quantities, apply bulk-discount tiers and return costs."""
    cfg, sup = _supplier(req.supplier)
    out = _price_all(sup, req.seed_kg, req.urea_kg, req.tsp_kg, req.mop_kg,
                     req.labour_days, req.wage_rate, req.working_days)
    out["supplier"] = {"key": req.supplier, "label": sup.get("label"), "illustrative": sup.get("illustrative", False)}
    return out


class SimulateRequest(RequirementRequest):
    supplier: str = "default"
    seed_kg_total: Optional[float] = Field(None, ge=0, description="Slider override (total kg for the whole field)")
    urea_kg_total: Optional[float] = Field(None, ge=0)
    tsp_kg_total: Optional[float] = Field(None, ge=0)
    mop_kg_total: Optional[float] = Field(None, ge=0)
    labour_days_total: Optional[float] = Field(None, ge=0)
    wage_rate: Optional[float] = Field(None, ge=0)


from train_requirements import load as _load_dataset

# Module-level cached training data (loaded once at startup)
_DATA_PADDY = _load_dataset("data/coc_model_ready_v3.csv", scope="paddy", exclude_aggregates=True)
_DATA_POOLED = _load_dataset("data/coc_model_ready_v3.csv", scope="pooled", exclude_aggregates=True)


@functools.lru_cache(maxsize=256)
def _get_dataset_history_and_ranges(crop: str, district: str, season: str, irrigation: str, year: Optional[int], area_acres: float):
    scope = "paddy" if crop == "Paddy" else "pooled"
    df = _DATA_PADDY if scope == "paddy" else _DATA_POOLED

    # 1. Past records for district and season
    sub_ds = df[(df["Crop"] == crop) & (df["District"] == district) & (df["Season"] == season)]
    n_records = len(sub_ds)

    min_year = int(df["Year_Start"].min()) if "Year_Start" in df.columns else 2015
    max_year = int(df["Year_Start"].max()) if "Year_Start" in df.columns else 2025

    eff_year = int(year) if year is not None else 2026
    outside_range = bool(eff_year < min_year or eff_year > max_year or n_records == 0)
    warning = None
    if outside_range:
        if n_records == 0:
            warning = f"No historical survey records found for {district} in {season}."
        elif eff_year > max_year:
            warning = f"Case year ({eff_year}) is outside the recorded survey range ({min_year}–{max_year})."
        elif eff_year < min_year:
            warning = f"Case year ({eff_year}) is before the recorded survey range ({min_year}–{max_year})."

    # 2. Slider ranges: 5th to 95th percentile of the chosen district/season/irrigation cell,
    # falling back to crop-season, never 0 to max.
    sub_cell = sub_ds[sub_ds["Irrigation_Type"] == irrigation] if "Irrigation_Type" in sub_ds.columns else sub_ds
    used_fallback = False
    ref_df = sub_cell
    if len(sub_cell) < 2:
        sub_crop_season = df[(df["Crop"] == crop) & (df["Season"] == season)]
        if len(sub_crop_season) >= 2:
            ref_df = sub_crop_season
            used_fallback = True
        else:
            ref_df = df[df["Crop"] == crop]
            used_fallback = True

    targets = [
        ("seed", "Seed_kg_ac", "kg", 1.0),
        ("urea", "Urea_kg_ac", "kg", 1.0),
        ("tsp", "TSP_kg_ac", "kg", 1.0),
        ("mop", "MOP_kg_ac", "kg", 1.0),
        ("labour", "Labour_days_ac", "days", 0.5),
    ]

    ranges = {}
    for key, col, unit, step in targets:
        if col in ref_df.columns:
            s = ref_df[col].dropna()
            if len(s) > 0:
                p5 = float(np.percentile(s, 5)) * area_acres
                p95 = float(np.percentile(s, 95)) * area_acres
                ranges[key] = {
                    "min": round(max(0.1, p5), 1),
                    "max": round(max(p5 + step, p95), 1),
                    "step": step,
                    "unit": unit
                }
            else:
                ranges[key] = None
        else:
            ranges[key] = None

    return {
        "n_records": n_records,
        "outside_range": outside_range,
        "warning": warning,
        "min_year": min_year,
        "max_year": max_year,
        "ranges": ranges,
        "used_fallback": used_fallback
    }


@functools.lru_cache(maxsize=1)
def get_wage_history():
    """Return observed mean paddy wage by Year_Start (2015 to 2025) from data/coc_model_ready_v3.csv (exclude_aggregates=True)."""
    paddy = _DATA_PADDY[_DATA_PADDY["Crop"] == "Paddy"]
    s = paddy.groupby("Year_Start")["Wage_rate"].mean().sort_index()
    return [{"year": int(y), "observed_mean_wage": round(float(w), 2)} for y, w in s.items() if 2015 <= y <= 2025]


@functools.lru_cache(maxsize=64)
def get_district_wage_history(district: str):
    """Return observed mean paddy wage by Year_Start (2015 to 2025) for a specific district
    from data/coc_model_ready_v3.csv (exclude_aggregates=True).
    Identifies any missing years where the district has no recorded data.
    """
    paddy = _DATA_PADDY[(_DATA_PADDY["Crop"] == "Paddy") & (_DATA_PADDY["District"] == district)]
    s = paddy.groupby("Year_Start")["Wage_rate"].mean().to_dict()
    all_years = list(range(2015, 2026))
    series = []
    missing_years = []
    for y in all_years:
        if y in s and pd.notna(s[y]):
            series.append({"year": int(y), "observed_mean_wage": round(float(s[y]), 2)})
        else:
            missing_years.append(int(y))
    return {
        "district": district,
        "series": series,
        "missing_years": missing_years,
        "all_district_mean": get_wage_history()
    }


@functools.lru_cache(maxsize=1)
def get_explainability_panel():
    """Read outputs/explain/explain_importance.csv per target.
    Filter features whose 95% interval excludes zero (excl_zero == True), sorted by importance (mean_incr desc).
    For Year: show it only when it excludes zero under BOTH the unrestricted and restricted columns with positive sign.
    For TSP: show 'Year: not supported'.
    No causal wording used.
    """
    csv_path = Path("outputs/explain/explain_importance.csv")
    if not csv_path.exists():
        return {}
    df = pd.read_csv(csv_path)
    result = {}
    for target, grp in df.groupby("target", sort=False):
        features = []
        has_year_not_supported = False
        for _, r in grp.iterrows():
            feat = str(r["feature"])
            excl = bool(r["excl_zero"])
            mean_inc = float(r["mean_incr"])
            lo = float(r["ci_lo"])
            hi = float(r["ci_hi"])
            unit = str(r["unit"])

            if feat == "Year":
                rest_excl = bool(r["restricted_excl_zero"]) if pd.notna(r.get("restricted_excl_zero")) else False
                rest_lo = float(r["restricted_ci_lo"]) if pd.notna(r.get("restricted_ci_lo")) else 0.0
                if target == "TSP_kg_ac":
                    has_year_not_supported = True
                elif excl and lo > 0 and rest_excl and rest_lo > 0:
                    features.append({
                        "feature": feat,
                        "importance": round(mean_inc, 2),
                        "ci_lo": round(lo, 2),
                        "ci_hi": round(hi, 2),
                        "unit": unit
                    })
            else:
                if excl and lo > 0:
                    features.append({
                        "feature": feat,
                        "importance": round(mean_inc, 2),
                        "ci_lo": round(lo, 2),
                        "ci_hi": round(hi, 2),
                        "unit": unit
                    })
        features.sort(key=lambda x: x["importance"], reverse=True)
        result[target] = {
            "heading": "What the model generally relies on",
            "subtitle": "across all test cases, not an explanation of this prediction",
            "explanation": "Numbers show how much the average prediction error rises when the feature is shuffled; larger means the model relies on it more. Shows what the model relies on, not whether the reliance helps.",
            "features": features,
            "year_not_supported": has_year_not_supported,
            "year_note": "Year: not supported" if has_year_not_supported else None
        }
    return result


@functools.lru_cache(maxsize=1)
def _get_latest_training_year() -> int:
    return int(_DATA_PADDY[_DATA_PADDY["Crop"] == "Paddy"]["Year_Start"].max())


@functools.lru_cache(maxsize=1)
def _get_training_latest_wage_records():
    """Read latest (year, season) per (district, irrigation) from paddy training data."""
    paddy = _DATA_PADDY[_DATA_PADDY["Wage_rate"].notna()].copy()
    paddy["m_idx"] = paddy["Year_Start"] * 12 + paddy["Season"].map({"Maha": 9, "Yala": 3})
    g = paddy.sort_values("m_idx").groupby(["District", "Irrigation_Type"]).last().reset_index()
    table = {}
    for _, r in g.iterrows():
        table[(str(r["District"]), str(r["Irrigation_Type"]))] = {
            "latest_wage_year": int(r["Year_Start"]),
            "latest_wage_season": str(r["Season"]),
            "m_idx": int(r["m_idx"]),
        }
    return table


@functools.lru_cache(maxsize=8)
def _get_t4c_bin_record(bin_name: str):
    """Read applicable bin record from outputs/report/T4c_wage_elapsed.csv. Omit if missing."""
    t4c_path = Path("outputs/report/T4c_wage_elapsed.csv")
    if not t4c_path.exists():
        return None
    try:
        df_t4c = pd.read_csv(t4c_path)
        sub = df_t4c[df_t4c["Elapsed_Bin"] == bin_name]
        if len(sub) > 0:
            r = sub.iloc[0]
            return {
                "name": str(r["Elapsed_Bin"]),
                "coverage": f"{float(r['Coverage']):.2f}%",
                "N": int(r["N"]),
                "nominal": "90%",
            }
    except Exception as e:
        logger.warning(f"Error reading T4c_wage_elapsed.csv: {e}")
    return None


@functools.lru_cache(maxsize=1)
def _get_t4c_coverage():
    t4c_path = Path("outputs/report/T4c_wage_elapsed.csv")
    if not t4c_path.exists():
        return {}
    df_t4c = pd.read_csv(t4c_path)
    return {str(r["Elapsed_Bin"]): f"{float(r['Coverage']):.2f}%" for _, r in df_t4c.iterrows()}


@functools.lru_cache(maxsize=1)
def _get_profile_elapsed_table():
    p_path = Path("outputs/prospective/maha2026_profile_elapsed.csv")
    if not p_path.exists():
        return {}
    df_p = pd.read_csv(p_path)
    return {
        (str(r["District"]), str(r["Irrigation_Type"])): {
            "latest_wage_year": int(r["latest_wage_year"]),
            "latest_wage_season": str(r["latest_wage_season"]),
            "elapsed_months": int(r["elapsed_months"]),
            "elapsed_bin": str(r["elapsed_bin"]),
        }
        for _, r in df_p.iterrows()
    }


@app.get("/wage-history")
def wage_history(district: Optional[str] = None):
    if district:
        return get_district_wage_history(district)
    return get_wage_history()


@app.get("/explainability")
def explainability():
    return get_explainability_panel()


def compute_expenditure_range(scope: str, pricing_lo: dict, pricing_hi: dict, point_tot: float):
    """Compute expenditure range: method b (unscaled quadrature) for paddy, sum of bounds for pooled."""
    if scope == "paddy":
        hw_sq = 0.0
        for item_key in ("seed", "urea", "tsp", "mop"):
            if item_key in pricing_hi.get("items", {}) and item_key in pricing_lo.get("items", {}):
                item_hw = (pricing_hi["items"][item_key]["cost_rs"] - pricing_lo["items"][item_key]["cost_rs"]) / 2.0
                hw_sq += item_hw ** 2

        lab_hi = pricing_hi.get("labour", {}).get("cost_rs", 0.0) if pricing_hi.get("labour") else 0.0
        lab_lo = pricing_lo.get("labour", {}).get("cost_rs", 0.0) if pricing_lo.get("labour") else 0.0
        lab_hw = (lab_hi - lab_lo) / 2.0
        hw_sq += lab_hw ** 2

        quad_half = math.sqrt(hw_sq)
        lo = max(0, round(point_tot - quad_half))
        hi = round(point_tot + quad_half)
        range_method = "quadrature"
    else:
        lo = min(pricing_lo["inputs_expenditure_total_rs"], pricing_hi["inputs_expenditure_total_rs"])
        hi = max(pricing_lo["inputs_expenditure_total_rs"], pricing_hi["inputs_expenditure_total_rs"])
        range_method = "sum_of_bounds"

    range_dict = {
        "low": lo,
        "high": hi,
        "basis": "ML 90% ranges for quantities/wage not overridden"
    }
    return range_dict, range_method


@app.post("/simulate")
def simulate(req: SimulateRequest):
    pred = predict_requirements(req)
    cfg, sup = _supplier(req.supplier)

    def total(block, key):
        if not block or "total" not in block:
            return None
        return block["total"][key]

    seed_b = pred.get("seed")
    fert = pred.get("fertilizer") or {}
    pred_days = pred.get("labour", {}).get("total_labour_days", {}).get("total")
    pred_wage = pred.get("labour", {}).get("wage_rate_rs_per_day")

    def pick(override, default):
        return (override, "user_override") if override is not None else (default, "ml_default" if default is not None else "unavailable")

    seed, seed_src = pick(req.seed_kg_total, total(seed_b, "value"))
    urea, urea_src = pick(req.urea_kg_total, total(fert["urea"], "value"))
    tsp, tsp_src = pick(req.tsp_kg_total, total(fert["tsp"], "value"))
    mop, mop_src = pick(req.mop_kg_total, total(fert["mop"], "value"))
    days, days_src = pick(req.labour_days_total, pred_days["value"] if pred_days else None)
    wage, wage_src = pick(req.wage_rate, pred_wage["value"] if pred_wage else None)

    applied = _price_all(sup, seed, urea, tsp, mop, days, wage, req.working_days)

    # budget range from the ML 90% ranges (only for quantities the user did not override)
    def bound_pricing(key):
        def v(override, block_total, fallback):
            return override if override is not None else (block_total[key] if block_total else fallback)
        s = v(req.seed_kg_total, seed_b["total"] if seed_b else None, None)
        u = v(req.urea_kg_total, fert["urea"]["total"] if fert["urea"] else None, None)
        t = v(req.tsp_kg_total, fert["tsp"]["total"] if fert["tsp"] else None, None)
        m = v(req.mop_kg_total, fert["mop"]["total"] if fert["mop"] else None, None)
        d = v(req.labour_days_total, pred_days, None)
        w = req.wage_rate if req.wage_rate is not None else (pred_wage[key] if pred_wage else None)
        return _price_all(sup, s, u, t, m, d, w, req.working_days)

    pricing_lo = bound_pricing("low")
    pricing_hi = bound_pricing("high")

    scope = pred.get("model_scope") or pick_scope(req.crop)
    rng_dict, range_method = compute_expenditure_range(
        scope, pricing_lo, pricing_hi, applied["inputs_expenditure_total_rs"]
    )
    applied["range_method"] = range_method
    applied["expenditure_range_rs"] = rng_dict

    hist_info = _get_dataset_history_and_ranges(
        req.crop, req.district, req.season, req.irrigation, req.year, req.area_acres
    )
    is_placeholder_prices = bool(sup.get("illustrative", False))

    eff_yr = int(req.year) if req.year is not None else 2026
    latest_data_year = _get_latest_training_year()
    extrap_label = f"extrapolation: later than the latest survey year ({latest_data_year}) in the training data"

    wage_pred = None
    if pred_wage is not None:
        wage_pred = {
            "year": eff_yr,
            "point": pred_wage["value"],
            "low": pred_wage.get("low"),
            "high": pred_wage.get("high"),
            "is_extrapolation": bool(eff_yr > latest_data_year),
            "extrapolation_label": extrap_label
        }

    wage_2026 = wage_pred if eff_yr == 2026 else None
    if wage_2026 is None and req.crop == "Paddy":
        try:
            req_2026 = RequirementRequest(
                crop=req.crop, district=req.district, season=req.season, irrigation=req.irrigation,
                area_acres=req.area_acres, model=getattr(req, "model", "tree"),
                year=2026
            )
            pred_2026 = predict_requirements(req_2026)
            pw26 = pred_2026.get("labour", {}).get("wage_rate_rs_per_day")
            if pw26:
                wage_2026 = {
                    "year": 2026,
                    "point": pw26["value"],
                    "low": pw26.get("low"),
                    "high": pw26.get("high"),
                    "is_extrapolation": True,
                    "extrapolation_label": extrap_label
                }
        except Exception:
            wage_2026 = wage_pred

    wage_basis = None
    if scope == "paddy":
        m_wage = STORE.get("paddy", {}).get("models", {}).get("Wage_rate")
        w_entry = None
        if hasattr(m_wage, "lookup_table"):
            w_entry = m_wage.lookup_table.get((req.district, req.irrigation)) or m_wage.lookup_table.get(f"{req.district}|{req.irrigation}")
        elif "wage_lookup" in STORE.get("paddy", {}).get("meta", {}).get("targets", {}).get("Wage_rate", {}):
            w_lk = STORE["paddy"]["meta"]["targets"]["Wage_rate"]["wage_lookup"]
            w_entry = w_lk.get((req.district, req.irrigation)) or w_lk.get(f"{req.district}|{req.irrigation}")

        rec_table = _get_training_latest_wage_records()
        latest_rec = rec_table.get((req.district, req.irrigation))

        if latest_rec:
            latest_year = latest_rec["latest_wage_year"]
            latest_season = latest_rec["latest_wage_season"]

            if w_entry:
                lookup_yr = int(w_entry["year_start"])
                if lookup_yr != latest_year:
                    logger.warning(
                        f"Wage model lookup year_start ({lookup_yr}) differs from training data latest year ({latest_year}) for {req.district} {req.irrigation}"
                    )

            eff_year = int(req.year if req.year is not None else pred.get("year_used", 2026))
            cur_m_idx = eff_year * 12 + (9 if req.season == "Maha" else 3)
            prev_m_idx = latest_rec["m_idx"]
            diff_months = int(cur_m_idx - prev_m_idx)

            if diff_months < 0:
                basis_dict = {
                    "latest_year": latest_year,
                    "latest_season": latest_season,
                    "record_after_period": True,
                }
            else:
                basis_dict = {
                    "latest_year": latest_year,
                    "latest_season": latest_season,
                    "elapsed_months": diff_months,
                    "gap_years": int(eff_year - latest_year),
                }
                if diff_months <= 12:
                    bin_name = "<=12"
                elif diff_months <= 18:
                    bin_name = "13-18"
                else:
                    bin_name = ">18"

                cov = _get_t4c_bin_record(bin_name)
                if cov is not None:
                    basis_dict["coverage"] = cov
            wage_basis = basis_dict

    res = {
        "prediction": {k: pred[k] for k in ("request", "model_scope", "warnings", "model_used", "year_used") if k in pred},
        "model_used": pred.get("model_used"),
        "year_used": pred.get("year_used"),
        "applied_quantities": {
            "seed_kg": {"value": seed, "source": seed_src}, "urea_kg": {"value": urea, "source": urea_src},
            "tsp_kg": {"value": tsp, "source": tsp_src}, "mop_kg": {"value": mop, "source": mop_src},
            "labour_days": {"value": days, "source": days_src}, "wage_rate": {"value": wage, "source": wage_src}},
        "pricing": applied,
        "supplier": {"key": req.supplier, "label": sup.get("label"), "illustrative": is_placeholder_prices},
        "history": {
            "n_records": hist_info["n_records"],
            "outside_range": hist_info["outside_range"],
            "warning": hist_info["warning"],
            "district": req.district,
            "season": req.season,
        },
        "slider_ranges": hist_info["ranges"],
        "is_placeholder_prices": is_placeholder_prices,
        "wage_history": get_wage_history(),
        "district_wage_history": get_district_wage_history(req.district),
        "wage_prediction": wage_pred,
        "wage_prediction_2026": wage_2026,
        "explainability": get_explainability_panel(),
    }
    if wage_basis is not None:
        res["wage_basis"] = wage_basis
    if pred.get("labour", {}).get("hired_share"):
        res["labour_share"] = pred["labour"]["hired_share"]
    return res


# ----------------------------------------------------------------------------- Multi-Crop Disease Classification
APP_CONFIG_PATH = Path(__file__).parent / "outputs" / "disease" / "app_config.json"
DEFAULT_DISEASE_DIR = Path(__file__).parent / "outputs" / "disease" / "kaggle_out"


def _read_disease_config():
    if APP_CONFIG_PATH.exists():
        try:
            with open(APP_CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _get_disease_dir():
    cfg = _read_disease_config()
    model_dir_str = cfg.get("model_dir")
    if model_dir_str:
        p = Path(model_dir_str)
        if not p.is_absolute():
            p = Path(__file__).parent / p
        return p
    return DEFAULT_DISEASE_DIR


DISEASE_DIR = _get_disease_dir()
ONNX_PATH = DISEASE_DIR / "paddy_model.onnx"
META_PATH = DISEASE_DIR / "paddy_meta.json"
ADVICE_PATH = Path(__file__).parent / "outputs" / "disease" / "advice.json"
ADVICE_MULTICROP_PATH = Path(__file__).parent / "outputs" / "disease" / "advice_multicrop.json"

TOMATO_LABEL_MAP = {
    "Tomato___Bacterial_spot": "Bacterial spot",
    "Tomato___Early_blight": "Early blight",
    "Tomato___Late_blight": "Late blight",
    "Tomato___Leaf_Mold": "Leaf mold",
    "Tomato___Septoria_leaf_spot": "Septoria leaf spot",
    "Tomato___Spider_mites Two-spotted_spider_mite": "Spider mites (two-spotted spider mite)",
    "Tomato___Target_Spot": "Target spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": "Tomato yellow leaf curl virus",
    "Tomato___Tomato_mosaic_virus": "Tomato mosaic virus",
    "Tomato___healthy": "Healthy",
}

DISEASE_CROP_REGISTRY = {
    "paddy": {
        "crop_key": "paddy",
        "display_name": "Paddy",
        "aliases": ["paddy", "rice"],
        "model_dir": lambda: _get_disease_dir(),
        "onnx_name": "paddy_model.onnx",
        "meta_name": "paddy_meta.json",
        "resize_mode": "squash",
        "threshold_source": "app_config",
        "experimental": False,
        "advice_available": True,
        "label_map": None,
    },
    "cassava": {
        "crop_key": "cassava",
        "display_name": "Cassava",
        "aliases": ["cassava", "manioc"],
        "model_dir": Path(__file__).parent / "outputs" / "disease" / "cassava_out",
        "onnx_name": "cassava_model.onnx",
        "meta_name": "cassava_meta.json",
        "resize_mode": "short_side",
        "threshold_source": "meta",
        "experimental": True,
        "advice_available": True,
        "label_map": None,
    },
    "tomato": {
        "crop_key": "tomato",
        "display_name": "Tomato",
        "aliases": ["tomato"],
        "model_dir": Path(__file__).parent / "outputs" / "disease" / "tomato_out",
        "onnx_name": "tomato_model.onnx",
        "meta_name": "tomato_meta.json",
        "resize_mode": "short_side",
        "threshold_source": "meta",
        "experimental": True,
        "advice_available": True,
        "label_map": TOMATO_LABEL_MAP,
    },
}


def resolve_crop(crop_input: str):
    if not crop_input or not isinstance(crop_input, str):
        return None
    cleaned = crop_input.strip().lower()
    for canonical_name, cfg in DISEASE_CROP_REGISTRY.items():
        if cleaned == canonical_name or cleaned in cfg["aliases"]:
            return cfg
    return None


def format_disease_label(raw_label: str, crop_cfg: dict) -> str:
    label_map = crop_cfg.get("label_map")
    if label_map and raw_label in label_map:
        return label_map[raw_label]
    if crop_cfg.get("crop_key") == "tomato":
        cleaned = raw_label
        if cleaned.startswith("Tomato___"):
            cleaned = cleaned[len("Tomato___"):]
        cleaned = cleaned.replace("_", " ")
        if cleaned.lower() == "healthy":
            return "Healthy"
        return cleaned
    return raw_label


_DISEASE_SESSIONS = {}
_DISEASE_METAS = {}
_DISEASE_SESSION = None
_DISEASE_META = None
_DISEASE_ADVICE = None
_DISEASE_MULTICROP_ADVICE = None


def reset_disease_model():
    """Reset cached disease session and meta (useful for testing or cache invalidation)."""
    global _DISEASE_SESSION, _DISEASE_META, _DISEASE_ADVICE, _DISEASE_MULTICROP_ADVICE, _DISEASE_SESSIONS, _DISEASE_METAS
    _DISEASE_SESSION = None
    _DISEASE_META = None
    _DISEASE_ADVICE = None
    _DISEASE_MULTICROP_ADVICE = None
    _DISEASE_SESSIONS.clear()
    _DISEASE_METAS.clear()


def _get_disease_advice():
    global _DISEASE_ADVICE
    if _DISEASE_ADVICE is None and ADVICE_PATH.exists():
        with open(ADVICE_PATH, "r", encoding="utf-8") as f:
            _DISEASE_ADVICE = json.load(f)
    return _DISEASE_ADVICE


def _get_multicrop_advice():
    global _DISEASE_MULTICROP_ADVICE
    if _DISEASE_MULTICROP_ADVICE is None and ADVICE_MULTICROP_PATH.exists():
        with open(ADVICE_MULTICROP_PATH, "r", encoding="utf-8") as f:
            _DISEASE_MULTICROP_ADVICE = json.load(f)
    return _DISEASE_MULTICROP_ADVICE


def _get_disease_model(crop_key="paddy"):
    global _DISEASE_SESSION, _DISEASE_META, _DISEASE_SESSIONS, _DISEASE_METAS
    if crop_key == "paddy" and _DISEASE_SESSION is not None and _DISEASE_META is not None:
        return _DISEASE_SESSION, _DISEASE_META
    if crop_key in _DISEASE_SESSIONS and crop_key in _DISEASE_METAS:
        if crop_key == "paddy":
            _DISEASE_SESSION = _DISEASE_SESSIONS["paddy"]
            _DISEASE_META = _DISEASE_METAS["paddy"]
        return _DISEASE_SESSIONS[crop_key], _DISEASE_METAS[crop_key]

    crop_cfg = DISEASE_CROP_REGISTRY.get(crop_key)
    if not crop_cfg:
        return None, None

    if crop_key == "paddy":
        onnx_p = ONNX_PATH
        meta_p = META_PATH
    else:
        mdir = crop_cfg["model_dir"]
        if callable(mdir):
            mdir = mdir()
        onnx_p = mdir / crop_cfg["onnx_name"]
        meta_p = mdir / crop_cfg["meta_name"]

    if not onnx_p.exists() or not meta_p.exists():
        return None, None

    import onnxruntime as ort
    session = ort.InferenceSession(str(onnx_p))
    with open(meta_p, "r", encoding="utf-8") as f:
        meta = json.load(f)

    _DISEASE_SESSIONS[crop_key] = session
    _DISEASE_METAS[crop_key] = meta
    if crop_key == "paddy":
        _DISEASE_SESSION = session
        _DISEASE_META = meta
    return session, meta


@app.post("/disease/predict")
async def predict_disease(file: UploadFile = File(...), crop: str = Form(...)):
    """Paddy, Cassava, and Tomato leaf disease classification via ONNX runtime session.
    Never stores or logs the image.
    """
    crop_cfg = resolve_crop(crop)
    if crop_cfg is None:
        return {
            "supported": False,
            "message": f"Disease classification is only supported for Paddy, Cassava (Manioc) and Tomato (received '{crop}').",
        }

    canonical_crop = crop_cfg["crop_key"]
    session, meta = _get_disease_model(canonical_crop)
    if session is None or meta is None:
        raise HTTPException(status_code=503, detail="disease model not installed")

    MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (exceeds 5 MB limit)")

    allowed_mimes = {"image/jpeg", "image/jpg", "image/png"}
    if file.content_type and file.content_type.lower() not in allowed_mimes:
        raise HTTPException(status_code=415, detail="Unsupported media type (only JPEG and PNG accepted)")

    try:
        from PIL import Image, ImageOps
        img = Image.open(io.BytesIO(content))
        if img.format not in ("JPEG", "PNG"):
            raise HTTPException(status_code=415, detail="Unsupported image format (only JPEG and PNG accepted)")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=415, detail="Unsupported media type or corrupted image")

    # Image preprocessing as defined in meta / registry
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")

    if crop_cfg["resize_mode"] == "short_side":
        w, h = img.size
        target_short = 256
        if w < h:
            new_w = target_short
            new_h = int(target_short * h / w)
        else:
            new_h = target_short
            new_w = int(target_short * w / h)
        img = img.resize((new_w, new_h), resample=Image.Resampling.BILINEAR)

        crop_size = 224
        left = int(round((new_w - crop_size) / 2.0))
        top = int(round((new_h - crop_size) / 2.0))
        img = img.crop((left, top, left + crop_size, top + crop_size))

        arr = np.array(img, dtype=np.float32) / 255.0
        mean = np.array(meta.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
        std = np.array(meta.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)
        arr = (arr - mean) / std
        arr = np.transpose(arr, (2, 0, 1))
        input_tensor = np.expand_dims(arr, axis=0).astype(np.float32)
    else:
        # Existing paddy preprocessing path (squash to 256x256, center crop 224)
        raw_resize = meta.get("resize_to") if meta.get("resize_to") is not None else meta.get("resize", [256, 256])
        if isinstance(raw_resize, (int, float)):
            resize_dims = (int(raw_resize), int(raw_resize))
        else:
            resize_dims = (int(raw_resize[0]), int(raw_resize[1]))
        img = img.resize(resize_dims, resample=Image.Resampling.BILINEAR)

        raw_input_size = meta.get("input_size") if meta.get("input_size") is not None else meta.get("crop", 224)
        if isinstance(raw_input_size, (int, float)):
            crop_w, crop_h = int(raw_input_size), int(raw_input_size)
        else:
            crop_w, crop_h = int(raw_input_size[0]), int(raw_input_size[1])

        w, h = img.size
        left = (w - crop_w) // 2
        top = (h - crop_h) // 2
        img = img.crop((left, top, left + crop_w, top + crop_h))

        arr = np.array(img, dtype=np.float32) / 255.0
        mean = np.array(meta.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
        std = np.array(meta.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)
        arr = (arr - mean) / std
        arr = np.transpose(arr, (2, 0, 1))
        input_tensor = np.expand_dims(arr, axis=0).astype(np.float32)

    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name
    outputs = session.run([output_name], {input_name: input_tensor})
    logits = outputs[0][0]

    exp_logits = np.exp(logits - np.max(logits))
    probs = exp_logits / np.sum(exp_logits)

    classes = meta.get("classes") or meta.get("labels") or [f"class_{i}" for i in range(len(probs))]
    top_indices = np.argsort(probs)[::-1][:3]
    top3 = [
        {
            "label": format_disease_label(classes[idx] if idx < len(classes) else f"class_{idx}", crop_cfg),
            "probability": round(float(probs[idx]), 4),
        }
        for idx in top_indices
    ]

    if crop_cfg["threshold_source"] == "app_config":
        cfg = _read_disease_config()
        threshold_val = cfg.get("not_sure_threshold")
        if threshold_val is None:
            threshold_val = meta.get("not_sure_threshold", 0.6)
        threshold = float(threshold_val)
    else:
        threshold = float(meta.get("not_sure_threshold", 0.8))

    top_prob = float(probs[top_indices[0]])
    accepted = bool(top_prob >= threshold)

    if accepted:
        message = "Possible match, not a diagnosis. Check with an agricultural extension officer."
    else:
        message = "Not sure: try a clearer close-up of one leaf."

    metrics = meta.get("metrics") or meta.get("test")
    if isinstance(metrics, dict) and metrics:
        model_info = dict(metrics)
        if "date" in meta and "date" not in model_info:
            model_info["date"] = meta.get("date")
        if "test_macro_f1" not in model_info or model_info["test_macro_f1"] is None:
            model_info["test_macro_f1"] = meta.get("test_macro_f1", metrics.get("macro_f1"))
        if "test_accuracy" not in model_info or model_info["test_accuracy"] is None:
            model_info["test_accuracy"] = meta.get("test_accuracy", metrics.get("accuracy"))
    else:
        model_info = {
            "test_macro_f1": meta.get("test_macro_f1"),
            "test_accuracy": meta.get("test_accuracy"),
            "date": meta.get("date"),
        }

    res = {
        "supported": True,
        "top3": top3,
        "accepted": accepted,
        "threshold": threshold,
        "message": message,
        "model_info": model_info,
    }

    if crop_cfg.get("experimental", False):
        res["experimental"] = True
        res["crop"] = canonical_crop

    if accepted and crop_cfg.get("advice_available", False):
        if canonical_crop == "paddy":
            advice_dict = _get_disease_advice() or {}
            top_label = top3[0]["label"]
            advice_entry = advice_dict.get(top_label)
            if top_label == "normal" and (not advice_entry or advice_entry.get("status") == "no guidance source found"):
                advice_entry = {
                    "label": "normal",
                    "display_name": "Normal (Healthy)",
                    "kind": "healthy",
                    "summary": (
                        "Looks healthy in this photo. This is not a guarantee, especially for close-ups. "
                        "Check several leaves and contact your agricultural extension officer if symptoms continue."
                    ),
                    "what_to_do": [],
                    "when_to_get_help": "Contact your agricultural extension officer if symptoms spread, return, or you are unsure.",
                    "sources": [],
                    "status": "app note, not agronomic advice",
                }
            if advice_entry:
                res["advice"] = advice_entry
                res["advice_status"] = advice_entry.get("status", "draft, not expert reviewed")
        else:
            multicrop_dict = _get_multicrop_advice() or {}
            crop_advice = multicrop_dict.get(canonical_crop, {})
            raw_class = classes[top_indices[0]] if top_indices[0] < len(classes) else f"class_{top_indices[0]}"
            advice_entry = crop_advice.get(raw_class)
            if advice_entry:
                res["advice"] = advice_entry
                res["advice_status"] = advice_entry.get("status", "draft, not expert reviewed")

    return res

