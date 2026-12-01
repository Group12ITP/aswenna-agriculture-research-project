# Pre-Registration: Zoom-Robust Paddy Leaf Disease Classifier

**Date**: 2026-10-25  
**Status**: Pre-registered BEFORE any model training or experimentation.  
**Target Repository Branch**: `disease-zoom`

---

## 1. Research Question
Does training with scale-invariant image augmentation (zoom robustness) reduce close-up framing failures and false-healthy classifications without degrading whole-leaf diagnostic accuracy?

---

## 2. Baseline Metrics
Baseline metrics evaluated on the fixed test split ($N = 1,544$ images: $1,297$ diseased, $247$ normal) from `outputs/disease/kaggle_out/paddy_meta.json`, `test_probs.csv`, and `test_probs_center60.csv` (as computed and documented in `outputs/disease/false_healthy_baseline.md`):

### A. Meta Metrics (`paddy_meta.json`)
- `test_accuracy`: **0.9540155440414507** (95.40%)
- `test_macro_f1`: **0.9493215631184526** (0.9493)
- `test_accuracy_center60`: **0.8387305699481865** (83.87%)
- `test_macro_f1_center60`: **0.825549914926308** (0.8255)
- `not_sure_threshold`: **0.8**

### B. Diagnostic & False-Healthy Performance (`false_healthy_baseline.md`)

| Metric | Full Image Baseline | 60% Center Crop Baseline | Delta / Impact |
|---|---|---|---|
| **Overall Accuracy** | 95.40% (0.9540) | 83.87% (0.8387) | -11.53 pp |
| **Macro-F1** | 0.9493 | 0.8255 | -0.1238 |
| **False-Healthy Count** | 7 / 1297 | 92 / 1297 | +85 images |
| **False-Healthy Rate** | 0.54% (0.0054) | 7.09% (0.0709) | +6.55 pp (13.1x) |
| **False-Healthy 95% Wilson CI** | [0.26%, 1.11%] | [5.82%, 8.62%] | -- |
| **Normal Precision** | 97.10% (0.9710) | 72.21% (0.7221) | -24.89 pp |
| **Normal Precision 95% Wilson CI** | [94.13%, 98.59%] | [67.15%, 76.76%] | -- |
| **Normal Recall** | 94.74% (0.9474) | 96.76% (0.9676) | +2.02 pp |
| **Normal Recall 95% Wilson CI** | [91.20%, 96.90%] | [93.74%, 98.35%] | -- |

### C. Accuracy by Variety Baseline

| Variety | Test N | Full Image Accuracy | 60% Center Crop Accuracy | Delta |
|---|---|---|---|---|
| `ADT45` | 1027 | 94.64% (0.9464) | 83.64% (0.8364) | -11.00 pp |
| `AndraPonni` | 57 | 98.25% (0.9825) | 96.49% (0.9649) | -1.75 pp |
| `AtchayaPonni` | 69 | 98.55% (0.9855) | 89.86% (0.8986) | -8.70 pp |
| `IR20` | 16 | 100.00% (1.0000) | 100.00% (1.0000) | +0.00 pp |
| `KarnatakaPonni` | 143 | 97.90% (0.9790) | 88.81% (0.8881) | -9.09 pp |
| `Onthanel` | 62 | 88.71% (0.8871) | 59.68% (0.5968) | -29.03 pp |
| `Ponni` | 88 | 96.59% (0.9659) | 86.36% (0.8636) | -10.23 pp |
| `RR` | 7 | 100.00% (1.0000) | 100.00% (1.0000) | +0.00 pp |
| `Surya` | 7 | 85.71% (0.8571) | 85.71% (0.8571) | +0.00 pp |
| `Zonal` | 68 | 100.00% (1.0000) | 73.53% (0.7353) | -26.47 pp |

---

## 3. Intervention (Fixed in Advance)
- **Split File**: Exact same `outputs/disease/kaggle_out/paddy_split.csv` (train: 7,411; val: 1,452; test: 1,544; duplicate groups kept together).
- **Random Seed**: Fixed at `seed = 42`.
- **Architecture**: `torchvision mobilenet_v3_large` (ImageNet pretrained, custom classifier head matching current model).
- **Training Epochs & Optimization**: Identical training epochs, optimizer, learning rate schedule, loss function, and batch size.
- **Single Modification**: Training augmentation replaces `RandomCrop` with `RandomResizedCrop`:
  - `scale = (0.35, 1.0)`
  - `ratio = (3/4, 4/3)`
- **No Other Changes**: No other hyperparameter tuning, model capacity change, or loss weighting is permitted.

### Implementation note (added before training, 2026-10-26)
The random crop is replaced by random-resized-crop (scale 0.35 to 1.0, aspect ratio 3/4 to 4/3) taken from the 256x256 image and resized to 224x224 (bilinear). The horizontal flip and the brightness/contrast jitter are unchanged. Evaluation transforms (full image: center 224 crop of the 256 image; 60% center crop resized to 224) are unchanged. Model selection score = mean of full-image and 60%-center-crop validation macro-F1. The test split is evaluated once, after selection. Seed 42.

---

## 4. Model Selection (Validation Set Only)
- Evaluation during checkpointing is performed strictly on the validation set ($N = 1,452$).
- Validation macro-F1 is evaluated under two transformations:
  1. Full validation images: $\text{Macro-F1}_{\text{val, full}}$
  2. 60% center crop of validation images: $\text{Macro-F1}_{\text{val, c60}}$
- **Selection Criterion**: Checkpoint with the maximum combined mean score:
  $$\text{Selection Score} = \frac{\text{Macro-F1}_{\text{val, full}} + \text{Macro-F1}_{\text{val, c60}}}{2}$$

---

## 5. Success Criteria (All Required for Positive Confirmation)
To establish that zoom-robust training succeeded, the selected model must satisfy all four conditions when evaluated on the held-out test split:
1. **Full-Image Accuracy Retention**: Full-image test accuracy drops by at most **1.0 percentage point** from baseline ($\ge 94.40\%$).
2. **Close-Up Macro-F1 Gain**: 60% center-crop test macro-F1 rises by at least **5.0 percentage points** over baseline ($\ge 0.8755$).
3. **Reduction in Close-Up False-Healthy Rate**: False-healthy rate on 60% center-crop test images is strictly lower than baseline ($< 7.09\%$, i.e. $< 92$ false-healthy errors).
4. **Single-Evaluation Integrity**: The held-out test split is evaluated **exactly once**, only after the final model checkpoint has been selected on validation data.

---

## 6. Reported Outcomes (Diagnostic, Not Gating)
The following metrics will be reported for documentation and transparency, but do not serve as go/no-go gates:
- Accuracy broken down by paddy variety.
- Test coverage and precision on accepted images at the operational `not_sure_threshold = 0.8`.

---

## 7. Execution Protocol: Single Run Only
- **Single-Run Policy**: Exactly one training run will be conducted on Kaggle notebook.
- **Negative Result Policy**: If any of the four success criteria fails, the intervention is deemed unsuccessful and a negative result will be formally documented. No iterative re-tuning, hyperparameter adjustment, or retraining is permitted.

---

## 8. Known Limitations
1. **Single-Region Source Data**: Training and evaluation data remain restricted to the Tamil Nadu (Kaggle Paddy Doctor) geographic region; cross-country domain shift to Sri Lankan fields is not evaluated.
2. **Random Split Structure**: While duplicate groups are preserved within folds, spatial/temporal grouping is absent.
3. **Decoupled Downstream Modules**: Agronomic advice text ([outputs/disease/advice.json](file:///c:/Users/ASUS/Desktop/research%20model/outputs/disease/advice.json)) and client-side quality-gate thresholds remain unaffected by this model retraining.
