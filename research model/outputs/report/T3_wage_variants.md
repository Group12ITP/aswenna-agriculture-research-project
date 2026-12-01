# Table T3: Wage Forward Chaining and Model Variants

| Variant | Deployment_Status | N | Mean_MAE_Rs | Row_Weighted_MAE_Rs | MAE_Diff_vs_Baseline_Rs | Paired_95_CI_vs_Base | Excludes_Zero | MAE_2018 | MAE_2019 | MAE_2020 | MAE_2021 | MAE_2022 | MAE_2023 | MAE_2024 | MAE_2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| (a) baseline Ridge[log] | Deployed Fallback Baseline | 168 | 196.23 | 211.05 | 0.0 | Reference (0.00) | False | 78.7 | 64.1 | 122.5 | 234.2 | 281.2 | 373.6 | 226.4 | 189.3 |
| (b) + log_prev_wage | Deployed Primary Model | 168 | 184.05 | 193.84 | -17.21 | [-29.05, -6.86] | True | 77.8 | 56.9 | 119.9 | 235.8 | 255.5 | 306.2 | 212.6 | 207.7 |
| (c) + log_ccpi lag 0m | Tested, not deployed | 168 | 197.7 | 212.72 | 1.67 | [-15.28, +19.64] | False | 69.4 | 63.1 | 122.6 | 234.0 | 399.8 | 249.9 | 232.0 | 210.8 |
| (d) + log_ccpi lag 6m | Tested, not deployed | 168 | 199.12 | 213.46 | 2.41 | [-29.45, +30.34] | False | 78.7 | 63.6 | 122.7 | 237.9 | 229.8 | 443.6 | 223.4 | 193.3 |
| (e) + log_ccpi lag 12m | Tested, not deployed | 168 | 210.89 | 230.56 | 19.51 | [-8.73, +41.46] | False | 93.4 | 64.1 | 122.6 | 234.0 | 278.5 | 449.0 | 255.2 | 190.4 |
| (f) + log_prev_wage + log_ccpi lag 6m | Tested, not deployed | 168 | 190.96 | 204.51 | -6.54 | [-40.50, +21.59] | False | 78.0 | 57.3 | 119.7 | 235.7 | 217.2 | 403.1 | 230.7 | 186.0 |
