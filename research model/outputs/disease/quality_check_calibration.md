# Image Quality Check Calibration (Leaf Disease Classification)

All dataset images have the same size and good quality; thresholds were derived from synthetic degradation, not from real phone photos.

## 1. Overview & Operational Thresholds
- **Architecture**: `MobileNetV3-Large` (`torchvision mobilenet_v3_large`, ImageNet pretrained with custom head).
- **Split Counts** (`outputs/disease/kaggle_out/paddy_split.csv`):
  - Train: 7,411
  - Validation: 1,452 (fixed 500-image subset selected via `random_state=42` used for calibration sweeps)
  - Test: 1,544
- **Not-Sure Threshold**:
  - `paddy_meta.json`: `0.8`
  - `outputs/disease/kaggle_out/paddy_metrics.md`: `0.3` (initial baseline value)
  - `app.py`: `threshold = float(meta.get("not_sure_threshold", 0.6))`
  - **Active Threshold Used by the App**: **0.8** (loaded directly from metadata; differs from the initial 0.3 recorded in `paddy_metrics.md`).
- **Test-Split Evaluations History**:
  - Total test split evaluation runs on this branch: **3 evaluation runs** (Run 1: `scripts/disease/calibrate_quality.py` in `a643392`; Run 2: turn 1 scratch sweep for `38adc6f`; Run 3: `scripts/disease/quality_calibration.py` in `675d83b`).
  - No new test runs were conducted in the current step (evaluations were based strictly on clean validation images and prior outputs).

---

## 2. Calibration Rule & Selection Methodology
- **Calibration Rule**: `"thresholds from clean per-image percentiles and synthetic degradation, false rejects <= 3%"`
- **Derived Gate Thresholds**:
  - `MIN_SHORT_SIDE`: **200** px (derived from downscale degradation sweep, last level with validation accuracy $\ge 90\%$).
  - `MIN_MEAN_GRAY`: **79.2** (derived from 0.6x darkening degradation level).
  - `MAX_MEAN_GRAY`: **173.2** (derived from 1.4x brightening degradation level).
  - `MIN_LAPLACIAN_VARIANCE`: **508.73** (calibrated to the 3rd percentile of clean validation images, ensuring the false-reject rate $\le 3.0\%$).

---

## 3. False-Reject Rate on Clean Validation Images
Evaluated on the fixed 500-image clean validation subset:

| Gate Parameter | Threshold Value | False Rejections | False-Reject Rate |
| :--- | :---: | :---: | :---: |
| `MIN_SHORT_SIDE` | 200 px | 0 / 500 | 0.00% |
| `MIN_MEAN_GRAY` | 79.2 | 0 / 500 | 0.00% |
| `MAX_MEAN_GRAY` | 173.2 | 0 / 500 | 0.00% |
| `MIN_LAPLACIAN_VARIANCE` | 508.73 | 15 / 500 | 3.00% |
| **Combined Gate** | **All 4 thresholds** | **15 / 500** | **3.00%** ($\le 3.0\%$) |

---

## 4. Synthetic Degradation Sweep: Gate Flag Rate & Accuracy Separation
Evaluated across all 21 degradation levels on the 500 validation images:

| Degradation Level | Share Flagged | Flagged Accuracy | Passed Accuracy | Overall Accuracy |
| :--- | :---: | :---: | :---: | :---: |
| **short_side_480 (Baseline)** | 3.00% | 100.00% (15) | 97.53% (485) | 97.60% |
| **short_side_300** | 9.20% | 97.83% (46) | 98.02% (454) | 98.00% |
| **short_side_200** | 28.20% | 92.91% (141) | 95.82% (359) | 95.00% |
| **short_side_120** | 100.00% | 68.40% (500) | N/A (0) | 68.40% |
| **blur_radius_1.0** | 26.00% | 94.62% (130) | 97.57% (370) | 96.80% |
| **blur_radius_1.5** | 82.00% | 85.61% (410) | 90.00% (90) | 86.40% |
| **blur_radius_2.0** | 100.00% | 72.40% (500) | N/A (0) | 72.40% |
| **blur_radius_2.5** | 100.00% | 60.20% (500) | N/A (0) | 60.20% |
| **blur_radius_3.0** | 100.00% | 52.80% (500) | N/A (0) | 52.80% |
| **blur_radius_4.0** | 100.00% | 47.00% (500) | N/A (0) | 47.00% |
| **brightness_1.0x (Baseline)** | 3.00% | 100.00% (15) | 97.53% (485) | 97.60% |
| **brightness_0.8x** | 10.00% | 98.00% (50) | 97.33% (450) | 97.40% |
| **brightness_0.6x** | 68.40% | 93.27% (342) | 94.94% (158) | 93.80% |
| **brightness_0.5x** | 100.00% | 88.20% (500) | N/A (0) | 88.20% |
| **brightness_0.4x** | 100.00% | 76.60% (500) | N/A (0) | 76.60% |
| **brightness_0.3x** | 100.00% | 51.20% (500) | N/A (0) | 51.20% |
| **brightness_1.2x** | 19.20% | 94.79% (96) | 96.78% (404) | 96.40% |
| **brightness_1.4x** | 52.40% | 90.84% (262) | 94.12% (238) | 92.40% |
| **brightness_1.6x** | 71.00% | 76.90% (355) | 88.28% (145) | 80.20% |
| **brightness_1.8x** | 86.00% | 62.56% (430) | 90.00% (70) | 66.40% |
| **brightness_2.0x** | 93.80% | 54.16% (469) | 90.32% (31) | 56.40% |

---

## 5. UI Integration in `LeafCheckCard.jsx`
- Rather than strictly blocking the user from submitting a photo, failing any quality check triggers an informative non-blocking warning banner:
  > *"Photo may be too blurry, dark, bright or small; result may be unreliable"*
- An **"Analyze anyway"** button (`id="btn-analyze-anyway"`) allows farmers and users to proceed with inference if they choose to do so, accompanied by a **"Retake photo"** option.
