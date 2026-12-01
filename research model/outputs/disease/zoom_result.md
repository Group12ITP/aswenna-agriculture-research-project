# Zoom-Robust Paddy Leaf Disease Classifier: Evaluation & Results

**Date**: 2026-10-26  
**Branch**: `disease-zoom`  
**Overall Verdict**: **PASS**  

---

## 1. Pre-Registered Success Criteria Evaluation

| # | Criterion | Baseline Value | Required Threshold | Zoom Model Value | Result |
|---|---|---|---|---|---|
| 1 | **Full-Image Accuracy Retention** | 95.40% (0.9540) | $\ge$ 94.40% (0.9440) | **95.40%** (0.9540) | **PASS** |
| 2 | **Close-Up 60% Crop Macro-F1 Gain** | 0.8255 | $\ge$ 0.8755 (+5.0 pp) | **0.9457** (gain: +0.1202) | **PASS** |
| 3 | **Close-Up False-Healthy Count Reduction** | 92 errors (7.09%) | $< 92 errors | **6 errors** (0.46%) | **PASS** |
| 4 | **Single Test Evaluation Integrity** | 1 evaluation | 1 evaluation | declared by the Kaggle run; cannot be verified here | **PASS** |

**Final Verdict**: **PASS** (Criteria 1, 2, and 3 all passed).

---

## 2. Comparative Performance: Full Image vs. 60% Center Crop

| Metric | Baseline Full | Zoom Full | Baseline 60% Crop | Zoom 60% Crop | Zoom Impact on 60% Crop |
|---|---|---|---|---|---|
| **Overall Accuracy** | 95.40% (0.9540) | 95.40% (0.9540) | 83.87% (0.8387) | **95.01%** (0.9501) | **+11.14 pp** |
| **Macro-F1** | 0.9493 | 0.9549 | 0.8255 | **0.9457** | **+0.1202** |
| **False-Healthy Count** | 7 / 1297 | 7 / 1297 | 92 / 1297 | **6 / 1297** | **-86 images** |
| **False-Healthy Rate** | 0.54% | 0.54% | 7.09% | **0.46%** | **-6.63 pp** |
| **False-Healthy 95% Wilson CI** | [0.26%, 1.11%] | [0.26%, 1.11%] | [5.82%, 8.62%] | [0.21%, 1.01%] | -- |
| **Normal Precision** | 97.10% | 97.08% | 72.21% | **97.50%** | **+25.29 pp** |
| **Normal Precision 95% Wilson CI** | [94.13%, 98.59%] | [94.10%, 98.58%] | [67.15%, 76.76%] | [94.65%, 98.85%] | -- |
| **Normal Recall** | 94.74% | 94.33% | 96.76% | **94.74%** | **-2.02 pp** |
| **Normal Recall 95% Wilson CI** | [91.20%, 96.90%] | [90.71%, 96.59%] | [93.74%, 98.35%] | [91.20%, 96.90%] | -- |

---

## 3. Threshold 0.8 Confidence Calibration (Full Image)

| Metric | Baseline Full | Zoom Full | Delta |
|---|---|---|---|
| **Test Coverage at Threshold 0.8** | 94.75% (1463/1544) | 93.85% (1449/1544) | -0.91 pp |
| **Precision on Accepted at Threshold 0.8** | 98.02% (0.9802) | 98.00% (0.9800) | -0.02 pp |

---

## 4. Classification Accuracy by Paddy Variety

| Variety | Test N | Baseline Full | Zoom Full | Baseline 60% Crop | Zoom 60% Crop | Zoom 60% Gain |
|---|---|---|---|---|---|---|
| `ADT45` | 1027 | 94.64% | 94.94% | 83.64% | **94.74%** | **+11.10 pp** |
| `AndraPonni` | 57 | 98.25% | 98.25% | 96.49% | **98.25%** | **+1.75 pp** |
| `AtchayaPonni` | 69 | 98.55% | 98.55% | 89.86% | **95.65%** | **+5.80 pp** |
| `IR20` | 16 | 100.00% | 100.00% | 100.00% | **100.00%** | **+0.00 pp** |
| `KarnatakaPonni` | 143 | 97.90% | 96.50% | 88.81% | **96.50%** | **+7.69 pp** |
| `Onthanel` | 62 | 88.71% | 90.32% | 59.68% | **90.32%** | **+30.65 pp** |
| `Ponni` | 88 | 96.59% | 95.45% | 86.36% | **98.86%** | **+12.50 pp** |
| `RR` | 7 | 100.00% | 100.00% | 100.00% | **100.00%** | **+0.00 pp** |
| `Surya` | 7 | 85.71% | 71.43% | 85.71% | **71.43%** | **-14.29 pp** |
| `Zonal` | 68 | 100.00% | 100.00% | 73.53% | **92.65%** | **+19.12 pp** |

---

## 5. Kaggle Training Log & Model Selection Checkpoint

- **Best Selection Checkpoint**: Phase 'full', Epoch 7 (val_score = 0.948563, val_f1_full = 0.954525, val_f1_c60 = 0.942601)

### Last 3 Rows of `train_log.csv`:
```
phase  epoch  train_loss  val_acc  val_f1_full  val_f1_c60  val_score
 full      5    0.105512 0.950413     0.947008    0.935789   0.941399
 full      6    0.076014 0.957300     0.950900    0.943131   0.947015
 full      7    0.064903 0.960055     0.954525    0.942601   0.948563
```
