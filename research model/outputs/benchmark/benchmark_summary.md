# Benchmark Summary (25 Models, 28 Cells)
1. Evaluated 25 model architectures across 28 scope-target-CV cells with leak-free Leave-One-Group-Out CV.
2. Across all 28 cells, no model significantly outperforms the DistrictSeasonMedian baseline or the deployed tree models after Holm correction (all p_adj = 1.0).
3. For the five physical input targets (Seed, Urea, TSP, MOP, Labour), DistrictSeasonMedian achieves the best mean rank (7.45) while ML models yield negative mean skill.
4. On monetary rates (Wage_rate), all models substantially beat the baseline, with top models achieving +71% to +75% skill (ExtraTrees rank 5.50, VotingRegressor rank 5.75).
5. On Hired_share, regularized linear models lead with positive skill (BayesianRidge rank 3.75, +4.61% skill; Ridge rank 4.50, +3.82% skill).
6. Top overall models across all 28 cells by mean rank are VotingRegressor (8.36), BayesianRidge (8.57), and StackingRegressor (9.25), heavily lifted by wage cells.
7. Baseline DistrictSeasonMedian ranks 7th overall (mean rank 10.18), outperforming complex models on physical targets where noise exceeds signal.
8. No tested alternative was significantly better than the deployed tree models across all cells, and on the five input targets the district-season median had the best mean rank.
