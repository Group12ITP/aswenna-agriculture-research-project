# Paddy Disease Threshold Comparison & Verification Note

## 1. Metadata Details (`outputs/disease/kaggle_out/paddy_meta.json`)
- **File Modified Time**: `2026-10-24T21:20:21.796791`
- **`not_sure_threshold`**: `0.8`
- **`threshold_target_precision`**: `0.98`
- **`metrics.test_coverage_at_threshold`**: `1.0`
- **`metrics.test_precision_at_threshold`**: `0.9540155440414507`

---

## 2. Coverage & Precision-on-Accepted at Thresholds 0.3 and 0.8

| Split | Threshold | Total Images | Accepted Images | Coverage | Precision-on-Accepted |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Validation** | 0.3 | 1452 | 1452 | 1.0000 (100.00%) | 0.9690 (96.90%) |
| **Validation** | 0.8 | 1452 | 1387 | 0.9552 (95.52%) | 0.9805 (98.05%) |
| **Test** | 0.3 | 1544 | 1544 | 1.0000 (100.00%) | 0.9540 (95.40%) |
| **Test** | 0.8 | 1544 | 1463 | 0.9475 (94.75%) | 0.9802 (98.02%) |

---

## 3. Key Observations & Threshold Provenance
1. **`paddy_metrics.md reports threshold 0.3`**: The original test metrics document `paddy_metrics.md` documented the initial baseline threshold of 0.3 chosen on the validation split.
2. **`the app uses the value in paddy_meta.json`**: When serving leaf predictions at `/disease/predict`, `app.py` dynamically loads the `not_sure_threshold` key from `paddy_meta.json` (which is `0.8`).
3. **`the meta fields test_coverage_at_threshold and test_precision_at_threshold describe 0.3`**: In `paddy_meta.json`, `test_coverage_at_threshold = 1.0` and `test_precision_at_threshold = 0.9540155440414507` describe the test evaluation at the original threshold of 0.3 (where all 1,544 test images had top confidence $\ge 0.3$).
4. **`app.py falls back to 0.6 only if the key is missing`**: In `app.py`, `threshold = float(meta.get("not_sure_threshold", 0.6))` specifies a fallback default of 0.6, which is only used if `not_sure_threshold` is absent from the metadata file.
