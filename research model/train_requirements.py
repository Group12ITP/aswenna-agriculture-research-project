"""
SO2 - Pre-cultivation input-requirement predictor (seed, fertilizer, labour, wage)
Trains baselines + ML models, validates with leave-one-year-out and leave-one-district-out CV,
adds pooled-OOF conformal prediction intervals, saves final models for the API.

Changes vs original:
  v2 - conformal calibration now uses pooled out-of-fold residuals from ALL CV folds
       (replaces the single 25%-split-per-fold approach that left ~40 calibration points).
     - Wage_rate is trained on log1p(y) and back-transformed, reducing interval width.

Run:  python train_requirements.py --csv coc_model_ready.csv --scope paddy
      python train_requirements.py --csv coc_model_ready.csv --scope pooled
"""
import argparse, json, warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

warnings.filterwarnings("ignore")
SEED = 42
ALPHA = 0.10  # 90% prediction intervals
CAT = ["District", "Season", "Irrigation_Type"]  # Crop added in pooled scope
NUM = ["Year"]

# Targets that benefit from log-transform (right-skewed, strictly positive)
LOG_TARGETS = {"Wage_rate"}

# Flag to drop national aggregates and unrepresentative single rows
EXCLUDE_AGGREGATES = True

# ----------------------------------------------------------------------------- data
def total_or_split(df, total_col, split_cols):
    """Use the reported total; only when it is missing fall back to basal+top.
    (Total columns already equal basal+top, so summing all three double counts.)"""
    split = df[[c for c in split_cols if c in df.columns]].sum(axis=1, min_count=1)
    return df[total_col].fillna(split)


def load(csv, scope, exclude_aggregates=EXCLUDE_AGGREGATES):
    df = pd.read_csv(csv)
    df["Year"] = df["Year_Start"]
    if scope == "paddy":
        df = df[df["Crop"] == "Paddy"].copy()
    if exclude_aggregates:
        # Drop Whole Island (aggregate) and the single Ampara row from modelling data, CV, and calibration
        # Mahaweli systems (Mahaweli System B, C, H) are retained as survey regions;
        # any Mahaweli-to-district mapping is marked as unverified.
        df = df[df["District"] != "Whole Island"]
        if scope == "paddy":
            df = df[df["District"] != "Ampara"]
        else:
            df = df[~((df["Crop"] == "Paddy") & (df["District"] == "Ampara"))]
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
    return df


TARGETS = ["Seed_kg_ac", "Urea_kg_ac", "TSP_kg_ac", "MOP_kg_ac", "Labour_days_ac", "Hired_share", "Wage_rate"]

from model_utils import LogTargetWrapper

# ----------------------------------------------------------------------------- models
def make_model(name, cat, num):
    if name == "Ridge":
        pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)])
        return Pipeline([("p", pre), ("m", Ridge(alpha=3.0))])
    if name == "RandomForest":
        pre = ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat), ("n", "passthrough", num)])
        return Pipeline([("p", pre), ("m", RandomForestRegressor(300, min_samples_leaf=2, random_state=SEED, n_jobs=-1))])
    if name == "GradientBoosting":
        enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=np.nan, encoded_missing_value=np.nan)
        pre = ColumnTransformer([("c", enc, cat), ("n", "passthrough", num)])
        mask = [True] * len(cat) + [False] * len(num)
        return Pipeline([("p", pre), ("m", HistGradientBoostingRegressor(
            max_depth=3, learning_rate=0.05, max_iter=200, min_samples_leaf=8,
            categorical_features=mask, random_state=SEED))])
    raise ValueError(name)


MODELS = ["Ridge", "RandomForest", "GradientBoosting"]


class MedianBaseline:
    """Median baseline with a fair fall-back chain for unseen districts:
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


class GlobalMedian:
    def fit(self, X, y): self.g = y.median(); return self
    def predict(self, X): return np.full(len(X), self.g)


def build(name, cat, num, use_crop, log_target=False):
    """Build a model by name. If log_target=True, wraps ML models in LogTargetWrapper."""
    if name == "GlobalMedian": return GlobalMedian()
    if name == "DistrictSeasonMedian": return MedianBaseline(use_crop=use_crop)
    m = make_model(name, cat, num)
    return LogTargetWrapper(m) if log_target else m

# ----------------------------------------------------------------------------- metrics
def metrics(y, p):
    mape = np.mean(np.abs(y - p) / np.maximum(np.abs(y), 1e-9)) * 100
    return dict(MAE=mean_absolute_error(y, p), RMSE=mean_squared_error(y, p) ** 0.5,
                MAPE=mape, R2=r2_score(y, p) if len(y) > 2 else np.nan)


def cv_splits(df, scheme):
    if scheme == "year":
        return list(LeaveOneGroupOut().split(df, groups=df["Year"]))
    if scheme in ("district", "lodo"):
        return list(LeaveOneGroupOut().split(df, groups=df["District"]))
    return list(GroupKFold(n_splits=min(5, df["District"].nunique())).split(df, groups=df["District"]))


def pooled_conformal_q(residuals):
    """Compute the (1-ALPHA) quantile from pooled OOF residuals using the
    finite-sample corrected formula: ceil((n+1)*(1-alpha)) / n, capped at 1.0.

    Using ALL fold residuals (not a single 25% split) gives a much more
    stable quantile estimate — especially important for small datasets.
    """
    n = len(residuals)
    level = min(1.0, np.ceil((n + 1) * (1 - ALPHA)) / n)
    return float(np.quantile(residuals, level))

# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--scope", choices=["paddy", "pooled"], default="paddy")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--exclude-aggregates", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--report-only", action="store_true", default=False,
                    help="Report-only mode: write metrics/reports to --out, do not touch deployed outputs/models/")
    a = ap.parse_args()
    out = Path(a.out)
    if a.report_only:
        assert out.resolve() != Path("outputs").resolve() and out.resolve() != (Path("outputs") / "models").resolve(), \
            "Dump guard: report-only mode is blocked from writing to outputs/models/."
    (out / "models").mkdir(parents=True, exist_ok=True)

    use_crop = a.scope == "pooled"
    cat = (["Crop"] if use_crop else []) + CAT
    num = NUM
    df = load(a.csv, a.scope, exclude_aggregates=a.exclude_aggregates)
    feats = cat + num
    print(f"scope={a.scope} rows={len(df)}")

    rows, cover_rows, final_info = [], [], {}
    for t in TARGETS:
        log_t = t in LOG_TARGETS
        d = df[df[t].notna()].reset_index(drop=True)
        if len(d) < 60:
            print(f"skip {t}: only {len(d)} rows"); continue
        X, y = d[feats], d[t]

        for scheme in ["year", "district"]:
            splits = cv_splits(d, scheme)

            # ---- prediction accuracy CV (all models including baselines) ----
            oof_by_model = {}
            for name in ["GlobalMedian", "DistrictSeasonMedian"] + MODELS:
                oof = np.zeros(len(d))
                for tr, te in splits:
                    oof[te] = build(name, cat, num, use_crop, log_target=(log_t and name in MODELS)).fit(
                        X.iloc[tr], y.iloc[tr]).predict(X.iloc[te])
                rows.append(dict(scope=a.scope, target=t, cv=scheme, model=name, n=len(d), **metrics(y.values, oof)))
                if name in MODELS:
                    oof_by_model[name] = oof

            # ---- pooled-OOF conformal coverage for ML models ---------------
            # Strategy: accumulate (y_true, y_pred) over all folds, then
            # compute one quantile from ALL OOF residuals, then check what
            # fraction of OOF points fall inside that band (leave-one-out coverage).
            for name in MODELS:
                oof_pred = oof_by_model[name]
                oof_res = np.abs(y.values - oof_pred)   # all N residuals
                q = pooled_conformal_q(oof_res)
                coverage = float(np.mean(oof_res <= q))
                
                # Nested coverage: for each held-out fold, compute quantile on OTHER folds' residuals
                nested_covs = []
                for tr, te in splits:
                    q_nested = pooled_conformal_q(oof_res[tr])
                    nested_covs.extend(list(oof_res[te] <= q_nested))
                nested_coverage = float(np.mean(nested_covs))

                cover_rows.append(dict(scope=a.scope, target=t, cv=scheme, model=name,
                                       coverage_90_pooled=round(coverage, 4),
                                       coverage_90_nested=round(nested_coverage, 4),
                                       mean_width=round(2 * q, 4),
                                       n_cal=len(oof_res)))

    res = pd.DataFrame(rows)
    base = res[res.model == "DistrictSeasonMedian"].set_index(["target", "cv"])["MAE"]
    res["skill_vs_DSmedian"] = 1 - res.apply(lambda r: r.MAE / base[(r.target, r.cv)], axis=1)
    cov_df = pd.DataFrame(cover_rows)
    res.round(4).to_csv(out / f"results_{a.scope}.csv", index=False)
    cov_df.round(4).to_csv(out / f"coverage_{a.scope}.csv", index=False)

    # ---- final models: best by year-CV MAE, full-data fit, pooled OOF q ----
    for t in res.target.unique():
        log_t = t in LOG_TARGETS
        best = res[(res.target == t) & (res.cv == "year") & res.model.isin(MODELS)].sort_values("MAE").iloc[0]
        d = df[df[t].notna()].reset_index(drop=True); X, y = d[feats], d[t]
        oof = np.zeros(len(d))
        for tr, te in cv_splits(d, "year"):
            oof[te] = build(best.model, cat, num, use_crop, log_target=log_t).fit(
                X.iloc[tr], y.iloc[tr]).predict(X.iloc[te])
        # Pooled OOF quantile — consistent with CV reporting
        q = pooled_conformal_q(np.abs(y.values - oof))
        model = build(best.model, cat, num, use_crop, log_target=log_t).fit(X, y)
        # Guard: tree training must never produce DL wrapper objects
        from model_utils import DLTreeFallbackWrapper
        assert not isinstance(model, DLTreeFallbackWrapper), \
            f"BUG: tree training produced DLTreeFallbackWrapper for {t}. " \
            "DL artifacts must only be saved to dl_* or models/dl/ paths."
        # Dump guard: block writing to outputs/models/ when running in report-only mode
        if a.report_only:
            assert out.resolve() != Path("outputs").resolve() and out.resolve() != (Path("outputs") / "models").resolve(), \
                "Dump guard: report-only mode is blocked from writing to outputs/models/."
        dest = out / "models" / f"{a.scope}_{t}.joblib"
        joblib.dump(model, dest)
        joblib.dump(model, out / "models" / f"{a.scope}_{t}_tree.joblib")
        crop_counts = d.groupby("Crop").size().to_dict() if use_crop else {"Paddy": int(len(d))}
        final_info[t] = dict(model=best.model,
                             log_transformed=(log_t and best.model in MODELS),
                             interval_halfwidth_90=float(q),
                             cv_MAE=float(best.MAE),
                             skill_vs_baseline=float(best.skill_vs_DSmedian),
                             n_rows=int(len(d)),
                             crop_counts={k: int(v) for k, v in crop_counts.items()})

    categories = {c: [x for x in sorted(df[c].dropna().astype(str).unique().tolist())
                      if not (c == "District" and x in ("Whole Island", "Ampara"))] for c in cat}
    json.dump(dict(scope=a.scope, features=feats, alpha=ALPHA, max_year=int(df["Year"].max()),
                   min_year=int(df["Year"].min()), categories=categories, targets=final_info),
              open(out / "models" / f"{a.scope}_meta.json", "w"), indent=2)

    pd.set_option("display.width", 200)
    print("\n== Leave-one-year-out (MAE, skill vs district-season median) ==")
    s = res[res.cv == "year"].pivot(index="target", columns="model", values="MAE").round(2)
    print(s.to_string())
    print("\n== Skill score (positive = better than baseline) ==")
    print(res[res.cv == "year"].pivot(index="target", columns="model", values="skill_vs_DSmedian").round(3).to_string())
    print("\n== Unseen-district CV (MAE) ==")
    print(res[res.cv == "district"].pivot(index="target", columns="model", values="MAE").round(2).to_string())
    print("\n== 90% interval coverage (leave-one-year-out) ==")
    print("Pooled-OOF Coverage:")
    print(cov_df[cov_df.cv == "year"].pivot(index="target", columns="model", values="coverage_90_pooled").round(3).to_string())
    print("\nNested Coverage (quantile from other folds):")
    print(cov_df[cov_df.cv == "year"].pivot(index="target", columns="model", values="coverage_90_nested").round(3).to_string())
    print("\n== 90% interval mean full-width (leave-one-year-out) ==")
    print(cov_df[cov_df.cv == "year"].pivot(index="target", columns="model", values="mean_width").round(2).to_string())
    print("\n== Final model interval half-widths (from full pooled-OOF) ==")
    for t2, v in final_info.items():
        log_flag = " [log]" if v.get("log_transformed") else ""
        print(f"  {t2:20s}  model={v['model']:20s}  halfwidth={v['interval_halfwidth_90']:8.2f}{log_flag}")

    try:  # quick summary plot
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        sk = res[(res.cv == "year") & res.model.isin(MODELS)].pivot(index="target", columns="model", values="skill_vs_DSmedian")
        ax = sk.plot.bar(figsize=(9, 4)); ax.axhline(0, color="k", lw=.8)
        ax.set_ylabel("Skill vs district-season median"); ax.set_title(f"Leave-one-year-out skill ({a.scope})")
        plt.tight_layout(); plt.savefig(out / f"skill_{a.scope}.png", dpi=150)
    except Exception as e:
        print("plot skipped:", e)


if __name__ == "__main__":
    main()
