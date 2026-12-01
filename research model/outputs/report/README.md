# Report Assets Documentation (`outputs/report/`)

This directory contains all publication tables, figures, and benchmark diagnostics generated for the Cost of Cultivation (COC) ML modeling and calibration release.

## Generating Command
All assets in this directory are generated reproducibly by running:
```bash
python scripts/make_report_assets.py
```

---

## Tables Overview

| Table | File Formats | Source Data / Function | Description |
| :--- | :--- | :--- | :--- |
| **T1: Data Cleaning** | [`T1_data_cleaning.csv`](./T1_data_cleaning.csv), [`T1_data_cleaning.md`](./T1_data_cleaning.md) | `outputs/wage_fix_log.csv`, `outputs/v3b_change_log.csv`, `docs/data_cleaning.md` | Counts of rows modified per data cleaning rule: wage rule (flags ratio <0.9 or >1.1; 6 paddy rows are 8-11x; the 7th is an Anuradhapura Maize Maha 2014 row with ratio 0.897; cause not established; wage replaced with implied value), seed rule (i) assumption (blank unit treated as kg when price and quantity match kg-labelled rows of the same year), seed price invalidation, and fertilizer rule (iii) (Paddy rows where Urea, TSP, and MOP reported quantities are all equal or all >= 90; total and split quantity columns set to NaN; 3 rows modified total: 2 non-aggregate district rows and 1 Whole Island aggregate row). |
| **T2: Inputs Forward Chaining** | [`T2_inputs_paddy_v3_fc.csv`](./T2_inputs_paddy_v3_fc.csv), [`T2_inputs_paddy_v3_fc.md`](./T2_inputs_paddy_v3_fc.md) | `scripts/evaluate_release_v3.py::evaluate_paddy_inputs()` | Forward-chaining evaluation (T in 2018..2025) for the 5 physical input targets on paddy v3. Reports `Model_only_MAE (not deployed)`, `Median_MAE`, and `Deployed_Average_MAE`, with skill and 95% district-cluster bootstrap CIs evaluated for the deployed average vs median baseline. |
| **T3: Wage Variants** | [`T3_wage_variants.csv`](./T3_wage_variants.csv), [`T3_wage_variants.md`](./T3_wage_variants.md) | `scripts/evaluate_wage_variants.py::evaluate_variant()`, `scripts/evaluate_release_v3.py` | Wage forward chaining across 6 model specifications (baseline vs prev-wage vs CCPI lags). Includes per-T MAE, mean MAE, paired district-cluster bootstrap CIs vs baseline (with assertion that point differences lie inside their intervals), and status tags ('Tested, not deployed'). |
| **T4: Interval Coverage** | [`T4_interval_coverage.csv`](./T4_interval_coverage.csv), [`T4_interval_coverage.md`](./T4_interval_coverage.md) | `outputs/report/sources/`, `scripts/evaluate_release_v3.py`, `scripts/evaluate_range_v1.py` | Empirical coverage rates (overall and 2021–2025) and median interval widths across the 5 input conformal intervals, wage multiplicative interval, labour budget product interval, and total expenditure quadrature range backtest. Clarifies 2023-2025 (95.77%) vs 2021-2025 (97.37%) labour budget coverage, and notes labour budget median width of 80.38% (vs obsolete 52.8% literal). |
| **T4b: Wage Staleness Strata** | [`T4b_wage_staleness.csv`](./T4b_wage_staleness.csv), [`T4b_wage_staleness.md`](./T4b_wage_staleness.md) | `outputs/report/oof_predictions_v3.csv` | Out-of-fold forward chaining performance for wage predictions partitioned by staleness stratum: gap = 1 (N=151), gap = 2 to 5 (N=17), and no history / fallback (N=5). Reports N, MAE, MAE / mean actual, empirical coverage, and 95% Wilson confidence intervals. |
| **T4c: Wage Elapsed Bins** | [`T4c_wage_elapsed.csv`](./T4c_wage_elapsed.csv), [`T4c_wage_elapsed.md`](./T4c_wage_elapsed.md) | `outputs/report/oof_predictions_v3.csv` | Out-of-fold forward chaining performance for wage predictions partitioned by elapsed time bins: <=12 months (N=139), 13-18 months (N=15), >18 months (N=14), and fallback (N=5). Reports N, MAE, MAE / mean actual, empirical coverage, and 95% Wilson confidence intervals. |
| **T5a: Benchmark by Group** | [`T5_benchmark_by_group.csv`](./T5_benchmark_by_group.csv), [`T5_benchmark_by_group.md`](./T5_benchmark_by_group.md) | `outputs/benchmark/benchmark_by_group.csv` | Mean ranks and skill scores across model architectures for Physical Inputs (20 cells), Hired Share (4 cells), and Wage Rate (4 cells). |
| **T5b: Benchmark 28 Cells** | [`T5_benchmark_significance_28_cells.csv`](./T5_benchmark_significance_28_cells.csv), [`T5_benchmark_significance_28_cells.md`](./T5_benchmark_significance_28_cells.md) | `outputs/benchmark/benchmark_significance_cells.csv` | Overall Friedman test and Holm-adjusted post-hoc tests vs baseline and deployed models across 28 evaluation cells. Baseline row adjusted p set to NaN. Note highlights that models differ in rank (Friedman p = 3.6e-16; still p = 2.6e-7 without GlobalMedian, AdaBoost, KernelRidge), but no model is distinguishable from the district-season median after Holm correction; 28 cells, not independent, low power. |
| **T6: Weather Experiment** | [`T6_weather_experiment.csv`](./T6_weather_experiment.csv), [`T6_weather_experiment.md`](./T6_weather_experiment.md) | `outputs/weather_experiment.csv`, `scripts/evaluate_weather_experiment.py` | Evaluation of weather (pre-season and climatology) and policy features across all targets, with 95% cluster bootstrap CIs and explicit 'Tested, not deployed' status labels. |
| **T7: Cold Latency** | [`T7_cold_latency.csv`](./T7_cold_latency.csv), [`T7_cold_latency.md`](./T7_cold_latency.md) | `scripts/benchmark_cold_latency.py` | True cold-start API latency across 30 diverse profiles with profile cache invalidated prior to every call across 5 trials. Reports p50, p95, max, mean per trial and the median across trials, with Pass_p95_under_500 and Max_over_500 columns. Cause of spikes not established. |

---

## Figures Overview (300 DPI)

| Figure | Image File | Description |
| :--- | :--- | :--- |
| **F1** | [`F1_wage_observed_vs_predicted.png`](./F1_wage_observed_vs_predicted.png) | Observed vs forward-chaining predicted mean daily wage rate by year (2018–2025) with shaded 90% conformal prediction interval band. |
| **F2** | [`F2_coverage_by_year.png`](./F2_coverage_by_year.png) | Empirical interval coverage per year for the 5 physical inputs, wage rate, and total cost quadrature range against the 90% nominal line. |
| **F3** | [`F3_skill_vs_median.png`](./F3_skill_vs_median.png) | Averaged predictor skill score vs median baseline by input target, showing 95% district-cluster bootstrap confidence intervals. |
| **F4** | [`F4_weather_experiment.png`](./F4_weather_experiment.png) | Weather and policy feature effect sizes (MAE difference vs deployed model) across targets, with 95% cluster bootstrap error bars. |
| **F5** | [`F5_standard_paddy_override.png`](./F5_standard_paddy_override.png) | Standard paddy example (2 acres, Anuradhapura Maha) point cost and quadrature prediction intervals before and after user overrides. |
