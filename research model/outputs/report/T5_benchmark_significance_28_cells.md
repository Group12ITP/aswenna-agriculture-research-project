# Table T5b: Benchmark 28-Cell Significance Tests (Friedman & Holm-Adjusted Post-Hoc)

| model | n_cells | mean_skill | p_val_vs_baseline | p_val_vs_deployed | p_adj_vs_baseline | p_adj_vs_deployed | sig_beats_baseline_05 | sig_beats_deployed_05 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BayesianRidge | 28 | 0.0796581951304598 | 0.3147639147937298 | 0.1526128314435482 | 1.0 | 1.0 | False | False |
| VotingRegressor | 28 | 0.0454014925321165 | 0.513407688587904 | 0.2058668695390224 | 1.0 | 1.0 | False | False |
| Ridge | 28 | 0.0383121217231262 | 0.5312592573463917 | 0.3887823084283203 | 1.0 | 1.0 | False | False |
| SVR(rbf) | 28 | 0.0240779487789324 | 0.4244520887732506 | 0.5579121187329292 | 1.0 | 1.0 | False | False |
| StackingRegressor | 28 | 0.0214871643398663 | 0.6359171830117702 | 0.2989610508084297 | 1.0 | 1.0 | False | False |
| KNeighborsRegressor | 28 | 0.0036927538309553 | 0.7604518085718155 | 0.767411895096302 | 1.0 | 1.0 | False | False |
| DistrictSeasonMedian | 28 | 0.0 |  | 0.3309022970497608 |  | 1.0 | False | False |
| CatBoost | 28 | -0.0009293564496211 | 0.4776610843837261 | 0.486592311412096 | 1.0 | 1.0 | False | False |
| Lasso | 28 | -0.0071033721154571 | 0.7315455675125122 | 0.8578933253884315 | 1.0 | 1.0 | False | False |
| HuberRegressor | 28 | -0.0073472386213818 | 0.3556832000613212 | 0.5401644520461559 | 1.0 | 1.0 | False | False |
| ExtraTrees | 28 | -0.0235035645809489 | 0.767411895096302 | 0.4776610843837261 | 1.0 | 1.0 | False | False |
| DeepEnsemble5 | 28 | -0.0258978361004352 | 0.9312409497797488 | 0.9668800830841064 | 1.0 | 1.0 | False | False |
| MultiTaskMLP | 28 | -0.056507625023234 | 0.9549879245460032 | 0.9868216663599014 | 1.0 | 1.0 | False | False |
| GradientBoosting | 28 | -0.0580380629125875 | 0.8129605203866959 | 0.8473871685564518 | 1.0 | 1.0 | False | False |
| XGBoost | 28 | -0.0634742683776143 | 0.8727433383464813 | 0.9810350239276886 | 1.0 | 1.0 | False | False |
| HistGradientBoosting | 28 | -0.0652968836220822 | 0.8578933253884315 | 0.862964291125536 | 1.0 | 1.0 | False | False |
| LightGBM | 28 | -0.0670016885312294 | 0.9248823449015616 | 0.852700985968113 | 1.0 | 1.0 | False | False |
| RandomForest | 28 | -0.0670056173417612 | 0.8774521984159946 | 0.9944960435224066 | 1.0 | 1.0 | False | False |
| Bagging | 28 | -0.078270758006893 | 0.907107539474964 | 0.9786958061158656 | 1.0 | 1.0 | False | False |
| DecisionTree | 28 | -0.1263880746587525 | 0.9571722857654096 | 0.9996418952941896 | 1.0 | 1.0 | False | False |
| MLPRegressor | 28 | -0.1366617309596149 | 0.98414546251297 | 0.9632316641509532 | 1.0 | 1.0 | False | False |
| ElasticNet | 28 | -0.1433462421135542 | 0.9248823449015616 | 0.977440845221281 | 1.0 | 1.0 | False | False |
| KernelRidge | 28 | -0.1972714907649062 | 0.9702345356345176 | 0.9904434271156788 | 1.0 | 1.0 | False | False |
| AdaBoost | 28 | -0.2546899048084611 | 0.9910565428435802 | 0.9987801052629948 | 1.0 | 1.0 | False | False |
| GlobalMedian | 28 | -0.6484863574968616 | 0.9999816827476024 | 0.9992917366325856 | 1.0 | 1.0 | False | False |

*Friedman test across 28 evaluation cells: models differ in rank (Friedman p = 3.6e-16; still p = 2.6e-7 without GlobalMedian, AdaBoost, KernelRidge), but no model is distinguishable from the district-season median after Holm correction; 28 cells, not independent, low power.*
