# Zoom Model Paddy Disease Threshold Comparison & Verification Note

## 1. Metadata & Config Details (`outputs/disease/zoom_out/paddy_meta.json` & `app_config.json`)
- **Training Meta `not_sure_threshold`**: `0.3` (val-chosen for precision 0.95)
- **Training Meta `threshold_target_precision`**: `0.95`
- **Training Meta `metrics.test_coverage_at_threshold`**: `0.9993523316062176`
- **Training Meta `metrics.test_precision_at_threshold`**: `0.9539857420609202`
- **App Operating `not_sure_threshold` (`app_config.json`)**: `0.8`

---

## 2. Coverage & Precision-on-Accepted at Thresholds 0.3 and 0.8 (Zoom Model)

| Split | Threshold | Total Images | Accepted Images | Coverage | Precision-on-Accepted |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Validation** | 0.3 | 1452 | 1452 | 1.0000 (100.00%) | 0.9601 (96.01%) |
| **Validation** | 0.8 | 1452 | 1374 | 0.9463 (94.63%) | 0.9782 (97.82%) |
| **Test** | 0.3 | 1544 | 1543 | 0.9994 (99.94%) | 0.9540 (95.40%) |
| **Test** | 0.8 | 1544 | 1449 | 0.9385 (93.85%) | 0.9800 (98.00%) |

---

## 3. Key Observations & Threshold Provenance
1. **Validation-chosen threshold in meta is 0.3**: During training of the zoom model, validation threshold search selected 0.3 to meet target precision >= 0.95 (achieving 100.0% coverage and 95.40% precision on test).
2. **App operating threshold is 0.8**: As configured in `outputs/disease/app_config.json`, the production endpoint operates at 0.8 for higher user precision (98.00% precision on accepted test images with 93.85% test coverage).
3. **Both thresholds are reported**: The training metadata records 0.3, while `app_config.json` governs the runtime application threshold of 0.8.
