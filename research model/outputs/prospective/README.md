# Prospective Predictions for Maha 2026

The file `maha2026_predictions.csv` contains prospective input requirements, daily wage rates, and total inputs expenditure estimates for every Paddy district-season-irrigation profile with historical survey records.

- **Generation Commit**: `57b35fd781` (branch `check-v1`, base `master`)
- **Deployed Models**: Predictions were generated using the production deployed models at that commit (`Average(RandomForest, Median)` and `Average(Ridge, Median)` for input quantities, `Ridge(+log_prev_wage)` with baseline fallback for wages, and contemporaneous unscaled quadrature for expenditure intervals).
- **Target Season**: Maha 2026.
- **Evaluation Plan**: Ground-truth comparison and out-of-sample forward evaluation will be conducted when the Department of Census and Statistics (DCS) publishes the official Cost of Cultivation survey data for the 2026 Maha season.

## Wage Staleness Strata

To evaluate prospective wage prediction accuracy objectively without post-hoc categorization, profile staleness strata are fixed in advance in `maha2026_profile_gaps.csv` based on the elapsed gap from each profile's latest recorded survey wage to 2026: `gap1` (1-year gap, 12 profiles), `gap2_5` (2-to-5-year gap, 7 profiles), and `gap6plus` (6+ year gap, 3 profiles). Prospective evaluation against observed 2026 survey wages will be reported separately by stratum alongside pooled metrics.

## Wage Elapsed Time Bins

In addition to calendar-year staleness strata, profile elapsed duration to Maha 2026 is tracked in `maha2026_profile_elapsed.csv` using elapsed months from the latest recorded survey season (Maha = month 9, Yala = month 3) to Maha 2026. All profiles are in the 13-18 or >18 bin (12 profiles in the 13-18 bin with exactly 18 elapsed months; 10 profiles in the >18 bin with 24 to 96 elapsed months; 0 profiles in the <=12 bin). The 2026 comparison will be reported by elapsed bin as well as by stratum.

