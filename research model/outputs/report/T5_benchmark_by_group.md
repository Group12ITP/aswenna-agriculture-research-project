# Table T5a: Benchmark Architecture Mean Ranks by Target Group

| group | model | mean_rank | mean_skill | n_cells |
| --- | --- | --- | --- | --- |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | DistrictSeasonMedian | 7.45 | 0.0 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | SVR(rbf) | 8.3 | -0.096458062794762 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | VotingRegressor | 9.1 | -0.0839572714083012 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | StackingRegressor | 9.55 | -0.11508598593854 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | Lasso | 9.65 | -0.0752208680225544 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | CatBoost | 9.8 | -0.1378627443815205 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | RandomForest | 13.25 | -0.1879343825149061 | 20 |
| Inputs (Seed, Urea, TSP, MOP, Labour_days) | DeepEnsemble5 | 14.75 | -0.1684869517826492 | 20 |
| Hired_share | BayesianRidge | 3.75 | 0.0461128634326066 | 4 |
| Hired_share | Ridge | 4.5 | 0.0382040748147663 | 4 |
| Hired_share | HuberRegressor | 5.0 | 0.0391884892235918 | 4 |
| Hired_share | VotingRegressor | 7.25 | -0.0047847799136943 | 4 |
| Hired_share | StackingRegressor | 7.75 | -0.0026717779265619 | 4 |
| Hired_share | MultiTaskMLP | 8.75 | -0.0220058529955449 | 4 |
| Hired_share | DistrictSeasonMedian | 10.0 | 0.0 | 4 |
| Hired_share | DeepEnsemble5 | 10.75 | -0.0270693677501678 | 4 |
| Hired_share | RandomForest | 17.0 | -0.2306300774531617 | 4 |
| Wage_rate | ExtraTrees | 5.5 | 0.7510962855583914 | 4 |
| Wage_rate | VotingRegressor | 5.75 | 0.7423815846800166 | 4 |
| Wage_rate | BayesianRidge | 6.25 | 0.750121498174194 | 4 |
| Wage_rate | LightGBM | 7.0 | 0.7189065040945742 | 4 |
| Wage_rate | HuberRegressor | 7.25 | 0.7473273971196432 | 4 |
| Wage_rate | Ridge | 7.5 | 0.7491359403759236 | 4 |
| Wage_rate | RandomForest | 11.5 | 0.701262668635364 | 4 |
| Wage_rate | DeepEnsemble5 | 13.25 | 0.6882192739603674 | 4 |
| Wage_rate | DistrictSeasonMedian | 24.0 | 0.0 | 4 |
