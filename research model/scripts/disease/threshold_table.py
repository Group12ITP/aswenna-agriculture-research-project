"""
Generate threshold_note.md analyzing coverage and precision-on-accepted
at thresholds 0.3 and 0.8 on validation and test splits.
"""

import json
import datetime
from pathlib import Path
import pandas as pd
import numpy as np

VAL_PROBS_PATH = Path("outputs/disease/kaggle_out/val_probs.csv")
TEST_PROBS_PATH = Path("outputs/disease/kaggle_out/test_probs.csv")
META_PATH = Path("outputs/disease/kaggle_out/paddy_meta.json")
OUT_NOTE_PATH = Path("outputs/disease/threshold_note.md")


def compute_metrics_at_thresholds(csv_path: Path):
    df = pd.read_csv(csv_path)
    prob_cols = [c for c in df.columns if c.startswith("p_")]
    class_names = [c.replace("p_", "") for c in prob_cols]

    probs = df[prob_cols].values
    max_probs = np.max(probs, axis=1)
    pred_indices = np.argmax(probs, axis=1)
    pred_labels = [class_names[i] for i in pred_indices]
    true_labels = df["label"].values
    correct = (np.array(pred_labels) == true_labels)

    total = len(df)
    results = {}
    for t in [0.3, 0.8]:
        accepted = max_probs >= t
        num_accepted = int(np.sum(accepted))
        cov = float(num_accepted / total)
        prec = float(np.sum(correct[accepted]) / num_accepted) if num_accepted > 0 else 0.0
        results[t] = {
            "total": total,
            "accepted": num_accepted,
            "coverage": cov,
            "precision": prec,
        }
    return results


def main():
    val_metrics = compute_metrics_at_thresholds(VAL_PROBS_PATH)
    test_metrics = compute_metrics_at_thresholds(TEST_PROBS_PATH)

    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    meta_mtime = datetime.datetime.fromtimestamp(META_PATH.stat().st_mtime).isoformat()
    meta_threshold = meta.get("not_sure_threshold")
    meta_target_prec = meta.get("threshold_target_precision")
    meta_cov_metric = meta.get("metrics", {}).get("test_coverage_at_threshold")
    meta_prec_metric = meta.get("metrics", {}).get("test_precision_at_threshold")

    content = fr"""# Paddy Disease Threshold Comparison & Verification Note

## 1. Metadata Details (`outputs/disease/kaggle_out/paddy_meta.json`)
- **File Modified Time**: `{meta_mtime}`
- **`not_sure_threshold`**: `{meta_threshold}`
- **`threshold_target_precision`**: `{meta_target_prec}`
- **`metrics.test_coverage_at_threshold`**: `{meta_cov_metric}`
- **`metrics.test_precision_at_threshold`**: `{meta_prec_metric}`

---

## 2. Coverage & Precision-on-Accepted at Thresholds 0.3 and 0.8

| Split | Threshold | Total Images | Accepted Images | Coverage | Precision-on-Accepted |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Validation** | 0.3 | {val_metrics[0.3]['total']} | {val_metrics[0.3]['accepted']} | {val_metrics[0.3]['coverage']:.4f} ({val_metrics[0.3]['coverage']*100:.2f}%) | {val_metrics[0.3]['precision']:.4f} ({val_metrics[0.3]['precision']*100:.2f}%) |
| **Validation** | 0.8 | {val_metrics[0.8]['total']} | {val_metrics[0.8]['accepted']} | {val_metrics[0.8]['coverage']:.4f} ({val_metrics[0.8]['coverage']*100:.2f}%) | {val_metrics[0.8]['precision']:.4f} ({val_metrics[0.8]['precision']*100:.2f}%) |
| **Test** | 0.3 | {test_metrics[0.3]['total']} | {test_metrics[0.3]['accepted']} | {test_metrics[0.3]['coverage']:.4f} ({test_metrics[0.3]['coverage']*100:.2f}%) | {test_metrics[0.3]['precision']:.4f} ({test_metrics[0.3]['precision']*100:.2f}%) |
| **Test** | 0.8 | {test_metrics[0.8]['total']} | {test_metrics[0.8]['accepted']} | {test_metrics[0.8]['coverage']:.4f} ({test_metrics[0.8]['coverage']*100:.2f}%) | {test_metrics[0.8]['precision']:.4f} ({test_metrics[0.8]['precision']*100:.2f}%) |

---

## 3. Key Observations & Threshold Provenance
1. **`paddy_metrics.md reports threshold 0.3`**: The original test metrics document `paddy_metrics.md` documented the initial baseline threshold of 0.3 chosen on the validation split.
2. **`the app uses the value in paddy_meta.json`**: When serving leaf predictions at `/disease/predict`, `app.py` dynamically loads the `not_sure_threshold` key from `paddy_meta.json` (which is `0.8`).
3. **`the meta fields test_coverage_at_threshold and test_precision_at_threshold describe 0.3`**: In `paddy_meta.json`, `test_coverage_at_threshold = 1.0` and `test_precision_at_threshold = 0.9540155440414507` describe the test evaluation at the original threshold of 0.3 (where all 1,544 test images had top confidence $\ge 0.3$).
4. **`app.py falls back to 0.6 only if the key is missing`**: In `app.py`, `threshold = float(meta.get("not_sure_threshold", 0.6))` specifies a fallback default of 0.6, which is only used if `not_sure_threshold` is absent from the metadata file.
"""

    OUT_NOTE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_NOTE_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Written threshold note to {OUT_NOTE_PATH}")
    print("\n--- Summary Table ---")
    print(f"Val  @ 0.3: Coverage = {val_metrics[0.3]['coverage']:.4f}, Precision = {val_metrics[0.3]['precision']:.4f}")
    print(f"Val  @ 0.8: Coverage = {val_metrics[0.8]['coverage']:.4f}, Precision = {val_metrics[0.8]['precision']:.4f}")
    print(f"Test @ 0.3: Coverage = {test_metrics[0.3]['coverage']:.4f}, Precision = {test_metrics[0.3]['precision']:.4f}")
    print(f"Test @ 0.8: Coverage = {test_metrics[0.8]['coverage']:.4f}, Precision = {test_metrics[0.8]['precision']:.4f}")


if __name__ == "__main__":
    main()
