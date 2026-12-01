# Paddy Leaf Disease Classifier: False-Healthy & Zoom Robustness Baseline

Computed from `test_probs.csv` and `test_probs_center60.csv` on the fixed test split (N = 1,544 images: 1,297 diseased, 247 normal).

## 1. Overall Performance & False-Healthy Metrics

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

## 2. Accuracy by Variety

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
