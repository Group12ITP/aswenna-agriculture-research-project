# Aswenna Optimizer Sanity & Validation Report (`SANITY_REPORT.md`)

**Generated:** 2026-10-22  
**Scope:** Benchmark evaluation of the Aswenna Cost-Optimization Engine across three representative agricultural districts: **Badulla** (Up-Country Intermediate/Wet), **Nuwara Eliya** (Up-Country High-Elevation Wet), and **Anuradhapura** (Dry Zone Major Irrigation).  
**Configuration:** `reference_year = 2026`, `USD_LKR_Rate = 300.73` (CBSL Indicative Anchor), `TIER_B_MIN_RECENCY_YEAR = 2023`, `TIER_B_MIN_RECENT_COUNT = 2`, `COST_DRAW_METHOD = "empirical_residual"` (default), `n_simulations = 5,000`, `seed = 42`.  

---

## 1. Executive Summary & Policy Scope

Across the three evaluation districts, exactly **43 agricultural scenarios** observed in Department of Agriculture historical field survey records (`coc_model_ready.csv`) were analyzed.

### Key Audit Metrics:
- **Total Scenarios Evaluated in Scope (Badulla, Nuwara Eliya, Anuradhapura):** 43
- **Tier Breakdown:** 23 Tier A (Commercial Vegetables with active weekly market models), 20 Tier B (Field Crops, Grains, Tubers).
- **Default Policy Status (`PROFIT_DISPLAY_TIER_B = False`):**
  - **Tier A Computable:** 23 (100.0% of Tier A) — full gross margin percentiles ($P_{10}, P_{50}, P_{90}$) and profit ranking under `COST_DRAW_METHOD = "empirical_residual"`.
  - **Tier B Cost-Only:** 20 (100.0% of Tier B in these districts) — full economic cost, empirical cash cost, break-even farm-gate price, adjusted break-even price, latest observed survey price and year; margin percentiles and profit ranking suppressed to avoid misleading smallholders.
- **Monte Carlo Engine Realignment (`COST_DRAW_METHOD = "empirical_residual"`):**
  - Switched from legacy parametric `lognormal` sampling to non-parametric `empirical_residual` bootstrapping from live-aligned out-of-sample log residuals ($r = \ln(C / \hat{C})$) calibrated on expanding windows ($[2019, 2024]$, $N=57$ Tier A, $N=226$ Tier B).
  - **Material Change Audit:** Across all **43 scenarios, 43 of 43 (100.0%) changed materially** ($|\Delta P_{50}| > \text{Rs } 20,000$ or $|\Delta \mathbb{P}(\text{Loss})| > 5\%$).
  - **Direction of Shift:** Because smallholder survey expenditure errors exhibit positive median ($+0.0801$ in Tier A, $+0.2158$ in Tier B) and positive right-skew ($\max = +1.4768$), empirical draws shift simulated costs upward toward actual farm experience. Simulated median gross margins ($P_{50}$) decrease by an average of **$-\text{Rs } 79,078$** (median $-\text{Rs } 77,962$), and empirical loss probability ($\mathbb{P}(\text{Margin} < 0)$) increases by an average of **$+10.0$ percentage points**.
  - **Ranking Stability:** Despite material level shifts, **within-district relative crop rankings for Tier A are 100% UNCHANGED** across all three districts (zero ranking inversions).
- **Display-Only Typical Cost Estimate:**
  - Added `typical_cost_estimate_lkr = predicted_cost * multiplier` based on the 2024–2025 out-of-sample median ratio ($1 / \text{median}(\hat{C}/C)$):
    - **Tier A ($N=23$):** Multiplier **$1.1321$** ($13.2\%$ higher than model prediction).
    - **Tier B ($N=94$):** Multiplier **$1.1450$** ($14.5\%$ higher than model prediction).
    - **Pooled ($N=117$):** Multiplier **$1.1426$** ($14.3\%$ higher than model prediction).
  - Accompanied by deterministic text `cost_reading_note`: *"The model estimate is usually close to the lower end of what farms actually spent (in the 2024-2025 surveys, realized cost was typically X% higher, N=...)"*.
  - Point predictions and model parameters remain unaltered.
- **Adjusted Break-Even & Stale-Price Guard:**
  - Added `break_even_price_adjusted_lkr_kg` ($= \text{typical\_cost\_estimate\_lkr} / (\text{median group yield} \times \text{area})$) and `break_even_gap_adjusted_lkr_kg` ($= \text{adjusted break-even} - \text{latest observed price}$).
  - Enforces the strict stale-price guard: when `latest_observed_price_year < 2023`, the adjusted gap is set to `null` with explanation text indicating the price observation is too old to compare.

---

## 2. Comprehensive District Evaluations

### 2.1 District Evaluation: Badulla (14 Scenarios)

| Crop | Season | Irrigation | Tier | Pred Cost 2026 | 80% Conformal Cost Interval | Typical Cost Estimate | Break-Even Price (Rs/kg) | Adj Break-Even Price (Rs/kg) | Latest Farm-Gate Price & Yr | Adj Break-Even Gap (Rs/kg) | P50 Margin (Empirical Draw) | Prob Loss | Flags |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **Tomato** | Maha | Unspecified | Tier A | Rs 448,408 | [413,881 - 806,686] | Rs 507,643 | Rs 74.22 | Rs 84.02 | Rs 245.0 (2024) | -160.98 | Rs 881,541 | 5.4% | `extrapolated_2026` |
| **Tomato** | Maha | Irrigated | Tier A | Rs 549,628 | [507,306 - 988,780] | Rs 622,233 | Rs 67.06 | Rs 75.92 | Rs 245.0 (2024) | -169.08 | Rs 764,233 | 8.9% | `extrapolated_2026` |
| **Tomato** | Yala | Irrigated | Tier A | Rs 567,311 | [523,628 - 1,020,592] | Rs 642,252 | Rs 76.79 | Rs 86.93 | Rs 128.0 (2025) | -41.07 | Rs 727,746 | 9.7% | `extrapolated_2026` |
| **Capsicum** | Maha | Rainfed | Tier A | Rs 377,230 | [348,183 - 678,636] | Rs 427,062 | Rs 103.58 | Rs 117.26 | Rs 628.0 (2024) | -510.74 | Rs 710,272 | 3.5% | `extrapolated_2026` |
| **Capsicum** | Maha | Unspecified | Tier A | Rs 440,801 | [406,859 - 793,001] | Rs 499,031 | Rs 86.33 | Rs 97.73 | Rs 628.0 (2024) | -530.27 | Rs 637,640 | 5.2% | `extrapolated_2026` |
| **Pole Bean** | Maha | Rainfed | Tier A | Rs 353,029 | [325,846 - 635,099] | Rs 399,664 | Rs 106.62 | Rs 120.71 | Rs 274.0 (2024) | -153.29 | Rs 569,805 | 7.1% | `extrapolated_2026` |
| **Capsicum** | Maha | Irrigated | Tier A | Rs 547,363 | [505,216 - 984,706] | Rs 619,669 | Rs 154.06 | Rs 174.41 | Rs 628.0 (2024) | -453.59 | Rs 514,525 | 10.4% | `extrapolated_2026` |
| **Pole Bean** | Maha | Irrigated | Tier A | Rs 499,997 | [461,497 - 899,495] | Rs 566,047 | Rs 114.63 | Rs 129.77 | Rs 274.0 (2024) | -144.23 | Rs 404,920 | 16.4% | `extrapolated_2026` |
| **Pole Bean** | Yala | Irrigated | Tier A | Rs 526,363 | [485,833 - 946,928] | Rs 595,896 | Rs 144.86 | Rs 164.00 | Rs 294.0 (2025) | -130.00 | Rs 243,620 | 27.1% | `extrapolated_2026` |
| **Potato** | Yala | Unspecified | Tier B | Rs 570,229 | [567,948 - 1,025,271] | Rs 652,912 | Rs 99.27 | Rs 113.67 | Rs 197.0 (2025) | -83.33 | *Cost-Only* [P50: -Rs 8,787] | 51.2% | `cost_only`, `extrapolated_2026` |
| **Potato** | Maha | Rainfed | Tier B | Rs 481,881 | [479,954 - 866,422] | Rs 551,754 | Rs 82.60 | Rs 94.58 | Rs 223.0 (2024) | -128.42 | *Cost-Only* [P50: -Rs 51,646] | 62.6% | `cost_only`, `extrapolated_2026` |
| **Maize** | Yala | Irrigated | Tier B | Rs 153,586 | [152,972 - 276,148] | Rs 175,856 | Rs 83.93 | Rs 96.10 | Rs 137.0 (2025) | -40.90 | *Cost-Only* [P50: -Rs 73,471] | 70.0% | `cost_only`, `extrapolated_2026` |
| **Potato** | Yala | Irrigated | Tier B | Rs 713,711 | [710,856 - 1,283,253] | Rs 817,199 | Rs 126.14 | Rs 144.43 | Rs 197.0 (2025) | -52.57 | *Cost-Only* [P50: -Rs 186,298] | 67.2% | `cost_only`, `extrapolated_2026` |
| **Potato** | Maha | Irrigated | Tier B | Rs 678,529 | [675,814 - 1,219,994] | Rs 776,915 | Rs 116.93 | Rs 133.88 | Rs 223.0 (2024) | -89.12 | *Cost-Only* [P50: -Rs 282,569] | 84.1% | `cost_only`, `extrapolated_2026` |

---

### 2.2 District Evaluation: Nuwara Eliya (9 Scenarios)

| Crop | Season | Irrigation | Tier | Pred Cost 2026 | 80% Conformal Cost Interval | Typical Cost Estimate | Break-Even Price (Rs/kg) | Adj Break-Even Price (Rs/kg) | Latest Farm-Gate Price & Yr | Adj Break-Even Gap (Rs/kg) | P50 Margin (Empirical Draw) | Prob Loss | Flags |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **Cabbage** | Maha | Unspecified | Tier A | Rs 385,362 | [355,689 - 693,266] | Rs 436,268 | Rs 56.25 | Rs 63.68 | Rs 190.0 (2024) | -126.32 | Rs 339,858 | 19.2% | `extrapolated_2026` |
| **Carrot** | Maha | Unspecified | Tier A | Rs 413,993 | [382,116 - 744,774] | Rs 468,682 | Rs 64.25 | Rs 72.74 | Rs 244.0 (2024) | -171.26 | Rs 318,361 | 22.9% | `extrapolated_2026` |
| **Carrot** | Yala | Irrigated | Tier A | Rs 545,628 | [503,615 - 981,586] | Rs 617,706 | Rs 99.37 | Rs 112.49 | Rs 169.0 (2025) | -56.51 | Rs 242,371 | 30.3% | `extrapolated_2026` |
| **Cabbage** | Maha | Irrigated | Tier A | Rs 508,221 | [469,088 - 914,289] | Rs 575,357 | Rs 53.71 | Rs 60.80 | Rs 190.0 (2024) | -129.20 | Rs 197,855 | 31.7% | `extrapolated_2026` |
| **Carrot** | Maha | Irrigated | Tier A | Rs 535,011 | [493,815 - 962,485] | Rs 605,686 | Rs 103.32 | Rs 116.97 | Rs 244.0 (2024) | -127.03 | Rs 182,289 | 35.5% | `extrapolated_2026` |
| **Cabbage** | Yala | Irrigated | Tier A | Rs 527,781 | [487,142 - 949,479] | Rs 597,501 | Rs 62.03 | Rs 70.23 | Rs 87.0 (2025) | -16.77 | Rs 151,742 | 33.6% | `extrapolated_2026` |
| **Potato** | Maha | Rainfed | Tier B | Rs 481,228 | [479,303 - 865,247] | Rs 551,006 | Rs 73.41 | Rs 84.06 | Rs 229.0 (2024) | -144.94 | *Cost-Only* [P50: Rs 92,463] | 36.3% | `cost_only`, `extrapolated_2026` |
| **Potato** | Yala | Irrigated | Tier B | Rs 715,733 | [712,870 - 1,286,888] | Rs 819,514 | Rs 115.31 | Rs 132.03 | Rs 187.0 (2025) | -54.97 | *Cost-Only* [P50: -Rs 119,993] | 63.5% | `cost_only`, `extrapolated_2026` |
| **Potato** | Maha | Irrigated | Tier B | Rs 681,372 | [678,647 - 1,225,107] | Rs 780,171 | Rs 108.62 | Rs 124.37 | Rs 229.0 (2024) | -104.63 | *Cost-Only* [P50: -Rs 143,684] | 66.3% | `cost_only`, `extrapolated_2026` |

---

### 2.3 District Evaluation: Anuradhapura (20 Scenarios)

| Crop | Season | Irrigation | Tier | Pred Cost 2026 | 80% Conformal Cost Interval | Typical Cost Estimate | Break-Even Price (Rs/kg) | Adj Break-Even Price (Rs/kg) | Latest Farm-Gate Price & Yr | Adj Break-Even Gap (Rs/kg) | P50 Margin (Empirical Draw) | Prob Loss | Flags |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **Green Chilli** | Yala | Rainfed | Tier A | Rs 388,114 | [358,229 - 698,217] | Rs 439,384 | Rs 96.50 | Rs 109.25 | Rs 181.0 (2025) | -71.75 | Rs 1,330,348 | 1.4% | `extrapolated_2026` |
| **Green Chilli** | Yala | Irrigated | Tier A | Rs 513,851 | [474,284 - 924,417] | Rs 581,730 | Rs 98.42 | Rs 111.42 | Rs 181.0 (2025) | -69.58 | Rs 1,186,941 | 3.5% | `extrapolated_2026` |
| **Brinjal** | Maha | Irrigated | Tier A | Rs 440,530 | [406,610 - 792,514] | Rs 498,725 | Rs 54.31 | Rs 61.48 | Rs 294.0 (2024) | -232.52 | Rs 914,903 | 3.0% | `extrapolated_2026` |
| **Green Chilli** | Maha | Rainfed | Tier A | Rs 352,196 | [325,077 - 633,601] | Rs 398,721 | Rs 160.67 | Rs 181.90 | Rs 398.0 (2024) | -216.10 | Rs 783,393 | 12.2% | `extrapolated_2026` |
| **Green Chilli** | Maha | Irrigated | Tier A | Rs 428,806 | [395,788 - 771,423] | Rs 485,452 | Rs 77.30 | Rs 87.52 | Rs 398.0 (2024) | -310.48 | Rs 694,729 | 16.8% | `extrapolated_2026` |
| **Pumpkin** | Maha | Rainfed | Tier A | Rs 141,001 | [130,144 - 253,660] | Rs 159,627 | Rs 50.77 | Rs 57.48 | Rs 108.0 (2024) | -50.52 | Rs 35,527 | 40.1% | `extrapolated_2026` |
| **Pumpkin** | Maha | Irrigated | Tier A | Rs 153,215 | [141,417 - 275,634] | Rs 173,455 | Rs 47.73 | Rs 54.04 | Rs 108.0 (2024) | -53.96 | Rs 21,716 | 43.9% | `extrapolated_2026` |
| **Pumpkin** | Maha | Unspecified | Tier A | Rs 157,249 | [145,141 - 282,892] | Rs 178,022 | Rs 27.82 | Rs 31.49 | Rs 108.0 (2024) | -76.51 | Rs 16,998 | 45.2% | `extrapolated_2026` |
| **Gingelly** | Yala | Unspecified | Tier B | Rs 39,409 | [39,251 - 70,857] | Rs 45,123 | Rs 193.18 | Rs 221.19 | Rs 356.0 (2025) | -134.81 | *Cost-Only* [P50: -Rs 1,797] | 53.4% | `cost_only`, `extrapolated_2026` |
| **Gingelly** | Yala | Rainfed | Tier B | Rs 45,319 | [45,138 - 81,484] | Rs 51,890 | Rs 216.84 | Rs 248.28 | Rs 356.0 (2025) | -107.72 | *Cost-Only* [P50: -Rs 9,066] | 62.0% | `cost_only`, `extrapolated_2026` |
| **Paddy** | Yala | Irrigated | Tier B | Rs 140,617 | [140,055 - 252,830] | Rs 161,007 | Rs 68.26 | Rs 78.16 | Rs 113.0 (2025) | -34.84 | *Cost-Only* [P50: -Rs 18,295] | 56.9% | `cost_only`, `extrapolated_2026` |
| **Gingelly** | Maha | Unspecified | Tier B | Rs 63,273 | [63,020 - 113,764] | Rs 72,447 | Rs 32.15 | Rs 36.81 | Rs 36.0 (2015) | Stale/NA | *Cost-Only* [P50: -Rs 28,229] | 78.2% | `cost_only`, `extrapolated_2026` |
| **Kurakkan** | Maha | Irrigated | Tier B | Rs 92,133 | [91,765 - 165,656] | Rs 105,493 | Rs 333.82 | Rs 382.22 | Rs 339.0 (2024) | +43.22 | *Cost-Only* [P50: -Rs 50,659] | 90.8% | `cost_only`, `extrapolated_2026` |
| **Kurakkan** | Maha | Rainfed | Tier B | Rs 92,766 | [92,395 - 166,794] | Rs 106,217 | Rs 202.77 | Rs 232.17 | Rs 339.0 (2024) | -106.83 | *Cost-Only* [P50: -Rs 51,418] | 90.9% | `cost_only`, `extrapolated_2026` |
| **Paddy** | Maha | Irrigated | Tier B | Rs 143,523 | [142,949 - 258,054] | Rs 164,334 | Rs 78.79 | Rs 90.22 | Rs 122.0 (2024) | -31.78 | *Cost-Only* [P50: -Rs 53,151] | 75.7% | `cost_only`, `extrapolated_2026` |
| **Black Gram** | Maha | Irrigated | Tier B | Rs 92,504 | [92,134 - 166,323] | Rs 105,917 | Rs 218.69 | Rs 250.40 | Rs 294.0 (2024) | -43.60 | *Cost-Only* [P50: -Rs 70,322] | 89.7% | `cost_only`, `extrapolated_2026` |
| **Black Gram** | Maha | Rainfed | Tier B | Rs 93,841 | [93,466 - 168,726] | Rs 107,448 | Rs 422.71 | Rs 484.00 | Rs 294.0 (2024) | +190.00 | *Cost-Only* [P50: -Rs 72,026] | 90.0% | `cost_only`, `extrapolated_2026` |
| **Maize** | Maha | Rainfed | Tier B | Rs 134,777 | [134,237 - 242,328] | Rs 154,319 | Rs 85.44 | Rs 97.83 | Rs 124.0 (2024) | -26.17 | *Cost-Only* [P50: -Rs 85,036] | 81.0% | `cost_only`, `extrapolated_2026` |
| **Maize** | Maha | Irrigated | Tier B | Rs 148,223 | [147,630 - 266,505] | Rs 169,716 | Rs 75.32 | Rs 86.24 | Rs 124.0 (2024) | -37.76 | *Cost-Only* [P50: -Rs 100,410] | 83.1% | `cost_only`, `extrapolated_2026` |
| **Maize** | Maha | Unspecified | Tier B | Rs 148,720 | [148,125 - 267,399] | Rs 170,285 | Rs 89.97 | Rs 103.02 | Rs 124.0 (2024) | -20.98 | *Cost-Only* [P50: -Rs 100,970] | 83.2% | `cost_only`, `extrapolated_2026` |

---

## 3. Tier A Monte Carlo Draw Comparison: Old (`lognormal`) vs New (`empirical_residual`)

### 3.1 Comparison Table (All 23 Tier A Scenarios)

| District | Crop | Season | Irrigation | Old P10 (Lognormal) | New P10 (Empirical) | Old P50 (Lognormal) | New P50 (Empirical) | Old P90 (Lognormal) | New P90 (Empirical) | Old P(Loss) | New P(Loss) |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Badulla | **Tomato** | Maha | Unspecified | Rs 304,684 | Rs 167,716 | Rs 953,426 | Rs 881,541 | Rs 1,914,884 | Rs 1,821,658 | 2.2% | 5.4% |
| Badulla | **Tomato** | Maha | Irrigated | Rs 192,202 | Rs 33,090 | Rs 849,792 | Rs 764,233 | Rs 1,818,723 | Rs 1,702,494 | 4.2% | 8.9% |
| Badulla | **Tomato** | Yala | Irrigated | Rs 173,060 | Rs 10,527 | Rs 815,477 | Rs 727,746 | Rs 1,750,415 | Rs 1,635,496 | 4.8% | 9.7% |
| Badulla | **Capsicum** | Maha | Rainfed | Rs 330,516 | Rs 230,300 | Rs 772,169 | Rs 710,272 | Rs 1,339,058 | Rs 1,263,864 | 0.6% | 3.5% |
| Badulla | **Capsicum** | Maha | Unspecified | Rs 256,926 | Rs 144,851 | Rs 709,142 | Rs 637,640 | Rs 1,278,464 | Rs 1,193,788 | 1.8% | 5.2% |
| Badulla | **Pole Bean** | Maha | Rainfed | Rs 180,751 | Rs 74,928 | Rs 641,647 | Rs 569,805 | Rs 1,304,339 | Rs 1,244,927 | 3.3% | 7.1% |
| Badulla | **Capsicum** | Maha | Irrigated | Rs 135,967 | -Rs 6,582 | Rs 605,109 | Rs 514,525 | Rs 1,176,796 | Rs 1,078,222 | 4.7% | 10.4% |
| Badulla | **Pole Bean** | Maha | Irrigated | Rs 9,424 | -Rs 134,390 | Rs 494,673 | Rs 404,920 | Rs 1,164,285 | Rs 1,075,884 | 9.4% | 16.4% |
| Badulla | **Pole Bean** | Yala | Irrigated | -Rs 121,526 | -Rs 265,094 | Rs 341,970 | Rs 243,620 | Rs 999,896 | Rs 906,376 | 18.7% | 27.1% |
| Nuwara Eliya | **Cabbage** | Maha | Unspecified | -Rs 30,981 | -Rs 128,333 | Rs 417,820 | Rs 339,858 | Rs 1,203,367 | Rs 1,115,795 | 12.0% | 19.2% |
| Nuwara Eliya | **Carrot** | Maha | Unspecified | -Rs 75,329 | -Rs 193,382 | Rs 413,412 | Rs 318,361 | Rs 1,155,300 | Rs 1,097,369 | 15.0% | 22.9% |
| Nuwara Eliya | **Carrot** | Yala | Irrigated | -Rs 160,575 | -Rs 310,757 | Rs 364,625 | Rs 242,371 | Rs 1,112,876 | Rs 1,019,838 | 20.0% | 30.3% |
| Nuwara Eliya | **Cabbage** | Maha | Irrigated | -Rs 172,232 | -Rs 302,770 | Rs 294,808 | Rs 197,855 | Rs 1,081,996 | Rs 980,415 | 21.9% | 31.7% |
| Nuwara Eliya | **Carrot** | Maha | Irrigated | -Rs 207,944 | -Rs 362,655 | Rs 292,129 | Rs 182,289 | Rs 1,044,152 | Rs 965,616 | 25.7% | 35.5% |
| Nuwara Eliya | **Cabbage** | Yala | Irrigated | -Rs 170,225 | -Rs 319,220 | Rs 255,621 | Rs 151,742 | Rs 900,763 | Rs 799,198 | 23.0% | 33.6% |
| Anuradhapura | **Green Chilli** | Yala | Rainfed | Rs 577,132 | Rs 486,427 | Rs 1,406,137 | Rs 1,330,348 | Rs 2,849,196 | Rs 2,767,866 | 0.3% | 1.4% |
| Anuradhapura | **Green Chilli** | Yala | Irrigated | Rs 442,272 | Rs 318,916 | Rs 1,277,347 | Rs 1,186,941 | Rs 2,733,667 | Rs 2,615,263 | 1.2% | 3.5% |
| Anuradhapura | **Brinjal** | Maha | Irrigated | Rs 404,038 | Rs 299,270 | Rs 1,011,039 | Rs 914,903 | Rs 1,834,343 | Rs 1,740,857 | 0.6% | 3.0% |
| Anuradhapura | **Green Chilli** | Maha | Rainfed | Rs 29,343 | -Rs 48,490 | Rs 875,894 | Rs 783,393 | Rs 3,122,039 | Rs 2,901,918 | 8.9% | 12.2% |
| Anuradhapura | **Green Chilli** | Maha | Irrigated | -Rs 54,796 | -Rs 148,080 | Rs 792,307 | Rs 694,729 | Rs 3,041,471 | Rs 2,808,419 | 12.3% | 16.8% |
| Anuradhapura | **Pumpkin** | Maha | Rainfed | -Rs 77,554 | -Rs 107,976 | Rs 60,652 | Rs 35,527 | Rs 332,533 | Rs 299,514 | 34.0% | 40.1% |
| Anuradhapura | **Pumpkin** | Maha | Irrigated | -Rs 91,083 | -Rs 125,049 | Rs 48,156 | Rs 21,716 | Rs 321,219 | Rs 287,018 | 37.5% | 43.9% |
| Anuradhapura | **Pumpkin** | Maha | Unspecified | -Rs 95,770 | -Rs 130,371 | Rs 44,114 | Rs 16,998 | Rs 317,239 | Rs 282,851 | 38.3% | 45.2% |

### 3.2 District Crop Ordering Audit
Comparing scenario rankings under `COST_DRAW_METHOD = "lognormal"` versus `"empirical_residual"` confirms:
- **Badulla Tier A Ordering:** `Tomato (Maha Unspecified)` $\rightarrow$ `Tomato (Maha Irrigated)` $\rightarrow$ `Tomato (Yala Irrigated)` $\rightarrow$ `Capsicum (Maha Rainfed)` $\rightarrow$ `Capsicum (Maha Unspecified)` $\rightarrow$ `Pole Bean (Maha Rainfed)` $\rightarrow$ `Capsicum (Maha Irrigated)` $\rightarrow$ `Pole Bean (Maha Irrigated)` $\rightarrow$ `Pole Bean (Yala Irrigated)` — **100% UNCHANGED (0 ordering changes)**.
- **Nuwara Eliya Tier A Ordering:** `Cabbage (Maha Unspecified)` $\rightarrow$ `Carrot (Maha Unspecified)` $\rightarrow$ `Carrot (Yala Irrigated)` $\rightarrow$ `Cabbage (Maha Irrigated)` $\rightarrow$ `Carrot (Maha Irrigated)` $\rightarrow$ `Cabbage (Yala Irrigated)` — **100% UNCHANGED (0 ordering changes)**.
- **Anuradhapura Tier A Ordering:** `Green Chilli (Yala Rainfed)` $\rightarrow$ `Green Chilli (Yala Irrigated)` $\rightarrow$ `Brinjal (Maha Irrigated)` $\rightarrow$ `Green Chilli (Maha Rainfed)` $\rightarrow$ `Green Chilli (Maha Irrigated)` $\rightarrow$ `Pumpkin (Maha Rainfed)` $\rightarrow$ `Pumpkin (Maha Irrigated)` $\rightarrow$ `Pumpkin (Maha Unspecified)` — **100% UNCHANGED (0 ordering changes)**.

### 3.3 Methodological Justification of Default
The decision to set `COST_DRAW_METHOD = "empirical_residual"` as the default is **not derived from optimizing backtest metrics or tuning for higher rank correlation**. Rather, it is grounded strictly in **consistency with the observed residual distribution**:
1. **Asymmetric Error Distribution:** Smallholder cultivation cost errors are not symmetric around 0. In Tier A, out-of-sample log residuals ($r = \ln(C / \hat{C})$) have mean $+0.1670$, median $+0.0801$, and positive skew extending to $+1.4768$. In Tier B, log residuals have mean $+0.2548$, median $+0.2158$, and span $[-0.3190, +0.9055]$.
2. **Failure of Lognormal Symmetry:** The legacy lognormal method assumed $\ln(C) \sim \mathcal{N}(\ln(\hat{C}), \sigma_{\log}^2)$, symmetrically centering cost draws around $\hat{C}$. This systematically under-sampled the severe expenditure spikes that farmers actually incurred in recent seasons.
3. **Distribution-Free Grounding:** Bootstrapping $r$ directly from observed expanding-window residuals preserves the exact empirical center, spread, and skewness of actual field prediction errors without imposing an artificial Gaussian bell curve.

---

## 4. Methodological Audit & Unverified Hypothesis Labels

In accordance with strict audit standards, every explanatory narrative and quantitative assertion not established by verified empirical data in the repository has been marked or sanitized:

### 4.1 Macroeconomic Exchange Rate & Input Inflation
- *Claim:* "Prior to March 2022, the Sri Lankan Rupee traded at approximately 150 to 200 LKR/USD... input costs surged by 150% to 250%."  
  > [!WARNING]
  > **[UNVERIFIED HYPOTHESIS - source needed]**: While the ExtraTrees cost model incorporates `USD_LKR_Rate` (300.73) as an input feature, specific historical exchange rates prior to 2022 and exact input cost inflation percentages (150% to 250%) are quoted without repository citations.

### 4.2 Post-Crisis Inflation Volatility
- *Claim:* "The model is correctly capturing post-crisis inflation volatility."  
  > [!WARNING]
  > **[UNVERIFIED HYPOTHESIS - source needed]**: The repository contains no continuous inflation index or time-series volatility measures. Coverage variation across test years (65.4% in 2023, 92.5% in 2024, 94.6% in 2025) reflects temporal calibration expansion, not verified capture of structural macroeconomic volatility dynamics.

### 4.3 Below-Band Classification and "Efficient Farms"
- *Claim:* "Farms falling below the 80% lower bound represent super-efficient or input-starved farms."  
  > [!WARNING]
  > **[UNVERIFIED HYPOTHESIS - source needed]**: Department of Agriculture field survey records (`coc_model_ready.csv`) capture reported expenditure only. They do not record input application adequacy, managerial efficiency, or agronomic practices. Expenditure falling below the 10th percentile empirical bound indicates lower recorded expenditure, not proven agronomic efficiency or starvation. All advisory texts have been neutralized accordingly.

### 4.4 Smallholder Grain Viability Narratives
- *Claim:* "Staple grains and pulses (Maize, Kurakkan, Black Gram) cannot generate positive economic returns under commercial market wages and post-crisis input costs."  
  > [!WARNING]
  > **[UNVERIFIED HYPOTHESIS - source needed]**: This blanket statement is empirically contradicted by the backtest dataset (`deep_audit_rows.csv`), where **95.38% of smallholder survey records in 2023–2025 earned positive realized economic returns**, including Maize and Black Gram records. The optimizer's negative projected margins on Tier B crops are an artifact of combining 2026 predicted costs with un-indexed pre-2023 survey farm-gate prices, not an absolute proof of agricultural unviability.

---

## 5. Methodological Conclusions

1. **2026 Cost Predictions Track Modern Survey Costs Closely:**  
   When compared against the most recent survey year in groups surveyed in 2024–2025, the 2026 predicted economic cost exhibits a ratio between **0.63 and 1.09** (mean ratio $\approx 0.88$). Ratios exceeding 1.5 occur almost exclusively in groups whose latest survey dates to 2014–2018.
2. **Conservative Policy for Tier B (`PROFIT_DISPLAY_TIER_B = False`):**  
   Because field crops lack weekly market price models and rely on historical survey farm-gate prices, providing simulated margin percentiles risks misleading smallholders. Setting `PROFIT_DISPLAY_TIER_B = False` by default and returning `cost_only` (cost, cash cost, break-even farm-gate price, adjusted break-even price, and latest survey price) protects farmers while preserving useful cost benchmarking.
3. **Adjusted Break-Even Enhances Practical Decision Support:**  
   The introduction of `typical_cost_estimate_lkr` and `break_even_price_adjusted_lkr_kg` gives smallholders an honest picture of realistic expenditure ($13.2\%$ higher for Tier A, $14.5\%$ higher for Tier B) without modifying underlying model weights.
4. **Empirical Residual Cost Draws Ground Risk Profiles:**  
   Transitioning to `empirical_residual` Monte Carlo sampling aligns simulated loss probabilities with actual survey overruns, eliminating artificial symmetry while preserving deterministic within-district crop rankings.
