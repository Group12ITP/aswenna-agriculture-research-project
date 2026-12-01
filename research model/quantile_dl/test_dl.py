"""
Unit tests for the PyTorch multi-task tabular quantile deep learning model.
Verifies:
  - Artifacts exist in models/dl/ (model.pt, encoders.joblib, scaler.joblib, config.json)
  - Network instantiation and weight loading
  - Output tensor shapes: 6 heads, each returning 3 non-crossing quantiles (5%, 50%, 95%)
  - Non-crossing guarantee: q05 <= q50 <= q95
  - Target inverse transformations return non-negative values
  - Results and coverage CSVs exist in outputs/ with valid metrics
"""

import json
from pathlib import Path
import joblib
import numpy as np
import pytest
import torch

import sys
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from train_dl_quantile import (
        MultiTaskQuantileTabularNet,
        TARGETS,
        TARGET_COL_MAP,
        CAT_COLS,
        NUM_COLS,
        encode_cats,
        inverse_transform_target,
    )
except ImportError:
    from train_dl import (
        MultiTaskQuantileTabularNet,
        TARGETS,
        TARGET_COL_MAP,
        CAT_COLS,
        NUM_COLS,
        encode_cats,
        inverse_transform_target,
    )

if (BASE_DIR / "dl").exists():
    DL_DIR = BASE_DIR / "dl"
elif (BASE_DIR / "models" / "dl").exists():
    DL_DIR = BASE_DIR / "models" / "dl"
else:
    DL_DIR = Path("models/dl")



def test_dl_artifacts_exist():
    assert (DL_DIR / "model.pt").exists(), "models/dl/model.pt is missing"
    assert (DL_DIR / "encoders.joblib").exists(), "models/dl/encoders.joblib is missing"
    assert (DL_DIR / "scaler.joblib").exists(), "models/dl/scaler.joblib is missing"
    assert (DL_DIR / "config.json").exists(), "models/dl/config.json is missing"


def test_dl_model_forward_and_quantiles():
    config = json.loads((DL_DIR / "config.json").read_text())
    encoders = joblib.load(DL_DIR / "encoders.joblib")
    scaler = joblib.load(DL_DIR / "scaler.joblib")

    emb_dims = {c: tuple(dim) for c, dim in config["emb_dims"].items()}
    model = MultiTaskQuantileTabularNet(emb_dims, len(NUM_COLS), TARGETS)
    model.load_state_dict(torch.load(DL_DIR / "model.pt", weights_only=True))
    model.eval()

    sample_dict = {
        "Crop": ["Paddy", "Maize"],
        "District": ["Anuradhapura", "Kurunegala"],
        "Season": ["Maha", "Yala"],
        "Irrigation_Type": ["Irrigated", "Rainfed"],
        "area_acres": [1.0, 2.5],
        "Year": [2024.0, 2025.0],
    }

    import pandas as pd
    sample_df = pd.DataFrame(sample_dict)

    x_cat = encode_cats(sample_df, encoders)
    x_num = torch.tensor(scaler.transform(sample_df[NUM_COLS].values), dtype=torch.float32)

    with torch.no_grad():
        preds = model(x_cat, x_num)

    assert set(preds.keys()) == set(TARGETS), f"Expected targets {TARGETS}, got {list(preds.keys())}"

    for t in TARGETS:
        out = preds[t].numpy()
        assert out.shape == (2, 3), f"Target {t} output shape should be (2, 3), got {out.shape}"

        # Test non-crossing: q05 <= q50 <= q95
        q05 = out[:, 0]
        q50 = out[:, 1]
        q95 = out[:, 2]

        assert np.all(q05 <= q50 + 1e-6), f"Quantile crossing: q05 > q50 for target {t}"
        assert np.all(q50 <= q95 + 1e-6), f"Quantile crossing: q50 > q95 for target {t}"

        # Test inverse-transformed outputs are non-negative
        inv_out = inverse_transform_target(t, out)
        assert np.all(inv_out >= 0.0), f"Negative value returned after inverse transform for {t}"


def test_dl_csv_reports():
    res_path = BASE_DIR / "results_dl.csv"
    cov_path = BASE_DIR / "coverage_dl.csv"

    if not res_path.exists():
        res_path = Path("outputs/results_dl.csv")
    if not cov_path.exists():
        cov_path = Path("outputs/coverage_dl.csv")

    assert res_path.exists(), f"{res_path} does not exist"
    assert cov_path.exists(), f"{cov_path} does not exist"

    import pandas as pd
    rdf = pd.read_csv(res_path)
    cdf = pd.read_csv(cov_path)

    expected_cols_res = {"split", "target", "MAE", "RMSE", "R2", "MAPE", "n"}
    expected_cols_cov = {"split", "target", "coverage_90", "mean_width", "median_width", "n"}

    assert expected_cols_res.issubset(set(rdf.columns)), f"Missing columns in results_dl.csv: {expected_cols_res - set(rdf.columns)}"
    assert expected_cols_cov.issubset(set(cdf.columns)), f"Missing columns in coverage_dl.csv: {expected_cols_cov - set(cdf.columns)}"

    assert set(rdf["split"].unique()) == {"random_test", "district_held_out"}
    assert set(cdf["split"].unique()) == {"random_test", "district_held_out"}

    expected_targets = set(TARGET_COL_MAP.values())
    assert set(rdf["target"].unique()) == expected_targets
    assert set(cdf["target"].unique()) == expected_targets

    # Check that coverage on random_test is generally healthy (> 0.85)
    random_cov = cdf[cdf["split"] == "random_test"].set_index("target")["coverage_90"]
    for tgt in expected_targets:
        assert random_cov[tgt] >= 0.85, f"Random test coverage too low for {tgt}: {random_cov[tgt]}"


if __name__ == "__main__":
    test_dl_artifacts_exist()
    test_dl_model_forward_and_quantiles()
    test_dl_csv_reports()
    print("All DL unit tests passed successfully!")
