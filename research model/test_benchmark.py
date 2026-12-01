"""
test_benchmark.py - Verification tests for the 25-model benchmark:
1. Model count == 25
2. No test-fold leakage check (shuffle-labels sanity run: skill must be <= 0)
3. Deployed models' SHA-256 unchanged
"""

import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("xgboost")
pytest.importorskip("lightgbm")
pytest.importorskip("catboost")

from scripts.benchmark import MODEL_NAMES, build_model
import train_requirements as tr

EXPECTED_DEPLOYED_HASHES = {
  "dl_paddy_Hired_share.joblib": "15b1026bd2d97d9440cfa980b024ced111bd88d2eb55415160e03e5a77f0ce2b",
  "dl_paddy_Labour_days_ac.joblib": "9b257ea16a078272fccc8a6832e70cadc35130d56fb4f741f85b66b1dbc44b08",
  "dl_paddy_meta.json": "93cc0af44617faa5d18dd146efd16ed7823f28ea4317f9a4803796c4f0d85e75",
  "dl_paddy_MOP_kg_ac.joblib": "20c98874d207ff6b8715cebff116356e5b23ee07e84cc90e8d4bac6bf2c52ccd",
  "dl_paddy_Seed_kg_ac.joblib": "56c5c7874fb180cb0980cfc551e967274950e1ac0a7c98b5a387241858936693",
  "dl_paddy_TSP_kg_ac.joblib": "d03952af9e86bd4455761f26b71472372a42a52ad4fd716633b142d668d20bd8",
  "dl_paddy_Urea_kg_ac.joblib": "e9b3180d939189677380faa402a07ceb1a79e40e78148fdbca40dba4237f3d8c",
  "dl_paddy_Wage_rate.joblib": "19acaf156b06cc8a3850cbfdbbe812a55b4c13d8a2fc813590f275d1923a496e",
  "dl_pooled_Hired_share.joblib": "d8adec02e5289e194d1deab0ea5400fd3d4b8425e135e049fd1c70d7327d6810",
  "dl_pooled_Labour_days_ac.joblib": "7dedcac1780db01f6895ea8839d6157777d39625bf432bd2fb653a40f916c95e",
  "dl_pooled_meta.json": "8bc3a712b5b68d03c4a8701e5943af0686d6cda15bd1417ff900e1c76fa825c8",
  "dl_pooled_MOP_kg_ac.joblib": "3f9c9b57fa347e2bb60af7e9ec14140d240c483b77dc6bb446fbb710bdf468ee",
  "dl_pooled_Seed_kg_ac.joblib": "88dd1481ac9dfd3f4c972073758d6c2c3bad30f2b256519b243acf7703988730",
  "dl_pooled_TSP_kg_ac.joblib": "42ed4d4f2dd0ce3752e78e81329c61adfaa62b63a0ae7264e27c9d4a4fd97062",
  "dl_pooled_Urea_kg_ac.joblib": "2b3902d875243984d72b4e119eeb046c6ccd42a927bb7807e180ad52d4537342",
  "dl_pooled_Wage_rate.joblib": "6ca6a6c59bc15c068d82c177146060193e1e89692fbbaabe82ca4ff3477544e3",
  "paddy_Hired_share.joblib": "e35483ac3712cf42d84ff076a842779d00e95f0034a2f162f7893b1894f0ffe8",
  "paddy_Hired_share_tree.joblib": "e35483ac3712cf42d84ff076a842779d00e95f0034a2f162f7893b1894f0ffe8",
  "paddy_Labour_days_ac.joblib": "2bc3c4a564c1026a75d919aa5792b3c3972fea18aa862e1536592a012d91f345",
  "paddy_Labour_days_ac_tree.joblib": "2bc3c4a564c1026a75d919aa5792b3c3972fea18aa862e1536592a012d91f345",
  "paddy_meta.json": "fda1738f44c795a643fd5c8a29a417c98e07d280a5b3acda86f1894e11e67c2f",
  "paddy_MOP_kg_ac.joblib": "8663cc52dc4f8fb8d16a00f446bab9b962e848dccf711070a723345f5e9ce0c7",
  "paddy_MOP_kg_ac_tree.joblib": "8663cc52dc4f8fb8d16a00f446bab9b962e848dccf711070a723345f5e9ce0c7",
  "paddy_Seed_kg_ac.joblib": "86afabea4f78d0a3398a51886c654e8bdbf2f47450d5c8e5935115b4534fd2bd",
  "paddy_Seed_kg_ac_tree.joblib": "86afabea4f78d0a3398a51886c654e8bdbf2f47450d5c8e5935115b4534fd2bd",
  "paddy_TSP_kg_ac.joblib": "15cdcf281b5184387970b7ff57ddc014a044ccab3f7378786891b092d3f0dc81",
  "paddy_TSP_kg_ac_tree.joblib": "15cdcf281b5184387970b7ff57ddc014a044ccab3f7378786891b092d3f0dc81",
  "paddy_Urea_kg_ac.joblib": "880b5bf3264bac2255103dcb9450dc2c7e9d40236ab495f0ff97e7502b6a0a58",
  "paddy_Urea_kg_ac_tree.joblib": "880b5bf3264bac2255103dcb9450dc2c7e9d40236ab495f0ff97e7502b6a0a58",
  "paddy_Wage_rate.joblib": "aa108eb5536682d88bfa357a1c6ae9a8675d092d67ce5ca286d2af211d7cbb58",
  "paddy_Wage_rate_tree.joblib": "aa108eb5536682d88bfa357a1c6ae9a8675d092d67ce5ca286d2af211d7cbb58",
  "pooled_Hired_share.joblib": "3f467d831a8f7f37ec68420a3d89badd097d5e6e5443a7de6e7da173f39c9979",
  "pooled_Hired_share_tree.joblib": "3f467d831a8f7f37ec68420a3d89badd097d5e6e5443a7de6e7da173f39c9979",
  "pooled_Labour_days_ac.joblib": "585da2ac270956872521556adaf6f23486e136456a7f642c2b4f86a0ab7aafca",
  "pooled_Labour_days_ac_tree.joblib": "585da2ac270956872521556adaf6f23486e136456a7f642c2b4f86a0ab7aafca",
  "pooled_meta.json": "e405ede5ccd795a9462a9811e5439f18d0ab7af1a110c234b062577a0cd39f2d",
  "pooled_MOP_kg_ac.joblib": "ff793a4160aa6db210e0110c5ca1456cdd7786882087d3d690e5792b0f2dd1f6",
  "pooled_MOP_kg_ac_tree.joblib": "ff793a4160aa6db210e0110c5ca1456cdd7786882087d3d690e5792b0f2dd1f6",
  "pooled_Seed_kg_ac.joblib": "68ae1ade7aaa36e38edfd23e2ead8415ba685425528374d1565e379ce9252abb",
  "pooled_Seed_kg_ac_tree.joblib": "68ae1ade7aaa36e38edfd23e2ead8415ba685425528374d1565e379ce9252abb",
  "pooled_TSP_kg_ac.joblib": "779615c5ca8534b2d051131071a4588ecfb57ec5eacc6a252ec8c263f5d07106",
  "pooled_TSP_kg_ac_tree.joblib": "779615c5ca8534b2d051131071a4588ecfb57ec5eacc6a252ec8c263f5d07106",
  "pooled_Urea_kg_ac.joblib": "d47b650cd7ab5b1e7f6f48314f85cf4d7ba789738c6352441a94773a928d3ed7",
  "pooled_Urea_kg_ac_tree.joblib": "d47b650cd7ab5b1e7f6f48314f85cf4d7ba789738c6352441a94773a928d3ed7",
  "pooled_Wage_rate.joblib": "287b30fd353860b3431c2d03bf4c6aacfc6f3e9c68455963e9922564b6a9fc07",
  "pooled_Wage_rate_tree.joblib": "287b30fd353860b3431c2d03bf4c6aacfc6f3e9c68455963e9922564b6a9fc07"
}


def test_model_count():
    """Verify exactly 25 models are specified with unique names."""
    assert len(MODEL_NAMES) == 25, f"Expected 25 models, got {len(MODEL_NAMES)}"
    assert len(set(MODEL_NAMES)) == 25, "Duplicate model names found in MODEL_NAMES"


def test_deployed_models_sha256_unchanged():
    """Verify that all 47 deployed model artifacts in outputs/models remain bitwise identical."""
    models_dir = Path("outputs/models")
    assert models_dir.exists(), "outputs/models directory does not exist"

    current_files = sorted([p for p in models_dir.glob("*") if p.is_file()])
    assert len(current_files) == len(EXPECTED_DEPLOYED_HASHES), (
        f"File count mismatch in outputs/models: {len(current_files)} vs {len(EXPECTED_DEPLOYED_HASHES)}"
    )

    for p in current_files:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        expected = EXPECTED_DEPLOYED_HASHES.get(p.name)
        assert expected is not None, f"Unexpected file found in outputs/models: {p.name}"
        assert h == expected, f"SHA-256 mismatch for deployed model {p.name}: got {h}, expected {expected}"


def test_no_test_fold_leakage_shuffle_sanity():
    """
    Sanity run with randomly shuffled labels:
    If evaluation is leak-free, an ML model trained on randomly permuted targets
    cannot achieve positive skill vs the baseline (mean skill over 10 shuffles <= 0,
    with a per-run tolerance of <= 0.05).
    """
    df = tr.load("coc_model_ready.csv", "paddy")
    t = "Seed_kg_ac"
    d = df[df[t].notna()].reset_index(drop=True)
    cat = tr.CAT
    num = tr.NUM
    feats = cat + num
    splits = tr.cv_splits(d, "year")

    # Evaluate across 10 random shuffles
    seeds = [42, 0, 1, 100, 123, 200, 300, 500, 600, 700]
    skills = []

    for s in seeds:
        rng = np.random.RandomState(s)
        y_shuffled = rng.permutation(d[t].values)
        oof_baseline = np.zeros(len(d))
        oof_rf = np.zeros(len(d))

        for tr_idx, te_idx in splits:
            X_tr = d.iloc[tr_idx][feats]
            y_tr = y_shuffled[tr_idx]
            X_te = d.iloc[te_idx][feats]

            # Baseline
            base = tr.MedianBaseline(use_crop=False)
            base.fit(X_tr, pd.Series(y_tr))
            oof_baseline[te_idx] = base.predict(X_te)

            # ML model (RandomForest)
            rf = build_model("RandomForest", cat, num, use_crop=False, fast_mode=True)
            rf.fit(X_tr, y_tr)
            oof_rf[te_idx] = rf.predict(X_te)

        mae_base = float(np.mean(np.abs(y_shuffled - oof_baseline)))
        mae_rf = float(np.mean(np.abs(y_shuffled - oof_rf)))
        skill = 1.0 - (mae_rf / mae_base)
        skills.append(skill)

        # Per-run tolerance check
        assert skill <= 0.05, f"Data leakage detected! Shuffle seed {s} produced skill: {skill:.4f} > 0.05"

    mean_skill = float(np.mean(skills))
    print(f"\n10-shuffle sanity run: max_skill={max(skills):.4f}, mean_skill={mean_skill:.4f}")
    assert mean_skill <= 0.0, f"Data leakage detected! Mean skill over 10 shuffles is positive: {mean_skill:.4f} > 0"
