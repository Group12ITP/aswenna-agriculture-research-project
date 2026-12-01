# Table T4c: Wage Prediction Accuracy and Coverage by Elapsed Time Bin

| Elapsed_Bin | N | MAE | MAE_over_mean_actual_pct | Coverage | Coverage_95_CI_Wilson |
| --- | --- | --- | --- | --- | --- |
| <=12 | 139 | 177.96 | 8.02 | 94.24 | [89.05%, 97.06%] |
| 13-18 | 15 | 239.55 | 12.62 | 80.0 | [54.81%, 92.95%] |
| >18 | 14 | 302.54 | 14.56 | 57.14 | [32.59%, 78.62%] |
| fallback | 5 | 242.51 | 12.12 | 80.0 | [37.55%, 96.38%] |

*Note: elapsed_months is defined as the evaluation test season month_idx (Year_Start * 12 + 9 for Maha, Year_Start * 12 + 3 for Yala) minus the month_idx of the most recent prior recorded survey wage for the same district and irrigation type. Elapsed bins are categorized as <=12 months, 13-18 months, >18 months, or fallback (no prior survey history in training data). Prediction intervals use nominal 90% conformal calibration; 95% intervals for empirical coverage are calculated via the Wilson score interval.*
