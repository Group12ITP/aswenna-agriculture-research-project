# Table T1: Data Cleaning Rules and Observations Modified

| Rule_ID | Target_Category | Rule_Name | Rule_Description | Rows_Changed_Total | Rows_Changed_Non_Aggregate | Affected_Years | Source_Change_Log |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule 1 | Labour Wage Rate | Wage outlier correction | Wage rule flags ratio <0.9 or >1.1 (Labour_Wage_Rate / implied wage); 6 paddy rows are 8-11x; the 7th is an Anuradhapura Maize Maha 2014 row (ratio 0.897); cause not established; wage replaced with implied value (Labour_Cost / Total_Labour_Days). | 7 | 7 | 2014-2021 | outputs/wage_fix_log.csv |
| Rule (i) | Seed Quantity & Unit | Blank Seed_Unit assumption | Assumption: blank unit treated as kg when price and quantity match kg-labelled rows of the same year. | 37 | 36 | 2015-2025 | outputs/v3b_change_log.csv |
| Rule (ii) | Seed Quantity & Unit | Erroneous seed price invalidation | Cleared Seed_kg_ac to NaN where Seed_Unit_Price was negative or <0.5x of Year_Start median verified price (not verified against source tables). | 4 | 3 | 2024 | outputs/v3b_change_log.csv |
| Rule (iii) | Fertilizer (Urea, TSP, MOP) | Fertilizer identical values | Paddy rows where Urea, TSP, and MOP reported quantities are all equal or all >= 90; total and split quantity columns set to NaN. 3 rows modified total (2 non-aggregate district rows: Kalutara Yala 2020, Trincomalee Yala 2020; 1 Whole Island aggregate row: Whole Island Yala 2020). | 3 | 2 | 2020 | outputs/v3b_change_log.csv |
