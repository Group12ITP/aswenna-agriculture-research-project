# Data Cleaning Documentation: coc_model_ready_v3.csv

This document details all data cleaning and validation rules applied to produce the production dataset `data/coc_model_ready_v3.csv` from historical Department of Agriculture (DOA) Cost of Cultivation (COC) survey records.

No data changes exist in `v3` beyond the three targeted, evidence-based fixes documented below. All raw original records remain preserved in upstream sources.

---

## 1. Wage Rate Fixes (7 Rows)

### Background & Operational Rule
Agricultural daily wage rates (`Labour_Wage_Rate`) across Sri Lankan crop surveys reflect standard daily labor compensation (historically Rs. 800–1,500/day in 2014–2019, rising to Rs. 2,000–3,500/day in 2022–2025).

Operational Rule: For rows where `Total_Labour_Days > 0`, non-null `Labour_Cost` and `Labour_Wage_Rate`, the implied daily wage is computed as `Labour_Cost / Total_Labour_Days`. The wage rule flags ratio <0.9 or >1.1 (`Labour_Wage_Rate / (Labour_Cost / Total_Labour_Days)`).

Flagged rows identified:
- **6 paddy rows**: recorded wage is 8 to 11 times (8-11x) the value implied by `Labour_Cost / Total_Labour_Days`; cause not established.
- **The 7th row**: an Anuradhapura Maize Maha 2014 row (ratio 0.897; recorded Rs 892.0 vs implied Rs 994.83).

### Treatment & Counts
- **Action**: `Labour_Wage_Rate` is replaced with the implied daily wage (`Labour_Cost / Total_Labour_Days`).
- **Counts**: **7 rows total** (6 paddy rows and 1 maize row).
- **Change Log**: Documented in [`outputs/wage_fix_log.csv`](file:///c:/Users/ASUS/Desktop/research%20model/outputs/wage_fix_log.csv).

---

## 2. Seed Quantity & Unit Resolution: Year-Relative Rules

### Background & Operational Rules
Survey records prior to standardization occasionally omitted the explicit `Seed_Unit` string while recording reasonable seed rates and seed expenditure. Conversely, certain rows recorded anomalous or negative seed unit prices indicative of erroneous entries or non-seed transactions.

Rather than applying rigid cross-decade nominal thresholds, year-relative price heuristics were applied based on the median `Seed_Unit_Price` of verified `kg`-labelled records for the same `Year_Start`:

1. **Seed rule (i) - Blank Unit Assumption**:
   Assumption: blank unit treated as kg when price and quantity match kg-labelled rows of the same year (specifically, a row with blank `Seed_Unit`, `Seed_Quantity` in [20, 120], and `Seed_Unit_Price` between 0.5x and 2.0x the median `Seed_Unit_Price` of verified kg rows of the same `Year_Start` is treated as kg).
   - **Counts**: 37 total rows changed (36 non-aggregate paddy rows) across Year_Start 2015–2025.
   - **Impact**: Expanded high-quality paddy seed training observations from 147 to 183 rows under the assumption stated above.

2. **Rule (ii) - Erroneous Price Invalidation**:
   `Seed_kg_ac` is set to NaN (by clearing `Seed_Unit` to NaN) where `Seed_Unit_Price` is negative or < 0.5x that year's median `Seed_Unit_Price`.
   - **Counts**: 4 total rows changed (3 non-aggregate rows in Year_Start 2024: Gampaha Yala, Kurunegala Yala Irrigated, and Kurunegala Yala Rainfed, where prices were Rs. 85–88/kg against the 2024 median of Rs. 300.0/kg).
   - **Impact**: These rows were excluded because the recorded seed price is below 0.5x the year median; not verified against source tables.

- Change Log: Documented in [`outputs/v3b_change_log.csv`](file:///c:/Users/ASUS/Desktop/research%20model/outputs/v3b_change_log.csv).

---

## 3. Fertilizer Application Rate Cleaning: Identical Values Rows (Rule iii)

### Background & Operational Definition
In the DOA 2020 survey records, 3 rows had identical values or all values >= 90 across fertilizer types:
- **Kalutara, Yala 2020 Rainfed**: Recorded Urea = 97, TSP = 97, MOP = 97.
- **Trincomalee, Yala 2020 Irrigated**: Recorded Urea = 100, TSP = 100, MOP = 100.
- **Whole Island, Yala 2020 Rainfed (Aggregate)**: Recorded Urea = 97, TSP = 96, MOP = 97.

Operational Definition of Rule (iii):
For Paddy rows where Urea, TSP, and MOP reported quantities are all non-null, if all three quantities are equal (Urea == TSP == MOP) or all three quantities are >= 90 (Urea >= 90 and TSP >= 90 and MOP >= 90).

### Action & Row Counts Reconciliation
- **Action**: All total and split fertilizer quantity columns (`Fertilizer_Urea_Qty`, `Fertilizer_Basal_Urea_Qty`, `Fertilizer_Top_Urea_Qty`, `Fertilizer_TSP_Qty`, `Fertilizer_Basal_TSP_Qty`, `Fertilizer_MOP_Qty`, `Fertilizer_Basal_MOP_Qty`, `Fertilizer_Top_MOP_Qty`) are set to NaN. This ensures `train_requirements.py::total_or_split()` does not fall back to partial split columns.
- **Row Counts (2 vs 3 Reconciled)**:
  - **3 rows total** modified in the full survey table.
  - **2 non-aggregate rows** at the district level (Kalutara Yala 2020 and Trincomalee Yala 2020).
  - **1 aggregate row** (Whole Island Yala 2020).
  - Downstream models filter out Whole Island aggregate rows (`exclude_aggregates=True`), so exactly 2 rows affect model training and evaluation.
- **Impact**: Excluding these rows changes 2020 TSP MAE from 22.1 to 13.0 kg/ac; the rows have not been verified against the DCS tables.
- Change Log: Documented in [`outputs/v3b_change_log.csv`](file:///c:/Users/ASUS/Desktop/research%20model/outputs/v3b_change_log.csv).

---

## 4. Change-Log Audit Files

All modifications are audited and verified row-by-row in the following output files:
- [`outputs/wage_fix_log.csv`](file:///c:/Users/ASUS/Desktop/research%20model/outputs/wage_fix_log.csv): Baseline wage cleaning records.
- [`outputs/v3_change_log.csv`](file:///c:/Users/ASUS/Desktop/research%20model/outputs/v3_change_log.csv): Fixed-threshold candidate log.
- [`outputs/v3b_change_log.csv`](file:///c:/Users/ASUS/Desktop/research%20model/outputs/v3b_change_log.csv): Year-relative seed heuristics, 2024 price invalidations, and 2020 fertilizer percentage fixes.

---

> [!NOTE]
> The DL weights were trained on v2 and only their tree fallback uses v3.

---

## 5. Expenditure Range Methodology Selection (Range v1)

For the Paddy scope, Method b (unscaled quadrature) was selected and implemented for expenditure range estimation:
Expenditure Range = Point Total +/- sqrt(sum(Item Half-Widths^2))
where items comprise seed, urea, TSP, MOP costs and labor cost. Overridden items contribute zero half-width, and the low bound is clamped at zero. The pooled scope retains sum-of-bounds.

### Methodological Context & Caveats
- **Sample Size**: Method b was chosen with only 80 complete records (rows with positive seed, urea, TSP, MOP quantities, and labor cost across 2018–2025).
- **2021 Under-Coverage**: 2021 was under-covered (3 of 5 rows covered, 60.0%).
- **In-Sample Conformal Calibration**: Each item's q was calibrated on the same forward errors, so coverage is partly in-sample.
