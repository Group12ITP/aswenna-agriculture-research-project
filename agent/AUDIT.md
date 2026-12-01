# Comprehensive System Audit: Aswenna Agricultural Decision Support Platform

**Document:** `/agent/AUDIT.md`  
**Date:** October 2026  
**Auditor:** Antigravity AI  
**Scope:** Read-only architectural, data, and model audit covering Cost of Cultivation (COC) Predictor, Vegetable Price Forecaster, Department of Agriculture (DOA) Crop Calendars, and Harvest Logistics Module.

---

## 1. Executive Summary

"Aswenna" (අස්වැන්න) is an agricultural decision support system designed to assist Sri Lankan smallholder farmers with economic planning, input optimization, harvest marketing, and risk mitigation. This audit inspects all four operational modules across the repository:

1. **Cultivation Cost Prediction Model (`COC folder`)**: An ExtraTrees regression model trained on 12 years (2014–2025) of Socio Economics and Planning Centre (SEPC) Department of Agriculture (DOA) field surveys, predicting per-acre expenditure with calibrated log-space prediction intervals and local SHAP feature drivers.
2. **Vegetable Market Price Forecasting Model (`Price folder/veg_price_forecasting`)**: A multi-horizon time-series forecasting pipeline predicting weekly national retail vegetable prices (2017–2026) across 32 commodities with split-conformal prediction intervals.
3. **DOA / AFACI Crop Calendars (`src/data/calendars/`)**: 26 structured JSON calendars across 13 crops defining agro-ecological zones, seasonal planting windows, recommended varieties, operational sequences, and fertilizer schedules.
4. **Logistics & Economic Centres Module (`profit_engine/`)**: A fleet and route calculation engine that computes round-trip transport deductions from agrarian districts to 14 Dedicated Economic Centres based on payload capacity, fuel economy, pump tariffs, and market gate fees.

---

## 2. Cultivation Cost Model Audit

### 2.1 File & Artifact Locations
- **Trained Model Artifact:**  
  `COC folder/models/best_model_pipeline.pkl` (657,687 bytes)  
  *(Root fallback copy: `COC folder/best_model_pipeline.pkl`)*
- **Model Pipeline Architecture:**  
  `sklearn.compose.TransformedTargetRegressor`  
  - Target transformation: $y_{\text{trans}} = \log(1 + y)$ (`np.log1p`), inverse $y = \exp(y_{\text{trans}}) - 1$ (`np.expm1`)
  - Internal Pipeline steps:
    1. `prep`: `Pipeline` containing `CropLagImputer` and `ColumnTransformer`:
       - `target_enc`: `TargetEncoder(cv=KFold(5, shuffle=True, random_state=42), target_type='continuous')` on `['Crop', 'District']`
       - `ohe`: `OneHotEncoder(handle_unknown='ignore', sparse_output=False)` on `['Season', 'Irrigation_Type']`
       - `time_scaler`: `StandardScaler()` on `['Year_Start', 'USD_LKR_Rate']`
       - `lag_scaler`: `StandardScaler()` on `['Prev_Season_Total_Cost_Incl_Imputed', 'PrevSeason_Was_Missing']`
    2. `regressor`: `ExtraTreesRegressor(max_depth=8, n_jobs=-1, random_state=42)`  
  - **Version String:** `extratrees_champion_v2`  
  - **Cross-Validation Performance:** Leave-One-Season-Out (LOSO) CV across 11 calendar years: **MAE = Rs 22,822.02**, $R^2 = 0.9329$.  
  *(Note on documentation discrepancy: Earlier documentation in `COC folder/README.md` referenced a Gradient Boosting champion model with MAE Rs 50,566.2. The model artifact actually serialized and active on disk is the tuned ExtraTrees champion).*

### 2.2 Training Data & Scope
- **Clean Training Dataset:** `COC folder/data/processed/coc_model_ready.csv` (641 rows, 23 crops, 25 districts).
- **Historical Range:** Cultivation start years **2014 to 2025** (12 agricultural years covering both Maha and Yala seasons).
- **Macroeconomic Range:** Annual average CBSL USD/LKR exchange rate from **130.54** (2014) to **326.63** (2023 peak crisis). Training mean: **217.03 LKR/USD**.

### 2.3 Input Features (Names, Types, Allowed Values)
The model consumes strictly **7 leak-free planning-time predictors**:

| Feature Name | Data Type | Permitted / Observed Values | Notes & Handling |
|:---|:---:|:---|:---|
| `Crop` | Categorical (`str`) | 23 supported crops: `Big Onion`, `Bitter Gourd`, `Black Gram`, `Brinjal`, `Cabbage`, `Capsicum`, `Carrot`, `Cowpea`, `Gingelly`, `Green Chilli`, `Green Gram`, `Groundnut`, `Kurakkan`, `Maize`, `Manioc`, `Paddy`, `Pole Bean`, `Potato`, `Pumpkin`, `Red Onion`, `Soybean`, `Sweet Potato`, `Tomato`. *(Beetroot excluded due to single historical row).* | Target-encoded with K-Fold out-of-fold continuous encoding. |
| `District` | Categorical (`str`) | 25 administrative districts & agrarian project systems: `Ampara`, `Ampara (East)`, `Ampara (West)`, `Anuradhapura`, `Badulla`, `Batticaloa`, `Gampaha`, `Hambantota`, `Jaffna`, `Kalutara`, `Kandy`, `Kurunegala`, `Mahaweli System B`, `Mahaweli System C`, `Mahaweli System H`, `Mannar`, `Matale`, `Monaragala`, `Nuwara Eliya`, `Polonnaruwa`, `Puttalam`, `Trincomalee`, `Udawalawa`, `Vavuniya`, `Whole Island`. *(Colombo allowed via API fallback).* | Target-encoded. Note: empirical combinations are sparse (most crops are surveyed in only 1–4 specific districts). |
| `Season` | Categorical (`str`) | `Maha`, `Yala` | One-hot encoded. |
| `Irrigation_Type` | Categorical (`str`) | `Irrigated`, `Rainfed`, `Unspecified` | One-hot encoded. |
| `Year_Start` | Numeric (`int`) | Training range: `2014` to `2025`. API allows projection up to `2030`. Baseline reference: `2025`. | Standard scaled. |
| `USD_LKR_Rate` | Numeric (`float`) | Training range: `130.54` to `326.63`. Baseline reference: `300.73` (2025) / `310.0`. Validated bounds: `50.0` to `1000.0`. | Standard scaled. If input deviates $>30\%$ from training mean, model tags `low_confidence = True`. |
| `Prev_Season_Total_Cost_Incl_Imputed` | Numeric (`float` or `NaN`) | Historical prior season cost in LKR/acre ($0$ to $1,011,074$ LKR). Null / `NaN` permitted for new crops. | Imputed by `CropLagImputer` using crop-district historical medians; creates binary `PrevSeason_Was_Missing` indicator. |

### 2.4 Output Specifications
- **Target Unit:** Total economic cost of cultivation in **LKR per acre** (`Total_Cost_Incl_Imputed`), which includes direct cash outflows (hired labor, fuel, machinery rental, seeds, chemicals) plus imputed non-cash expenditures (farmer family labor, owned land rental value, interest on operating capital).
- **Point Estimate:** Single continuous positive float in LKR/acre.
- **Prediction Intervals:** Calibrated multiplicative prediction intervals constructed symmetrically in log-space:
  $$\text{log\_low} = \log(1 + \hat{y}) - z \cdot \sigma_{\log}, \quad \text{log\_high} = \log(1 + \hat{y}) + z \cdot \sigma_{\log}$$
  $$\text{low} = \exp(\text{log\_low}) - 1, \quad \text{high} = \exp(\text{log\_high}) - 1$$
  - Nominal confidence: 80% ($z = 1.2816$).
  - Macroeconomic-stratified standard deviations:
    - Stable era (2014–2020): $\sigma_{\log} = 0.1450$
    - Crisis era (2021–2023): $\sigma_{\log} = 0.2245$
    - Post-crisis era (2024–2025): $\sigma_{\log} = 0.1472$
    - Overall LOSO pooled: $\sigma_{\log} = 0.1707$
- **Cost Components:** The regression model outputs only total cost per acre. Sub-components are derived from pre-calculated empirical expense ratios from the DOA survey dataset:
  - **Macro Components:** Labour (~34% to 75%), Materials (~8% to 62%), Machinery (~3% to 34%).
  - **Cash Outflow vs Imputed:** Direct cash costs (`Total_Cost_Excl_Imputed`) represent 40% to 92% of economic cost depending on crop labor intensity.
- **Explainability:** Local SHAP feature attribution via `shap.TreeExplainer` providing top-3 driving features, contribution percentages, and direction (+ / -).

---

## 3. Vegetable Price Forecasting Model Audit

### 3.1 File & Artifact Locations
- **Module Directory:** `Price folder/veg_price_forecasting/`
- **Frozen Models (`models/frozen/`):**
  - Horizon $h=1$ week: `selected_h1_lasso.joblib` (Lasso Regressor)
  - Horizon $h=4$ weeks: `selected_h4_auto_arima.joblib` (AutoARIMA Forecaster suite)
  - Horizon $h=8$ weeks: `selected_h8_catboost.joblib` (CatBoost Regressor)
  - Horizon $h=12$ weeks: `selected_h12_transformer.joblib` (Self-Attention Transformer Forecaster)
- **Precomputed Inference Cache:**  
  `Price folder/veg_price_forecasting/backend/cache/precomputed_forecasts.json` (128 precomputed forecasts covering all 32 commodities across all 4 horizons at origin week 464).
- **Inference Service Engine:**  
  `Price folder/veg_price_forecasting/backend/inference.py` (`ForecasterService`)

### 3.2 Training Data & Temporal Structure
- **Raw Price Bulletins:** Central Bank of Sri Lanka (CBSL) & Hector Kobbekaduwa Agrarian Research and Training Institute (HARTI) weekly retail price bulletins.
- **Primary Master Datasets:**
  - `Price folder/etl/_output/master_prices_long.csv` (56,608 rows across 124 raw items).
  - `Price folder/veg_price_forecasting/data/raw/vegetables_long.csv` (14,848 clean weekly observations).
  - `Price folder/veg_price_forecasting/data/raw/vegetables_wide.csv` (464 rows $\times$ 32 commodities).
- **Time Range:** **2017-01-04 to 2026-08-25** (464 weekly observations, ~9.6 calendar years).
- **Reporting Calendar Granularity:** Strictly **48 reporting weeks per calendar year** (4 reporting weeks per month $\times$ 12 months). The annual seasonal lag is strictly **lag 48** (not 52 calendar weeks).
- **Origin Week for Serving:** Week 464 (dated **2026-08-25**).

### 3.3 Forecast Horizon & Commodities Covered
- **Supported Horizons:** Strictly multi-step horizons $h \in \{1, 4, 8, 12\}$ weeks ahead (approx. 1 week, 1 month, 2 months, and 3 months).
- **Commodities Covered (32 fresh vegetable varieties across 3 categories):**
  1. **Leafy Vegetables (8 commodities, unit = Bunch or 500g):**  
     `Gotukola` (Bunch), `Kankun` (Bunch), `Kathurumurunga` (Bunch), `Kohila Leaves` (Bunch), `Mukunuwenna` (Bunch), `Nivithi` (500g), `Sarana` (Bunch), `Thampala` (Bunch).
  2. **Lowland Vegetables (15 commodities, unit = 1kg):**  
     `Ash Plantain`, `Ash Pumpkin`, `Bandakka`, `Bitter Gourd` *(bulletin: `Bitter Guard`)*, `Brinjal`, `Cap Chillies` *(Capsicum)*, `Cucumber`, `Drumstick`, `Green Chillies`, `Kohila Yams`, `Limes`, `Long Beans`, `Red Pumpkin`, `Snake Gourd`, `Vetakolu`.
  3. **Upcountry Vegetables (9 commodities, unit = 1kg):**  
     `Beans Butter`, `Beans Green` *(Pole Bean)*, `Beet Root`, `Cabbage Seed` *(Cabbage)*, `Carrot`, `KnolKhol`, `Leeks`, `Raddish`, `Tomato No1.`.

### 3.4 Input Features & Output Formats
- **Input Parameters:**
  - `vegetable`: Commodity name string (must match one of the 32 catalog commodities).
  - `horizon`: Integer weeks ahead: strictly `1`, `4`, `8`, or `12`.
  - `model`: Optional selection: `"selected"` (champion model per horizon), `"naive"` (persistence $y_t$), or `"seasonal_mean_4yr"`.
- **Outputs:**
  - `point_forecast`: Expected retail market price in LKR (per kg, or per bunch for leafy).
  - `interval_80`: Scale-aware split-conformal prediction interval $[L_{t+h}, U_{t+h}]$ calibrated on holdout weeks 393–416:
    - Leafy: $q_{80} = 0.0814$ (multiplier $[0.922, 1.085]$, width 16.3%)
    - Lowland: $q_{80} = 0.2696$ (multiplier $[0.764, 1.309]$, width 54.6%)
    - Upcountry: $q_{80} = 0.3769$ (multiplier $[0.686, 1.458]$, width 77.2%)
  - `interval_95`: Returns `null`. Conformal multipliers for 95% were not calibrated in the frozen category manifest.
  - Baselines: Naive persistence forecast and 4-year historical seasonal average for benchmark comparison.
  - Target date & week calculated from origin week 464.
- **District Feature Absence:**  
  > [!IMPORTANT]
  > **The Price Forecasting Model has NO district input feature.**  
  > The underlying data records weekly retail price bulletins aggregated across central Colombo/national urban consumer markets. The model does not produce district-disaggregated price forecasts.

---

## 4. Crop Calendars Audit

### 4.1 File Inventory & JSON Schema
- **Target Schema:** `calendar.schema.json` (Draft-07 validated JSON Schema).
- **Directory:** `src/data/calendars/` (26 validated files) and mirror in `profit_engine/frontend/src/data/calendars/`.
- **Top-Level JSON Structure:**
  - `crop` (`str`): Agronomic crop name.
  - `app_crop` (`str`): Standardized Aswenna application crop name.
  - `zones` (`list[str]`): Allowed values: `"dry"`, `"intermediate"`, `"wet"`.
  - `regions` (`list[str]`): List of agro-ecological regions (e.g., `"Matale DL-1, IM-3"`).
  - `irrigation` (`list[str]`): Allowed values: `"irrigated"`, `"rainfed"`.
  - `source_file` (`str`): Relative path to source DOA/AFACI poster.
  - `source_year` (`int` | `null`): Publication year (mostly 2013).
  - `scenarios` (`list[object]`): Cultivation systems (`main`, `third_season`, `off_season`, etc.).
    - `season_windows`: Planting window `{plant_from: {month, week}, plant_to: {month, week}}`.
    - `varieties`: List of recommended DOA varieties with maturity duration and potential yield ranges.
    - `operations`: Agronomic schedule with operation names, parsed timing, critical flags, and advice.
    - `fertilizer_schedule`: Basal and top dressing recommendations (urea, TSP, MOP).
  - `weather_by_month`: Monthly expected weather states mapped to visual sky shader states.
  - `seed_requirement`: Seed rate per acre.
  - `pests_diseases`: Canonical pests with identification labels and symptoms.
  - `risk_advice`: Agronomic mitigation measures.

### 4.2 Crops Covered vs. Denominator Missing

The platform tracks **23 crops** in its core denominator. Crop calendar coverage is summarized below:

| # | Crop Name | App Crop Key | Dry Zone | Intermediate Zone | Wet Zone | Calendar Files |
|:---:|:---|:---|:---:|:---:|:---:|:---|
| 1 | **Paddy** | Paddy | ✅ | ✅ | ✅ | `paddy/dry-intermediate-irrigated.json`<br>`paddy/dry-intermediate-rainfed.json`<br>`paddy/wet.json`<br>*(plus `paddy/ipm.json` pest supplement)* |
| 2 | **Potato** | Potato | ✅ | ✅ | ✅ | `potato/dry.json`<br>`potato/intermediate.json`<br>`potato/wet.json` |
| 3 | **Green Chilli** | Green Chilli | ✅ | ✅ | ✅ | `chilli/dry.json`<br>`chilli/intermediate.json`<br>`chilli/wet.json` |
| 4 | **Big Onion** | Big Onion | ✅ | ✅ | ❌ | `big-onion/dry-intermediate.json` |
| 5 | **Red Onion** | Red Onion | ✅ | ✅ | ❌ | `red-onion/dry.json`<br>`red-onion/intermediate.json` |
| 6 | **Maize** | Maize | ✅ | ✅ | ❌ | `maize/dry.json`<br>`maize/intermediate.json` |
| 7 | **Kurakkan** | Kurakkan | ✅ | ✅ | ❌ | `finger-millet/dry-intermediate.json` |
| 8 | **Gingelly** | Gingelly | ✅ | ✅ | ❌ | `sesame/dry-intermediate.json` |
| 9 | **Black Gram** | Black Gram | ✅ | ✅ | ❌ | `black-gram/dry.json`<br>`black-gram/intermediate.json` |
| 10 | **Cowpea** | Cowpea | ✅ | ✅ | ❌ | `cowpea/dry.json`<br>`cowpea/intermediate.json` |
| 11 | **Green Gram** | Green Gram | ✅ | ✅ | ❌ | `green-gram/dry.json`<br>`green-gram/intermediate.json` |
| 12 | **Groundnut** | Groundnut | ✅ | ✅ | ❌ | `ground-nut/dry-intermediate.json` |
| 13 | **Soybean** | Soybean | ✅ | ✅ | ❌ | `soya-bean/dry.json`<br>`soya-bean/intermediate.json` |
| 14–23 | **10 Missing Crops** | `Tomato`, `Cabbage`, `Carrot`, `Brinjal`, `Capsicum`, `Bitter Gourd`, `Pumpkin`, `Pole Bean`, `Manioc`, `Sweet Potato` | ❌ | ❌ | ❌ | **No calendar posters exist in Department of Agriculture / AFACI archive.** |

### 4.3 Strict Zone Fallback Policy
Per platform architecture:
> **`getCalendar` must NEVER fall back across zones.**  
> If a farmer requests a crop calendar for a zone where the Department of Agriculture does not recommend or survey cultivation (e.g., Big Onion in the Wet Zone, or Maize in Nuwara Eliya Wet Zone), the engine **must return an explicit error object (`NO_CALENDAR_FOR_ZONE`)**. It must never substitute a Dry Zone calendar into a Wet Zone request.

---

## 5. Harvest Logistics Module Audit

### 5.1 Architecture & Empirical Tables
- **Module Implementation:** `profit_engine/farmer_advisory_engine.py` (`calculate_logistics_cost`)
- **Fleet Specifications:** `profit_engine/vehicles.csv` (10 vehicle types)
- **Economic Centres:** `profit_engine/economic_centres.csv` (15 trading hubs)
- **Road Distances:** `profit_engine/district_distances.csv` (54 curated district-to-market routes)

### 5.2 Inputs & Parameters
1. `harvest_kg`: Total fresh harvest weight to transport ($kg$).
2. `farm_district`: Origin agrarian district (used to resolve road distance to market).
3. `target_economic_centre`: Destination Dedicated Economic Centre (e.g. Dambulla, Keppetipola, Nuwara Eliya, Thambuttegama, Embilipitiya, Meegoda).
4. `vehicle_id` / `vehicle_name`: Fleet choice specifying payload and fuel efficiency:
   - `dimo_batti`: 600 kg payload, 22.0 km/L avg (Diesel)
   - `dimo_batta_ht2`: 1,000 kg payload, 17.0 km/L avg (Diesel) — *Standard Agricultural Workhorse*
   - `tata_ace_gold`: 1,000 kg payload, 17.0 km/L avg (Diesel)
   - `suzuki_carry`: 650 kg payload, 17.5 km/L avg (Petrol)
   - `mahindra_bolero`: 1,750 kg payload, 11.5 km/L avg (Diesel)
   - `bajaj_re_petrol`: 300 kg payload, 27.5 km/L avg (Petrol 3-Wheeler)
   - `bajaj_re_diesel`: 350 kg payload, 27.5 km/L avg (Diesel 3-Wheeler)
   - `bajaj_ct100`: 50 kg payload, 72.5 km/L avg (Motorbike)
   - `shared_lorry`: 8,000 kg payload, 5.0 km/L avg (Commercial Freight)
5. `diesel_price_lkr` / `petrol_price_lkr`: Current fuel pump tariffs (Default: Diesel Rs 315.0/L, Petrol Rs 360.0/L).
6. Fixed operational tariffs:
   - Vehicle maintenance/wear deduction: **Rs 8.0 per km traveled**.
   - Market gate entry & terminal unloading fee: **Rs 600.0 per round trip**.

### 5.3 Mathematical Formulation & Outputs
$$\text{trips} = \max\left(1, \left\lceil \frac{\text{harvest\_kg}}{\text{payload\_kg}} \right\rceil\right)$$
$$\text{round\_trip\_km} = 2.0 \times \text{one\_way\_distance\_km}$$
$$\text{total\_distance\_km} = \text{trips} \times \text{round\_trip\_km}$$
$$\text{fuel\_litres} = \frac{\text{total\_distance\_km}}{\text{km\_per\_l}}$$
$$\text{fuel\_cost} = \text{fuel\_litres} \times \text{fuel\_price}$$
$$\text{wear\_cost} = \text{total\_distance\_km} \times 8.0 \text{ LKR/km}$$
$$\text{gate\_fees} = \text{trips} \times 600.0 \text{ LKR/trip}$$
$$\text{total\_logistics\_cost} = \text{fuel\_cost} + \text{wear\_cost} + \text{gate\_fees}$$
$$\text{logistics\_cost\_per\_kg} = \frac{\text{total\_logistics\_cost}}{\text{harvest\_kg}}$$

Outputs provide complete structured monetary breakdowns (total LKR, LKR/kg, liters consumed, trip count, distance).

---

## 6. Farmer Levers & Model Sensitivity Audit

The table below audits every operational "lever" a farmer could adjust, showing whether each model responds, how it responds, and what recommendations are **unsupportable** from the empirical data.

| Farmer Lever | Cost Model Responds? | Price Model Responds? | Crop Calendar Responds? | Logistics Responds? | Supportable Recommendations | NOT Supportable from Data (Hallucination Risks) |
|:---|:---:|:---:|:---:|:---:|:---|:---|
| **Crop Choice** | ✅ **Yes** (23 classes) | ✅ **Yes** (32 vegetable varieties) | ✅ **Yes** (13 crops) | ✅ **Yes** (via yield payload) | Recommending crops with higher historical profit margins, lower cash barrier, or better price momentum. | Recommending crops with no market series (e.g. Black Gram, Kurakkan) based on price forecasts, or recommending vegetables (e.g. Tomato) based on crop calendar posters. |
| **District / Farm Location** | ✅ **Yes** (25 districts) | ❌ **No** (National retail series only) | ✅ **Yes** (via Agro-ecological Zone) | ✅ **Yes** (Driving distance to terminal) | Selecting crops suitable for the district's agro-climate; computing local logistics cost to nearest Economic Centre. | **Advising a farmer to change district to get a higher crop price.** The price model has NO district feature; retail prices are national benchmarks. |
| **Cultivation Season** *(Maha vs. Yala)* | ✅ **Yes** (One-hot encoded) | ✅ **Yes** (Cyclical 48-week lags) | ✅ **Yes** (Distinct Maha & Yala schedules) | ❌ **No** | Comparing Maha vs Yala economic cost structures and planting dates. | Recommending fine-grained within-season cost optimizations from the cost model alone. |
| **Planting Month / Week** | ❌ **No** (Season macro only) | ✅ **Yes** (Weekly forecast step) | ✅ **Yes** (Exact month & week windows) | ❌ **No** | Timing planting to align with high-price historical harvest windows using calendar windows + price forecasts. | **Claiming that planting in week 3 instead of week 1 will lower cultivation cost.** The cost model does not accept month or week inputs. |
| **Land Area / Acreage** | ⚠️ **Post-hoc Scale Only** | ❌ **No** (Price/kg is invariant) | ❌ **No** | ✅ **Yes** (Determines trips & payload) | Scaling total budget, calculating bulk vehicle requirements (e.g. moving from 3-wheeler to DIMO Batta as harvest exceeds 1 ton). | Claiming that acreage directly alters the ML per-acre planning cost (the base ML model predicts cost/acre invariant of area). |
| **Irrigation / Water Regime** | ✅ **Yes** (Irrigated vs Rainfed) | ❌ **No** | ✅ **Yes** (Paddy calendar Irrigated vs Rainfed) | ❌ **No** | Quantifying cost differences between irrigated and rainfed systems for Paddy, Chilli, etc. | Claiming rainfed crops yield different price premiums in the price forecaster. |
| **Crop Variety** | ❌ **No** | ⚠️ **Partial** (e.g. Tomato No1 vs others) | ✅ **Yes** (Specific DOA varieties) | ❌ **No** | Advising farmers on high-yielding DOA verified seeds, maturity duration, and pest tolerance from calendar data. | Predicting variety-specific cost differences from the cost model (variety is not an input feature). |
| **Fertilizer / Agrochem Rate** | ❌ **No** (Leak-free guard) | ❌ **No** | ✅ **Yes** (DOA N-P-K recommendation) | ❌ **No** | Providing standard DOA fertilizer dosages per growth stage. | **Recommending "Cut fertilizer by 20% to save Rs X without yield loss."** Target leakage prevention purposely excluded input rates from planning predictors. |
| **Market Destination** | ❌ **No** | ❌ **No** | ❌ **No** | ✅ **Yes** (Direct distance & gate fees) | Comparing Farm-Gate collector offer vs transporting to local hub vs national terminal (Dambulla). | Claiming that Dambulla offers a different predicted price than Meegoda from the price model alone. |
| **Transport Vehicle** | ❌ **No** | ❌ **No** | ❌ **No** | ✅ **Yes** (Payload & fuel consumption) | Recommending optimal vehicle based on batch harvest weight (e.g. avoiding empty runs in large trucks). | Claiming vehicle type changes market prices or field costs. |

---

## 7. Gaps, Inconsistencies & Cross-Module Mismatches

### 7.1 Crop Name Mismatches Across Modules

| Agronomic Concept | Cost Model (COC) | Price Forecaster | Crop Calendar | Recommended Canonical Name |
|:---|:---|:---|:---|:---|
| **Tomato** | `Tomato` | `Tomatoe No1.` / `Tomato No1.` | *Missing* | `Tomato` |
| **Green Chilli** | `Green Chilli` | `Green Chillies` | `Chilli` | `Green Chilli` |
| **Capsicum** | `Capsicum` | `Cap Chillies` | *Missing* | `Capsicum` |
| **Bitter Gourd** | `Bitter Gourd` | `Bitter Guard` | *Missing* | `Bitter Gourd` |
| **Pumpkin** | `Pumpkin` | `Red Pumpkin` | *Missing* | `Pumpkin` |
| **Cabbage** | `Cabbage` | `Cabbagge Seed` / `Cabbage Seed` | *Missing* | `Cabbage` |
| **Beetroot** | `Beetroot` *(master only)* | `Beet Root` | *Missing* | `Beetroot` |
| **Pole Bean** | `Pole Bean` | `Beans Green` | *Missing* | `Pole Bean` |
| **Potato** | `Potato` | `Potatoes Nuwara Eliya` / `Local Potatoes` | `Potato` | `Potato` |
| **Finger Millet** | `Kurakkan` | *No Price Series* | `Finger Millet` | `Kurakkan` |
| **Sesame** | `Gingelly` | *No Price Series* | `Sesame` | `Gingelly` |
| **Groundnut** | `Groundnut` | *No Price Series* | `Ground Nut` | `Groundnut` |
| **Soybean** | `Soybean` | *No Price Series* | `Soya Bean` | `Soybean` |
| **Paddy / Rice** | `Paddy` (unhusked) | Milled table rice (14 varieties) | `Paddy` | `Paddy` |

### 7.2 Structural Mismatches & Missing Data
1. **The Paddy-to-Rice Conversion Mismatch:**  
   The cost model estimates unhusked farm-gate paddy ($Rs/\text{acre}$). The price bulletins track milled polished table rice ($1\text{ kg paddy} \approx 0.68\text{ kg milled rice}$). Without milling recovery and processing deductions, joining them directly is mathematically invalid.
2. **Missing Price Series for 8 Field Crops:**  
   `Black Gram`, `Maize`, `Gingelly`, `Manioc`, `Soybean`, `Sweet Potato`, `Groundnut`, and `Kurakkan` have no weekly price series in the retail bulletin dataset. Any tool requesting price forecasts for these must return a clean error, not a hallucinated estimate.
3. **Missing Calendars for 10 Commercial Vegetables:**  
   DOA / AFACI calendar posters were created for grains, pulses, and selected roots. No posters exist for `Tomato`, `Cabbage`, `Carrot`, `Brinjal`, `Capsicum`, `Bitter Gourd`, `Pumpkin`, `Pole Bean`, `Manioc`, and `Sweet Potato`.
4. **Unit Inconsistencies:**  
   - Cost Model: Per-acre economic cost (LKR/acre).
   - Price Model: Per-kg price for most vegetables, but **per bunch** for leafy greens (`Gotukola`, `Kankun`, `Mukunuwenna`, etc.) and **per 500g** for `Nivithi`.
   - Logistics: Per-kg transport cost and total LKR per trip.
5. **District Naming Variations:**  
   - Spaced vs unspaced: `Nuwara Eliya` vs `Nuwaraeliya`.
   - Vowel transliterations: `Monaragala` vs `Moneragala`, `Ratnapura` vs `Rathnapura`, `Hambantota` vs `Hambanthota`.
   - Agronomic project regions in COC dataset (`Mahaweli System H`, `Mahaweli System B`, `Ampara (East)`) which do not correspond 1:1 with the 25 standard administrative districts.

---

## 8. Requirements for the Tool Layer

To ensure mathematical integrity and avoid AI hallucinations, the tool layer (`/agent/tools/`) must enforce:
1. **Zero Guessing Policy:** If an input combination (e.g. Potato in Hambantota, or Big Onion in the Wet Zone) has no historical data, return an explicit error object (`UNSUPPORTED_COMBINATION` or `NO_CALENDAR_FOR_ZONE`).
2. **Strict Name Normalization:** Bidirectional mapping supporting English, Sinhala (Unicode), and common transliteration variants before dispatching to internal models.
3. **Structured Pydantic Models:** Typed inputs and outputs featuring point estimates, confidence intervals, explicit units (`LKR`, `acres`, `kg`), and a `source` field referencing the underlying model/dataset.
4. **Exportable LLM Tool Schemas:** Standard JSON schemas for tool calling.
