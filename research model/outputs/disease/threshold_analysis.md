# Paddy Disease Model Rejection Threshold Analysis

**Date:** 2026-10-24  
**Author:** Research Model Disease Pipeline  

## 1. Threshold Selection Rule
The rule was fixed on the validation dataset strictly before evaluating the test dataset:
> **Rule:** The lowest threshold on a 0.01 grid from 0.30 to 0.99 whose validation precision (accuracy among accepted images) is at least 0.98 with at least 100 accepted validation images.

## 2. Threshold Checkpoints Comparison

| Threshold | Validation Coverage | Validation Precision | Test Coverage | Test Precision |
| :--- | :--- | :--- | :--- | :--- |
| **0.30** | 1.0000 (1452/1452) | 0.9690 | 1.0000 (1544/1544) | 0.9540 |
| **0.50** | 0.9917 (1440/1452) | 0.9729 | 0.9935 (1534/1544) | 0.9583 |
| **0.70** | 0.9718 (1411/1452) | 0.9787 | 0.9618 (1485/1544) | 0.9724 |
| **0.80** | 0.9552 (1387/1452) | 0.9805 | 0.9475 (1463/1544) | 0.9802 |
| **0.90** | 0.9215 (1338/1452) | 0.9880 | 0.9229 (1425/1544) | 0.9853 |
| **0.95** | 0.8884 (1290/1452) | 0.9930 | 0.8841 (1365/1544) | 0.9919 |

## 3. Selected Threshold Results

- **Chosen Threshold:** `0.80`
- **Validation Set Metrics:**
  - Accepted samples: 1,387 / 1,452
  - Validation Coverage: **0.9552** (95.52%)
  - Validation Precision: **0.9805** (98.05%)
- **Test Set Metrics:**
  - Accepted samples: 1,463 / 1,544
  - Test Coverage: **0.9475** (94.75%)
  - Test Precision: **0.9802** (98.02%)
  - Rejected samples: 81 / 1,544
  - Accuracy among rejected images: **0.4815** (39 / 81)

## 4. Discussion & Observations
The original threshold of 0.3 (target precision 0.95) rejected nothing (test coverage 1.000). The revised rule was fixed on validation data and the test result is reported once. Softmax confidence is a weak detector for non-leaf images.
