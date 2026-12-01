# Table T4: Prediction Interval Coverage and Widths

| Item | Scope_and_Method | N | Overall_Coverage_Pct | Coverage_2021_2025_Pct | Median_Width | Width_Unit |
| --- | --- | --- | --- | --- | --- | --- |
| Seed_kg_ac | Paddy Forward Chaining, Conformal Additive | 107 | 91.59 | 91.53 | 15.65 | +/- 7.83 (Full width: 15.65) |
| Urea_kg_ac | Paddy Forward Chaining, Conformal Additive | 171 | 90.64 | 88.03 | 75.14 | +/- 37.57 (Full width: 75.14) |
| TSP_kg_ac | Paddy Forward Chaining, Conformal Additive | 140 | 90.71 | 87.21 | 35.1 | +/- 17.55 (Full width: 35.10) |
| MOP_kg_ac | Paddy Forward Chaining, Conformal Additive | 151 | 90.73 | 85.57 | 23.4 | +/- 11.70 (Full width: 23.40) |
| Labour_days_ac | Paddy Forward Chaining, Conformal Additive | 172 | 90.7 | 89.57 | 7.47 | +/- 3.74 (Full width: 7.47) |
| Wage_rate (Primary Model) | Paddy Forward Chaining, Conformal Multiplicative (q_rel=0.1706) | 168 | 89.88 | 85.84 | 1049.85 | Rs. 1049.9 at T=2025 (exp(+/-q)=1.186x) |
| Wage_rate (Fallback Baseline) | Paddy Forward Chaining, Conformal Multiplicative (q_rel=0.1963) | 173 | 89.6 | 85.34 | 1188.06 | Rs. 1188.1 at T=2025 (exp(+/-q)=1.217x) |
| Labour Budget Range | Combined Days [d_lo, d_hi] x Wage [w_lo, w_hi] | 171 | 97.66 | 97.37 | 80.38 | % of point estimate |
| Total Expenditure Range (Quadrature Backtest) | Point +/- sqrt(sum squared item halfwidths), Contemporaneous Components | 80 | 96.25 | 91.18 | 60.42 | % of point estimate |

*Note: Replaying past years through the app is not a back-test because the deployed lookup holds each district's latest wage. For Labour Budget Range, coverage across 2023-2025 is 95.77% (68/71) and across 2021-2025 is 97.37% (111/114). Interval half-widths were calibrated on the same forward-chaining errors used to compute coverage, so overall coverage is close to nominal by construction; the Maha 2026 log (outputs/prospective) is the out-of-sample test.*
