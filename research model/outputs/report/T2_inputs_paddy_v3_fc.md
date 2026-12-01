# Table T2: Inputs Paddy v3 Forward Chaining Performance (Skill and CIs for Deployed Average vs Median Baseline)

| Target | Unit | N | Model_Spec | Model_only_MAE (not deployed) | Median_MAE | Deployed_Average_MAE | Skill_vs_Median_Pct | MAE_Diff_vs_Median | Cluster_95_CI_Diff | Cluster_95_CI_Skill | Excludes_Zero |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Seed_kg_ac | kg/ac | 107 | RandomForest(300, leaf=2) | 3.943 | 3.828 | 3.667 | 4.19 | -0.16 | [-0.367, +0.093] | [-2.51%, +9.91%] | False |
| Urea_kg_ac | kg/ac | 171 | RandomForest(300, leaf=2) | 17.966 | 19.237 | 16.079 | 16.41 | -3.158 | [-5.080, -1.030] | [+5.88%, +25.19%] | True |
| TSP_kg_ac | kg/ac | 140 | Ridge(alpha=3.0) | 9.403 | 7.785 | 8.263 | -6.15 | 0.478 | [-0.029, +0.896] | [-12.38%, +0.38%] | False |
| MOP_kg_ac | kg/ac | 151 | Ridge(alpha=3.0) | 5.334 | 5.471 | 5.233 | 4.34 | -0.237 | [-0.607, +0.059] | [-1.21%, +10.37%] | False |
| Labour_days_ac | days/ac | 172 | RandomForest(300, leaf=2) | 1.806 | 1.958 | 1.839 | 6.1 | -0.119 | [-0.229, +0.004] | [-0.21%, +10.91%] | False |
