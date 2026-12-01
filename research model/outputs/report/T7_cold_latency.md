# Table T7: Cold Inference Latency Across 30 Diverse Profiles (5 Trials, Cache Cleared)

| Model | Trial | Profiles_Tested | p50_ms | p95_ms | Max_ms | Mean_ms | Pass_p95_under_500 | Max_over_500 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tree | Trial 1 | 30 | 199.8 | 327.29 | 344.86 | 211.74 | True | False |
| dl | Trial 1 | 30 | 20.33 | 261.82 | 742.62 | 57.27 | True | True |
| ensemble | Trial 1 | 30 | 38.08 | 65.8 | 75.39 | 39.06 | True | False |
| tree | Trial 2 | 30 | 206.28 | 469.37 | 727.01 | 238.53 | True | True |
| dl | Trial 2 | 30 | 13.23 | 16.62 | 18.59 | 12.63 | True | False |
| ensemble | Trial 2 | 30 | 35.58 | 60.46 | 61.44 | 36.89 | True | False |
| tree | Trial 3 | 30 | 162.39 | 199.66 | 239.71 | 165.95 | True | False |
| dl | Trial 3 | 30 | 11.74 | 13.99 | 14.57 | 11.48 | True | False |
| ensemble | Trial 3 | 30 | 37.16 | 92.15 | 98.47 | 44.59 | True | False |
| tree | Trial 4 | 30 | 161.56 | 202.14 | 208.42 | 165.09 | True | False |
| dl | Trial 4 | 30 | 11.95 | 16.31 | 18.84 | 12.06 | True | False |
| ensemble | Trial 4 | 30 | 34.04 | 55.36 | 56.18 | 34.92 | True | False |
| tree | Trial 5 | 30 | 168.8 | 217.58 | 815.34 | 192.76 | True | True |
| dl | Trial 5 | 30 | 13.34 | 24.38 | 25.2 | 15.14 | True | False |
| ensemble | Trial 5 | 30 | 33.62 | 59.27 | 63.6 | 35.38 | True | False |
| tree | Median Across Trials | 30 | 168.8 | 217.58 | 344.86 | 192.76 | True | False |
| dl | Median Across Trials | 30 | 13.23 | 16.62 | 18.84 | 12.63 | True | False |
| ensemble | Median Across Trials | 30 | 35.58 | 60.46 | 63.6 | 36.89 | True | False |

*Note: 5 trials of 30 cold calls with profile cache cleared before every request. Reports p50, p95, and max per trial and the median across trials. Cause of spikes not established.*
