# Deployment Equivalence Verification

**Date:** 2026-10-24  
**Script:** `scripts/disease/verify_deployment.py`  
**Dataset Root Used:** `C:\Users\ASUS\Desktop\research model\data\disease\paddy\paddy-disease-classification\train_images`

## Overview
The deployed ONNX pipeline in `app.py` (`POST /disease/predict`) was evaluated directly on all 1,544 test split images against the offline Kaggle notebook reference predictions in `test_probs.csv`. The evaluation was executed across two scenarios:
1. **Original Full-Resolution Images**: Direct image files from the test set.
2. **Browser-Style Downscaled Images**: Images downscaled such that the longest dimension is at most 1024 px, encoded to JPEG with quality 0.9 via PIL (mirroring `LeafCheckCard.jsx` client-side downscaling).

## Evaluation Metrics

| Metric | Original Images (Full Resolution) | Browser Downscaled (1024px, Q=0.9) | Notebook Test Baseline (`test_probs.csv`) |
| :--- | :--- | :--- | :--- |
| **Number of images** | 1,544 | 1,544 | 1,544 |
| **Top-1 Agreement** | **1.0000 (100.00%)** | **0.9935 (99.35%)** | 1.0000 |
| **Mean Absolute Prob Diff** | 0.000096 | 0.001399 | - |
| **Max Absolute Prob Diff** | 0.016810 | 0.215576 | - |
| **Accuracy** | **0.9540** | **0.9527** | 0.9540 |
| **Macro-F1** | **0.9493** | **0.9489** | 0.9493 |
| **Coverage at threshold 0.80** | 0.9469 (1,462 / 1,544) | 0.9449 (1,459 / 1,544) | 0.9475 (1,463 / 1,544) |
| **Precision at threshold 0.80** | 0.9802 | 0.9781 | 0.9802 |

## Conclusion
The deployed ONNX pipeline reproduces the notebook test result.
