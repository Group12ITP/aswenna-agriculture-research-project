# Table T4b: Wage Prediction Accuracy and Coverage by Gap Stratum

| Stratum | N | MAE | MAE_over_mean_actual_pct | Coverage | Coverage_95_CI_Wilson |
| --- | --- | --- | --- | --- | --- |
| 1 | 151 | 180.36 | 8.24 | 93.38 | [88.24%, 96.36%] |
| 2 to 5 | 17 | 313.59 | 15.08 | 58.82 | [36.01%, 78.39%] |
| no history/fallback | 5 | 242.51 | 12.12 | 80.0 | [37.55%, 96.38%] |

*Note: Gap is defined as the evaluation test year (Year_Start) minus the year of the most recent prior recorded survey wage for the same district and irrigation type. Stratum '1' indicates immediate prior year wage available (gap = 1); stratum '2 to 5' indicates 2 to 5 elapsed years since last recorded wage; 'no history/fallback' indicates absence of prior recorded history in the training set where the baseline model without log_prev_wage is deployed. Prediction intervals use nominal 90% conformal calibration (q_rel = 0.1706 for primary model, 0.1963 for fallback); 95% intervals for empirical coverage are calculated via the Wilson score interval.*
