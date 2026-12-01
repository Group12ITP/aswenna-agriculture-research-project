# Aswenna Optimizer Audit Notes & Empirical Discrepancies (`/agent/optimizer/NOTES.md`)

This document records empirical anomalies, data gaps, unit investigations, and methodological findings discovered while auditing and integrating the Department of Agriculture (DOA) and Central Bank of Sri Lanka (CBSL) data modules.

---

## 1. Investigation of Pumpkin (26.6%) & Cabbage (26.4%) Farm Shares in `joined_cost_price.csv`

The user requested an empirical check on the low farm share percentages for **Pumpkin** (median **26.60%**) and **Cabbage** (median **26.42%**) in [`profit_engine/joined_cost_price.csv`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/joined_cost_price.csv) before utilizing them, to report suspected mismatches rather than silently correcting them.

### 1.1 Red Pumpkin Data Trace ($N = 5$ observations)

| Year | Season | District | Farm-Gate Price (Rs/kg) | Mapped CBSL Commodity | Avg Retail Price (Rs/kg) | Farm Share (%) |
|:---:|:---:|:---|:---:|:---|:---:|:---:|
| 2017 | Maha | Anuradhapura | 33.69 | `Red Pumpkin` | 109.20 | 30.85% |
| 2018 | Maha | Anuradhapura | **9.80** | `Red Pumpkin` | 93.19 | **10.52%** |
| 2021 | Maha | Anuradhapura | 37.00 | `Red Pumpkin` | 212.79 | 17.39% |
| 2023 | Maha | Anuradhapura | 90.00 | `Red Pumpkin` | 338.35 | 26.60% |
| 2024 | Maha | Anuradhapura | 108.00 | `Red Pumpkin` | 266.57 | 40.51% |

**Findings & Data Evaluation:**
1. **Critical Sample Size Deficit ($N = 5 < 10$):**
   - The farm share is estimated from only 5 historical survey seasons in Anuradhapura.
2. **2018 Seasonal Market Glut Distortion:**
   - In Maha 2018, Anuradhapura experienced a severe localized pumpkin glut where farm-gate prices collapsed to Rs 9.80/kg. Urban Colombo retail prices remained at Rs 93.19/kg, creating an extreme outlier ratio of 10.52%.
3. **UNVERIFIED HYPOTHESIS - source needed (Wholesale Bulk Tare vs. Cut Retail Slices):**
   - *Hypothesis:* At the farm gate, pumpkins are harvested as whole fruits (average fruit weight 3–8 kg) and sold in bulk truckloads or gunny sacks where field buyers deduct weight for dirt, stems, and transport damage. At the retail level, pumpkins are sliced into 500g–1kg wedges, with the seeds and fibrous core discarded. The retail price per kilogram reflects pre-cleaned, sliced produce with trimming loss.
   - *Data status:* Neither physical tare deductions nor slicing rind loss are recorded as columns in `coc_model_ready.csv` or `joined_cost_price.csv`. This explanation is an unverified hypothesis and lacks empirical documentation in the repository.
4. **Policy Decision:**
   - We do **not** artificially inflate or smooth the Pumpkin ratio. We sample the empirical per-row ratios directly and attach the explicit flag `low_sample: True` ($N = 5 < 10$).

---

### 1.2 Cabbage Data Trace ($N = 11$ observations)

| Year | Season | District | Farm-Gate Price (Rs/kg) | Mapped CBSL Commodity | Avg Retail Price (Rs/kg) | Farm Share (%) |
|:---:|:---:|:---|:---:|:---|:---:|:---:|
| 2017 | Maha | Nuwara Eliya | 48.00 | `Cabbagge Seed` | 145.76 | 32.93% |
| 2017 | Yala | Nuwara Eliya | 37.00 | `Cabbagge Seed` | 130.29 | 28.40% |
| 2018 | Maha | Nuwara Eliya | 54.00 | `Cabbagge Seed` | 216.37 | 24.96% |
| 2018 | Yala | Nuwara Eliya | 36.52 | `Cabbagge Seed` | 138.24 | 26.42% |
| 2019 | Maha | Nuwara Eliya | 64.00 | `Cabbagge Seed` | 129.21 | 49.53% |
| 2021 | Maha | Nuwara Eliya | 85.00 | `Cabbagge Seed` | 286.26 | 29.69% |
| 2023 | Maha | Nuwara Eliya | 67.00 | `Cabbagge Seed` | 292.24 | 22.93% |
| 2023 | Yala | Nuwara Eliya | **97.00** | `Cabbagge Seed` | **644.30** | **15.06%** |
| 2024 | Maha | Nuwara Eliya | 71.00 | `Cabbagge Seed` | 395.13 | 17.97% |
| 2024 | Yala | Nuwara Eliya | 190.00 | `Cabbagge Seed` | 418.28 | 45.42% |
| 2025 | Yala | Nuwara Eliya | 87.00 | `Cabbagge Seed` | 364.69 | 23.86% |

**Findings & Data Evaluation:**
1. **UNVERIFIED HYPOTHESIS - source needed (Commodity Label Gloss "Cabbagge Seed"):**
   - *Hypothesis:* In Sri Lankan agricultural markets, cabbage is distinguished between "Seed Cabbage" (ඇට ගෝවා) grown from imported hybrid true seeds (dense heads commanding premium prices) and "Sucker/Ratoon Cabbage" (පත්තු ගෝවා) propagated vegetatively. CBSL bulletins categorize this series as `Cabbagge Seed` to designate head cabbage grown from hybrid true seeds, not planting seeds.
   - *Data status:* Neither the Sinhala naming gloss nor the ratoon/sucker propagation distinction exists in repository data files. The repository records only the string `Cabbagge Seed` in Central Bank weekly price bulletins. This explanation is an unverified hypothesis.
2. **UNVERIFIED HYPOTHESIS - source needed (Post-Harvest Spoilage & Outer Wrapper Trimming):**
   - *Hypothesis:* Nuwara Eliya upcountry cabbage transported down to Colombo terminal wholesale markets suffers severe post-harvest damage (outer leaf wilting, transit heat). Retailers strip 3 to 6 outer leaves (25%–35% gross weight loss) before offering heads at retail.
   - *Data status:* Physical wrapper leaf trimming and post-harvest weight loss percentages are not measured or recorded in any dataset column in this repository. This explanation is an unverified hypothesis.
3. **2023 Yala Disparity (Data-Supported):**
   - In 2023 Yala, retail price averaged Rs 644.30/kg due to fuel/transportation inflation, while farm-gate stood at Rs 97.00/kg (15.06% share).
4. **Policy Decision:**
   - The median ratio is **26.42%** ($N = 11 \ge 10$). The per-row ratios are preserved and sampled as an empirical distribution without artificial smoothing.

---

## 2. Cash Cost vs. Economic Cost Ratios

Smallholders frequently distinguish between **Economic Cost** (which includes imputed values for unpaid family labor, owned land rent, and draft animals) and **Cash Cost** (actual out-of-pocket operational cash required for purchased seeds, agrochemicals, hired machinery, and hired labor).

The Department of Agriculture records both `Total_Cost_Incl_Imputed` (Economic Cost) and `Total_Cost_Excl_Imputed` (Cash Cost). Across the 641 survey rows, the median ratios are established below:

| Crop | Survey Observations ($N$) | Cash-to-Economic Ratio (`Cash / Total`) | Imputed Share (Family Labor/Land) | Practical Significance |
|:---|:---:|:---:|:---:|:---|
| **Red Onion** | 29 | **91.51%** | 8.49% | Almost entirely cash-financed (costly purchased bulbs/seed sets). |
| **Green Gram** | 7 | **85.84%** | 14.16% | Highly mechanized harvest or hired contract labor. |
| **Manioc** | 10 | **83.65%** | 16.35% | High hired harvesting labor. |
| **Potato** | 34 | **80.20%** | 19.80% | High cash outlays for seed tubers and systemic fungicides. |
| **Cabbage** | 15 | **77.29%** | 22.71% | High commercial fertilizer and hybrid seed costs. |
| **Carrot** | 16 | **76.92%** | 23.08% | Hired manual washing, grading, and commercial seed. |
| **Black Gram** | 22 | **75.82%** | 24.18% | Moderate family labor. |
| **Sweet Potato** | 9 | **73.76%** | 26.24% | Standard commercial tuber cash profile. |
| **Soybean** | 9 | **73.13%** | 26.87% | Commercial seed and combine harvesting. |
| **Pumpkin** | 7 | **72.73%** | 27.27% | Hired transport and field watch labor. |
| **Big Onion** | 9 | **72.35%** | 27.65% | Significant nursery and curing family labor. |
| **Paddy** | 293 | **71.06%** | 28.94% | 29% of paddy farming input is unpaid family labor. |
| **Maize** | 40 | **69.85%** | 30.15% | High mechanized shelling cash expense. |
| **Groundnut** | 7 | **69.06%** | 30.94% | Pod stripping family labor. |
| **Gingelly** | 17 | **67.23%** | 32.77% | Traditional rainfed grain with heavy family threshing. |
| **Capsicum** | 7 | **66.22%** | 33.78% | Frequent picking intervals reliant on family hands. |
| **Bitter Gourd** | 6 | **65.23%** | 34.77% | Trellis construction using owned sticks and family labor. |
| **Brinjal** | 16 | **63.77%** | 36.23% | High repetitive picking labor. |
| **Tomato** | 25 | **58.76%** | 41.24% | Over 41% of tomato cultivation is unpaid family labor. |
| **Pole Bean** | 23 | **56.99%** | 43.01% | Staking and frequent harvesting require intense family effort. |
| **Cowpea** | 17 | **54.74%** | 45.26% | Nearly half of cultivation is unpaid family labor. |
| **Green Chilli** | 16 | **51.87%** | 48.13% | 48% family labor across 8 to 12 selective picking rounds. |
| **Kurakkan** | 7 | **39.96%** | 60.04% | 60% family labor (traditional slash-and-burn finger millet). |

---

## 3. Tier A vs. Tier B Crop Revenue Taxonomy

The optimizer operates under a two-tier revenue structure:

### Tier A: 9 Commercial Vegetables with Active Multi-Horizon ML Forecasters
- **Crops:** *Bitter Gourd, Brinjal, Cabbage, Capsicum, Carrot, Green Chilli, Pole Bean, Pumpkin, Tomato*.
- **Retail Price Source:**
  - If target harvest month corresponds to horizon $h \in \{1, 4, 8, 12\}$: Evaluated via `forecast_price`. Flag `stale_price = True` if target is in the past ($h \in \{1, 4, 8\}$ relative to 2026-10-21); `stale_price = False` for $h=12$.
  - If harvest date falls beyond horizon (e.g. cultivation cycle $> 3$ months): Evaluated via 4-year/multi-year historical seasonal average for the harvest month. Labeled strictly `"historical_seasonal_average"`.
- **Farm-Gate Transmission:** Sampled from empirical per-row ratios in `profit_engine/joined_cost_price.csv`.
- **Revenue Basis:** `"farm_gate_adjusted"`.

### Tier B: 14 Field and Grain Crops Lacking Machine Learning Price Forecasters
- **Crops:** *Big Onion, Red Onion, Potato, Cowpea, Green Gram, Black Gram, Gingelly, Groundnut, Kurakkan, Maize, Manioc, Paddy, Soybean, Sweet Potato*.
- **Price Source:** Historical median `Price_of_Produce` realized by surveyed farmers during the **most recent 3 survey years** for that specific crop and district.
- **Flags:**
  - `low_sample`: Flagged if $N < 8$.
  - `fewer_than_3_years_data`: Flagged if the survey history for that district covers fewer than 3 unique years (e.g. `Cowpea` in Monaragala has only 2024; `Maize` in Ampara West has only 2017 & 2021; `Paddy` in Ampara project has only 2020).
- **Revenue Basis:** `"historical_farm_gate_median"`.

---

## 4. Unsupported Management Levers

The following farmer interventions cannot be simulated by the models:

1. **Fertilizer Reduction or Substitution:**
   - `NOT_SUPPORTED`: The DOA SEPC Cost of Cultivation regression model uses macroeconomic indicators (USD/LKR, diesel index, wage rates) and does not take physical fertilizer dosage (kg/ac of Urea, TSP, MOP) as inputs. Simulating yield or cost changes from reduced fertilizer dosage is unsupported.
2. **District Arbitrage for Produce Price:**
   - `NOT_SUPPORTED`: Central Bank vegetable price forecasts are national terminal retail benchmarks. The forecasting models do not generate spatial price differentials between districts.
3. **Planting-Week Effects on Cultivation Cost:**
   - `NOT_SUPPORTED`: Cost models are calibrated on seasonal aggregates (Maha vs. Yala) and do not respond to specific planting weeks.
