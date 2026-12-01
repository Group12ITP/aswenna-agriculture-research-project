# Aswenna Empirical Coverage Matrix & Data Audit

**Document:** `/agent/COVERAGE.md`  
**Generated Date:** October 2026  
**Reference Today Date:** 2026-10-21  
**Audit Principle:** Resolved strictly against active disk files, raw databases, and trained pipeline artifacts, not textual assumptions.

---

## 1. Crop-by-Crop Cross-Module Coverage (All 23 Cost Crops)

The Department of Agriculture (DOA) Socio Economics and Planning Centre (SEPC) Cost of Cultivation model is trained on **23 crops** in [`COC folder/data/processed/coc_model_ready.csv`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/data/processed/coc_model_ready.csv) ($N=641$ rows).

The table below settles the cross-module alignment across the 23 cost crops, the 32-commodity weekly price forecasting suite, and the 26 DOA crop calendars.

### 1.1 Resolution of the Onion, Potato, Cowpea & Green Gram Discrepancy
> [!IMPORTANT]
> **Definitive Finding on Price Coverage:**  
> The previous audit text stated that "only 8 crops lack prices" under the assumption that `Local Potatoes`, `B.Onions Local`, `Red Onions Average`, `Cowpea Whole Average`, and `Green Gram Average` in the raw ETL master ([Price folder/etl/_output/master_prices_long.csv](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/etl/_output/master_prices_long.csv)) were part of the active price forecaster.  
> **Inspection of the active machine learning training data ([Price folder/veg_price_forecasting/data/raw/vegetables_wide.csv](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/data/raw/vegetables_wide.csv)) and frozen model manifests reveals:**  
> The trained multi-horizon price forecasting suite covers **EXACTLY 32 commodities**, all of which are **fresh vegetables** (8 leafy, 15 lowland vegetables, 9 upcountry vegetables).  
> **Potato, Big Onion, Red Onion, Cowpea, and Green Gram were NEVER included in the 32-vegetable training matrix and have NO trained machine learning models in `veg_price_forecasting`.**  
> Therefore, among the 23 cost-model crops:
> - **ONLY 9 CROPS HAVE TRAINED PRICE FORECASTING MODELS** (Bitter Gourd, Brinjal, Cabbage, Capsicum, Carrot, Green Chilli, Pole Bean, Pumpkin, Tomato).
> - **14 CROPS HAVE NO TRAINED PRICE FORECASTING MODELS** (Big Onion, Red Onion, Potato, Cowpea, Green Gram, Black Gram, Gingelly, Groundnut, Kurakkan, Maize, Manioc, Paddy, Soybean, Sweet Potato).

### 1.2 Master Coverage Matrix (23 Cost Crops)

| # | Cost Crop | Observed Districts (`coc_model_ready.csv`) | Observed Seasons | Observed Irrigation Regimes | Calendar File (`src/data/calendars/`) | Price Series in 32-Veg Model? | Price-Covered with Confidence? | Cross-Module Status |
|:---:|:---|:---|:---:|:---:|:---|:---:|:---:|:---|
| 1 | **Big Onion** | Matale | Maha, Yala | Irrigated, Unspecified | `big-onion/dry-intermediate.json` (Dry, Inter) | ❌ **No** *(Raw ETL only)* | ❌ **No** | Cost + Calendar only. Profit not computable via ML price. |
| 2 | **Bitter Gourd** | Hambantota | Maha, Yala | Irrigated | ❌ *None* | ✅ `Bitter Guard` (Lowland) | ✅ **Yes** | Cost + Price only. No planting calendar. |
| 3 | **Black Gram** | Anuradhapura, Mahaweli System H, Vavuniya | Maha, Yala | Irrigated, Rainfed, Unspecified | `black-gram/dry.json`<br>`black-gram/intermediate.json` | ❌ **No** | ❌ **No** | Cost + Calendar only. No price series. |
| 4 | **Brinjal** | Anuradhapura, Hambantota | Maha, Yala | Irrigated | ❌ *None* | ✅ `Brinjal` (Lowland) | ✅ **Yes** | Cost + Price only. No planting calendar. |
| 5 | **Cabbage** | Nuwara Eliya | Maha, Yala | Irrigated, Unspecified | ❌ *None* | ✅ `Cabbagge Seed` (Upcountry) | ✅ **Yes** *(Clerical name)* | Cost + Price only. No planting calendar. |
| 6 | **Capsicum** | Badulla | Maha only | Irrigated, Rainfed, Unspecified | ❌ *None* | ✅ `Cap Chillies` (Lowland) | ✅ **Yes** | Cost + Price only. No planting calendar. |
| 7 | **Carrot** | Nuwara Eliya | Maha, Yala | Irrigated, Unspecified | ❌ *None* | ✅ `Carrot` (Upcountry) | ✅ **Yes** | Cost + Price only. No planting calendar. |
| 8 | **Cowpea** | Ampara, Monaragala | Maha, Yala | Rainfed, Unspecified | `cowpea/dry.json`<br>`cowpea/intermediate.json` | ❌ **No** *(Raw ETL only)* | ❌ **No** | Cost + Calendar only. No ML price model. |
| 9 | **Gingelly** | Anuradhapura, Hambantota | Maha, Yala | Rainfed, Unspecified | `sesame/dry-intermediate.json` (Dry, Inter) | ❌ **No** | ❌ **No** | Cost + Calendar only. No price series. |
| 10 | **Green Chilli** | Anuradhapura | Maha, Yala | Irrigated, Rainfed | `chilli/dry.json`<br>`chilli/intermediate.json`<br>`chilli/wet.json` | ✅ `Green Chillies` (Lowland) | ✅ **Yes** | **Fully Covered (Cost + Price + Calendar).** Only crop with full triple-stack coverage! |
| 11 | **Green Gram** | Hambantota | Maha only | Rainfed, Unspecified | `green-gram/dry.json`<br>`green-gram/intermediate.json` | ❌ **No** *(Raw ETL only)* | ❌ **No** | Cost + Calendar only. No ML price model. |
| 12 | **Groundnut** | Monaragala | Maha only | Rainfed, Unspecified | `ground-nut/dry-intermediate.json` (Dry, Inter) | ❌ **No** | ❌ **No** | Cost + Calendar only. No price series. |
| 13 | **Kurakkan** | Anuradhapura | Maha only | Irrigated, Rainfed | `finger-millet/dry-intermediate.json` (Dry, Inter) | ❌ **No** | ❌ **No** | Cost + Calendar only. No price series. |
| 14 | **Maize** | Ampara, Ampara (West), Anuradhapura, Badulla, Mahaweli System H, Monaragala | Maha, Yala | Irrigated, Rainfed, Unspecified | `maize/dry.json`<br>`maize/intermediate.json` | ❌ **No** | ❌ **No** | Cost + Calendar only. No price series. |
| 15 | **Manioc** | Gampaha | Maha, Yala | Rainfed | ❌ *None* | ❌ **No** | ❌ **No** | Cost only. No calendar, no price model. |
| 16 | **Paddy** | 18 districts (Islandwide) | Maha, Yala | Irrigated, Rainfed, Unspecified | `paddy/dry-intermediate-irrigated.json`<br>`paddy/dry-intermediate-rainfed.json`<br>`paddy/wet.json` | ❌ **No** *(Milled rice only, raw unhusked paddy absent)* | ❌ **No** | Cost + Calendar only. Structural mismatch with retail rice. |
| 17 | **Pole Bean** | Badulla, Matale | Maha, Yala | Irrigated, Rainfed, Unspecified | ❌ *None* | ✅ `Beans Green` (Upcountry) | ✅ **Yes** | Cost + Price only. No planting calendar. |
| 18 | **Potato** | Badulla, Nuwara Eliya | Maha, Yala | Irrigated, Rainfed, Unspecified | `potato/dry.json`<br>`potato/intermediate.json`<br>`potato/wet.json` | ❌ **No** *(Raw ETL only)* | ❌ **No** | Cost + Calendar only. No ML price model. |
| 19 | **Pumpkin** | Anuradhapura | Maha only | Irrigated, Rainfed, Unspecified | ❌ *None* | ✅ `Red Pumpkin` (Lowland) | ✅ **Yes** | Cost + Price only. No planting calendar. |
| 20 | **Red Onion** | Jaffna, Puttalam, Trincomalee | Maha, Yala | Irrigated, Rainfed, Unspecified | `red-onion/dry.json`<br>`red-onion/intermediate.json` | ❌ **No** *(Raw ETL only)* | ❌ **No** | Cost + Calendar only. No ML price model. |
| 21 | **Soybean** | Mahaweli System H | Maha, Yala | Irrigated | `soya-bean/dry.json`<br>`soya-bean/intermediate.json` | ❌ **No** | ❌ **No** | Cost + Calendar only. No price series. |
| 22 | **Sweet Potato** | Matale | Maha, Yala | Irrigated | ❌ *None* | ❌ **No** | ❌ **No** | Cost only. No calendar, no price series. |
| 23 | **Tomato** | Badulla, Kandy | Maha, Yala | Irrigated, Unspecified | ❌ *None* | ✅ `Tomatoe No1.` (Upcountry) | ✅ **Yes** | Cost + Price only. No planting calendar. |

---

## 2. Yield-Per-Acre Ground Truth Analysis

### 2.1 Presence of Yield Column
- **Column Name:** `Average_Yield_kg_ac` (average crop yield in kilograms per acre).
- **Files Containing Yield:**
  - `COC folder/data/processed/coc_model_ready.csv` (641 total rows, **576 non-null rows, 575 valid non-zero rows**).
  - `COC folder/data/processed/coc_features_dedup.csv` (642 total rows).
  - `COC folder/data/processed/coc_master_v2.csv` (658 total rows).
  - `profit_engine/joined_cost_price.csv` (99 pilot rows).
- **Missing Yield Count:** Exactly **66 rows** lack yield data (63 rows in Paddy where survey sheets reported missing/zero yields during crop failures, and 3 rows in Red Onion).

### 2.2 Yield Statistics per Crop (Empirical Ranges in kg/acre)

| Crop | Observations ($N$) | Min Yield (kg/ac) | Median Yield (kg/ac) | Max Yield (kg/ac) | Standard Deviation |
|:---|:---:|:---:|:---:|:---:|:---:|
| **Big Onion** | 9 | 5,404.0 | 6,730.0 | 9,976.0 | 1,469.7 |
| **Bitter Gourd** | 6 | 3,820.0 | 5,140.0 | 6,041.0 | 838.6 |
| **Black Gram** | 22 | 147.0 | 310.0 | 538.0 | 108.3 |
| **Brinjal** | 16 | 4,921.0 | 8,373.5 | 10,226.0 | 1,770.8 |
| **Cabbage** | 15 | 4,972.0 | 8,689.0 | 13,659.0 | 2,126.8 |
| **Capsicum** | 7 | 2,633.0 | 3,642.0 | 5,106.0 | 837.2 |
| **Carrot** | 16 | 2,851.5 | 5,468.0 | 7,300.0 | 1,170.8 |
| **Cowpea** | 17 | 147.0 | 254.0 | 439.0 | 68.6 |
| **Gingelly** | 17 | 123.0 | 221.0 | 1,968.0 | 425.9 |
| **Green Chilli** | 16 | 944.0 | 4,447.5 | 8,086.0 | 2,168.1 |
| **Green Gram** | 7 | 265.0 | 285.0 | 396.0 | 47.9 |
| **Groundnut** | 7 | 326.0 | 550.0 | 622.0 | 107.0 |
| **Kurakkan** | 7 | 276.0 | 430.0 | 523.0 | 83.1 |
| **Maize** | 40 | 630.0 | 1,616.0 | 2,164.0 | 338.2 |
| **Manioc** | 10 | 4,038.0 | 5,519.5 | 7,343.0 | 1,027.6 |
| **Paddy** | 230 | 623.0 | 1,775.5 | 2,746.0 | 336.1 |
| **Pole Bean** | 23 | 1,176.0 | 3,311.0 | 4,734.0 | 823.1 |
| **Potato** | 34 | 3,300.0 | 5,788.0 | 7,265.0 | 973.9 |
| **Pumpkin** | 7 | 1,284.0 | 3,210.0 | 5,653.0 | 1,489.1 |
| **Red Onion** | 26 | 3,571.0 | 4,671.5 | 6,399.0 | 694.0 |
| **Soybean** | 9 | 704.0 | 912.0 | 1,121.0 | 145.4 |
| **Sweet Potato** | 9 | 6,356.0 | 7,680.0 | 8,818.0 | 772.3 |
| **Tomato** | 25 | 4,115.0 | 7,388.0 | 10,155.0 | 1,691.0 |

### 2.3 Yield Breakdown by Crop, District, and Season (Sample of Key Agronomic Scenarios)
Across the 91 unique (Crop $\times$ District $\times$ Season) groupings in `coc_model_ready.csv`:
- **Tomato in Badulla (Maha)**: $N=11$, range $4,115.0\text{--}8,798.0\text{ kg/ac}$, median **$7,388.0\text{ kg/ac}$**.
- **Tomato in Badulla (Yala)**: $N=6$, range $5,963.0\text{--}10,155.0\text{ kg/ac}$, median **$7,489.0\text{ kg/ac}$**.
- **Tomato in Kandy (Maha)**: $N=8$, range $5,500.0\text{--}8,818.0\text{ kg/ac}$, median **$7,284.5\text{ kg/ac}$**.
- **Carrot in Nuwara Eliya (Maha)**: $N=8$, range $2,851.5\text{--}6,831.0\text{ kg/ac}$, median **$5,451.0\text{ kg/ac}$**.
- **Carrot in Nuwara Eliya (Yala)**: $N=8$, range $4,758.0\text{--}7,300.0\text{ kg/ac}$, median **$5,491.0\text{ kg/ac}$**.
- **Green Chilli in Anuradhapura (Maha)**: $N=10$, range $944.0\text{--}8,086.0\text{ kg/ac}$, median **$4,736.0\text{ kg/ac}$**.
- **Green Chilli in Anuradhapura (Yala)**: $N=6$, range $2,126.0\text{--}5,836.0\text{ kg/ac}$, median **$4,116.5\text{ kg/ac}$**.
- **Potato in Nuwara Eliya (Maha)**: $N=13$, range $4,411.0\text{--}7,265.0\text{ kg/ac}$, median **$6,145.0\text{ kg/ac}$**.
- **Potato in Badulla (Yala)**: $N=10$, range $3,300.0\text{--}6,110.0\text{ kg/ac}$, median **$5,301.0\text{ kg/ac}$**.
- **Paddy in Kurunegala (Maha)**: $N=14$, range $623.0\text{--}2,243.0\text{ kg/ac}$, median **$1,625.5\text{ kg/ac}$**.
- **Paddy in Polonnaruwa (Maha)**: $N=14$, range $1,595.0\text{--}2,642.0\text{ kg/ac}$, median **$2,165.5\text{ kg/ac}$**.

*(Complete 91-group table persisted in `scratch/yield_by_crop_district_season.csv`).*

---

## 3. Farm-Gate Price Series & Retail-to-Farm-Gate Transmission

### 3.1 Historical Farm-Gate Prices Received by Farmers
In `coc_model_ready.csv` and `coc_master_v2.csv`, an empirical **`Price_of_Produce`** column records the actual farm-gate price ($Rs/kg$) realized by surveyed farmers:
- **Completeness:** **638 non-null observations** out of 641 rows (99.5% complete).
- **Historical Medians (2014–2025):**
  - Tomato: Rs 79.0/kg (min: 44.0, max: 256.0)
  - Carrot: Rs 108.0/kg (min: 69.0, max: 254.1)
  - Brinjal: Rs 89.7/kg (min: 20.0, max: 294.0)
  - Capsicum: Rs 186.0/kg (min: 129.0, max: 628.0)
  - Green Chilli: Rs 220.5/kg (min: 101.0, max: 700.0)
  - Cabbage: Rs 55.0/kg (min: 11.0, max: 190.0)
  - Potato: Rs 112.0/kg (min: 77.0, max: 269.0)
  - Big Onion: Rs 110.0/kg (min: 57.6, max: 237.0)
  - Paddy: Rs 51.0/kg (min: 28.0, max: 260.0)
  - Black Gram: Rs 216.5/kg (min: 118.0, max: 945.0)

### 3.2 Retail-to-Farm-Gate Ratio (`farm_share_of_retail_pct`)
In [`profit_engine/joined_cost_price.csv`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/joined_cost_price.csv), an empirical join ($N=99$ pilot rows) between farm-gate prices and CBSL retail prices established the following transmission ratios:

| Crop | Mapped Retail Commodity | Median Farm-Gate (Rs/kg) | Median Retail Price (Rs/kg) | Farm Share of Retail (`farm_share_pct`) | Margin Deduction from Retail |
|:---|:---|:---:|:---:|:---:|:---|
| **Bitter Gourd** | `Bitter Guard` | 130.5 | 211.60 | **61.35%** | Wholesale & retailer take 38.65% |
| **Pole Bean** | `Beans Green` | 219.0 | 341.37 | **51.73%** | Wholesale & retailer take 48.27% |
| **Capsicum** | `Cap Chillies` | 311.0 | 652.22 | **50.29%** | Wholesale & retailer take 49.71% |
| **Carrot** | `Carrot` | 128.0 | 367.19 | **48.84%** | Wholesale & retailer take 51.16% |
| **Brinjal** | `Brinjal` | 151.0 | 353.86 | **48.57%** | Wholesale & retailer take 51.43% |
| **Green Chilli** | `Green Chillies` | 229.0 | 522.25 | **41.90%** | Wholesale & retailer take 58.10% |
| **Tomato** | `Tomatoe No1.` | 90.3 | 235.96 | **41.65%** | Wholesale & retailer take 58.35% |
| **Pumpkin** | `Red Pumpkin` | 37.0 | 212.79 | **26.60%** | Wholesale & retailer take 73.40% |
| **Cabbage** | `Cabbagge Seed` | 67.0 | 286.26 | **26.42%** | Wholesale & retailer take 73.58% |

> [!CAUTION]
> **Revenue Labeling Rule:**  
> When expected revenue is computed as $\text{Yield} \times \text{Price}$, multiplying yield by the raw retail price produces **gross consumer retail value**, NOT farm income. If retail price is used directly, it **must be explicitly labeled as `retail-price-based`**. If adjusted by `farm_share_of_retail_pct`, it is labeled as `farm-gate-adjusted`.

---

## 4. Price Model Staleness Audit

### 4.1 Chronological Coordinates
- **Local System Execution Date:** **2026-10-21**
- **Price Model Training Anchor:** Week 464 (dated **2026-08-25**)
- **Elapsed Time Since Model Origin:**
  $$\Delta t = 2026\text{-}10\text{-}21 - 2026\text{-}08\text{-}25 = 57 \text{ calendar days} = \mathbf{8.14 \text{ weeks}}$$

### 4.2 Status of the 4 Multi-Horizon Targets Relative to Today

| Horizon ($h$) | Target Week Index | Target Calendar Date | Status Relative to Today (2026-10-21) | Elapsed / Forward Offset | Classification |
|:---:|:---:|:---:|:---:|:---:|:---|
| **$h = 1$ week** | Week 465 | 2026-09-01 | **IN THE PAST** | 7.1 weeks ago | `stale_price` (Historical observation window) |
| **$h = 4$ weeks** | Week 468 | 2026-09-22 | **IN THE PAST** | 4.1 weeks ago | `stale_price` (Historical observation window) |
| **$h = 8$ weeks** | Week 472 | 2026-10-20 | **IN THE PAST** | Expired yesterday (1 day ago) | `stale_price` (Expired boundary) |
| **$h = 12$ weeks**| Week 476 | 2026-11-17 | **ACTIVE FUTURE** | **3.9 weeks in the future** | `active_forecast` (Only remaining valid forward forecast) |

### 4.3 Policy for the Optimizer
1. The price model origin is **8 weeks old**.
2. Forecasts for $h=1, 4, 8$ must be tagged with the flag:
   `"stale_price": true`
3. Forecasts for $h=12$ are currently forward-looking and tagged:
   `"stale_price": false`
4. If a scenario requires evaluation beyond $h=12$ (e.g., cultivation cycle extending $>3$ months), the price must be derived from the **4-year historical seasonal average** and strictly classified as:
   `"price_source_type": "historical_seasonal_average"`  
   *(Never present this as an ML model forecast).*
