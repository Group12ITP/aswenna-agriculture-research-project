# Paddy Leaf Disease Classifier: Model Versions & Lineage

## 1. Version Overview

- **v1 (`kaggle_out`)**: Baseline model checkpoint (`outputs/disease/kaggle_out/`).
  - Recorded threshold `0.3` in `paddy_meta.json` (validation-chosen for precision 0.95).
  - Operating threshold `0.8` used previously by the application endpoint.
- **v2 (`zoom_out`)**: Zoom-robust model checkpoint (`outputs/disease/zoom_out/`).
  - Pre-registered experiment: [docs/prereg/zoom_robust.md](../../docs/prereg/zoom_robust.md).
  - Evaluation results: [outputs/disease/zoom_result.md](zoom_result.md).
  - Verdict: **PASSED** all pre-registered criteria (full-image accuracy retention $\ge$ 94.4%, close-up 60% crop macro-F1 gain $\ge$ +5.0 pp, and close-up false-healthy error reduction from 92 to 6 errors).

## 2. Deployment Statements & Governance

- Quality-gate thresholds were calibrated on v1 and not recalibrated.
- Advice text is unchanged.
- `model_info` reads test metrics from the v2 meta.
