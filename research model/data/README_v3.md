# Discarded Candidate: coc_model_ready_v3_candidate.csv

`data/coc_model_ready_v3_candidate.csv` was discarded because its seed rule used absolute nominal price thresholds (`Seed_Unit_Price` $\in [100, 400]$ Rs/kg), which fails to account for inflation across different survey years.

It was superseded by `data/coc_model_ready_v3b_candidate.csv` and finalized in `data/coc_model_ready_v3.csv` using year-relative price heuristics ($0.5\times$ to $2.0\times$ the median seed unit price of kg-labelled rows in the same `Year_Start`).
