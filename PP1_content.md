# Progress Presentation 01 (PP1) — Slide Content
**Project Title:** Aswenna (අස්වැන්න): Intelligent Agricultural Decision Support System for Smallholder Farmers in Sri Lanka  
**Project Code:** KND_CDAP_SE_03 | **Module Code:** IT4010 (SLIIT Research Project)  
**Target Duration:** 2 Minutes | **Slide Focus:** Slides 1–2 (Context), Slides 3–5 (Individual Component), Slide 6 (Conclusion)  

---

## A. My individual component (main focus, Slides 3, 4 and 5)

### 1. Component Title and Specialization
*Documented Component Titles in Codebase:*
- **Title Option 1 (Recommended):** Predictive Cultivation Cost & Harvest Profit Advisory Engine [`README.md:L1-L2`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L1-L2), [`profit_engine/farmer_advisory_engine.py:L1-L5`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/farmer_advisory_engine.py#L1-L5)
- **Title Option 2:** SO1: Predictive Cost Estimator & Agricultural Production Decision Support System [`COC folder/DATA_DICTIONARY.md:L6`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/DATA_DICTIONARY.md#L6), [`COC folder/prediction_api.py:L3`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/prediction_api.py#L3)
- **Title Option 3:** Aswenna Unified Cultivation Cost, Harvest Price Forecasting, and Profit Optimization Engine [`README.md:L1-L2`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L1-L2)
- **Research Specialization:** Pre-planting agricultural cost modeling, time-series price forecasting, and post-harvest market routing [`README.md:L23-L31`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L23-L31)

### 2. The Sub-Problem It Solves
- Solves smallholders' planting-time blindness: unknown production costs, volatile harvest prices, and middleman exploitation [`README.md:L11-L16`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L11-L16).
- Eliminates 3–4 month pre-harvest household cash-flow drought through structured border-crop liquidity [`README.md:L89-L93`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L89-L93).

### 3. How the Solution Addresses It: Step-by-Step Pipeline
*(Turn into an architecture pipeline diagram on Slide 3)*

```
[Raw Data Sources] ──> [Forensic Preprocessing] ──> [Core Machine Learning] ──> [Decision Engine] ──> [FastAPI & Web UI]
```

- **Step 1: Multi-Source Data Ingestion**
  - Ingests 12 years (2014–2025) of DOA Socio-Economics & Planning Centre survey records [`COC folder/README.md:L9`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L9).
  - Ingests 9.6 years (2017–2026, 464 weeks) of weekly CBSL/HARTI retail prices [`Price folder/veg_price_forecasting/README.md:L86-L90`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/README.md#L86-L90).
  - Ingests CBSL annual LKR/USD exchange rates (130.54 to 326.63 LKR/USD) [`COC folder/README.md:L66-L67`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L66-L67).
  - Ingests 26 Department of Agriculture (DOA) / AFACI crop calendar posters [`INVENTORY.md:L9-L37`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/INVENTORY.md#L9-L37).

- **Step 2: Forensic Preprocessing & Leak-Free Feature Engineering**
  - Purges 16 cross-season duplicate reprint survey rows across 19 clusters [`COC folder/README.md:L104-L110`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L104-L110).
  - Filters to 641 robust records across 23 crops and 25 districts [`COC folder/README.md:L118-L119`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L118-L119).
  - Enforces 7 leak-free planning predictors: District, Crop, Season, Irrigation, Year_Start, Exchange_Rate, Prev_Season_Cost [`COC folder/README.md:L120-L127`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L120-L127).
  - Structures prices using 48-week annual agricultural calendar lags [`Price folder/veg_price_forecasting/README.md:L83-L85`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/README.md#L83-L85).

- **Step 3: Machine Learning Models & Statistical Formulations**
  - **Cost Regressor:** ExtraTrees Regressor predicts log-cost: $C_{\text{base}} = \exp(\hat{y}_{\log}) - 1$ [`README.md:L54-L56`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L54-L56).
  - **Uncertainty Bounds:** Multiplicative log-space prediction intervals: $\exp(\log(1+\hat{y}) \pm z \cdot \sigma_{\log}) - 1$ [`COC folder/README.md:L174-L182`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L174-L182).
  - **Local Explainability:** TreeSHAP deconstructs predictions into 7 canonical domain drivers [`COC folder/README.md:L201-L219`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L201-L219).
  - **Price Forecasters:** Multi-horizon models: Lasso ($h=1$), AutoARIMA ($h=4$), CatBoost ($h=8$), Transformer ($h=12$) [`README.md:L77-L81`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L77-L81).
  - **Dual-Tier Econometric Scaling:** $\text{Cost/ac}(Y, A) = C_{\text{base}} \times [0.70 + 0.30(Y / Y_{\text{bench}})^{0.85}] \times A^{-0.06}$ [`README.md:L58-L72`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L58-L72).
  - **Logistics Deduction Engine:** Calculates round trips, fuel, maintenance (Rs 8/km), and gate fees (Rs 600/trip) [`profit_engine/farmer_advisory_engine.py:L91-L150`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/farmer_advisory_engine.py#L91-L150).
  - **Border Crop Liquidity:** Gotukola/Mukunuwenna cash flow: 35 bunches/perch, 4 harvest cycles [`README.md:L95-L103`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L95-L103).

- **Step 4: Output Synthesis**
  - Generates Economic Cost vs Cash Outlay breakdown [`README.md:L77-L83`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L77-L83).
  - Outputs Channel A (Farm-Gate) vs Channel B (Wholesale Economic Centre) margin shootout [`README.md:L117-L157`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L117-L157).
  - Computes Break-Even Logistics Threshold / Max Allowable Freight (LKR/kg) [`README.md:L170-L175`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L170-L175).
  - Ranks alternative crops deterministically via historical reference margins [`agent/optimizer/CHANGELOG.md:L10-L29`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/agent/optimizer/CHANGELOG.md#L10-L29).

- **Step 5: Interactive Interface & Delivery**
  - FastAPI REST microservice exposing `/api/cost/predict`, `/api/price/forecast`, `/api/advisory-predict` [`README.md:L272-L281`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L272-L281).
  - React + Vite + Three.js web dashboard with interactive 3D fleet viewers and 11-stage Farm Journey [`profit_engine/frontend/src/App.jsx:L12-L20`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/frontend/src/App.jsx#L12-L20).
  - Offline bilingual LLM assistant with regex NumberGuard safety filter [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L288-L309`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L288-L309).

### 4. Prototype Status: What Runs Today, Screens, Endpoints, How to Run It
*Operational Prototype Features (Labeled):*
- [IMPLEMENTED] Standalone Cultivation Cost Estimator with TreeSHAP visual explainability [`profit_engine/frontend/src/pages/CostEstimatorPage.jsx:L1-L25`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/frontend/src/pages/CostEstimatorPage.jsx#L1-L25).
- [IMPLEMENTED] Vegetable Market Price Forecaster (32 commodities, 4 horizons, conformal fan charts) [`profit_engine/frontend/src/pages/PriceForecastPage.jsx:L1-L25`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/frontend/src/pages/PriceForecastPage.jsx#L1-L25).
- [IMPLEMENTED] Combined Farmer Profit Calculator (Dual-channel shootout, yield/acreage scaling, border crops) [`profit_engine/frontend/src/pages/ProfitCalculatorPage.jsx:L1-L25`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/frontend/src/pages/ProfitCalculatorPage.jsx#L1-L25).
- [IMPLEMENTED] 3D Transport Fleet Orbit Inspector (10 vehicles via Sketchfab WebGL & 2.5D blueprints) [`README.md:L252-L268`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L252-L268).
- [IMPLEMENTED] Interactive Crop Calendar Digitalization (26 posters, 13 crops, NPK & IPM guides) [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L218-L236`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L218-L236).
- [IMPLEMENTED] 11-Stage Interactive 3D Farm Journey (`JourneyPage.jsx` with Three.js soil morphing & particles) [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L239-L265`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L239-L265).
- [IMPLEMENTED] Deterministic Cropping Optimizer (Monte Carlo $N=5,000$ uncertainty simulation) [`agent/optimizer/README.md:L1-L24`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/agent/optimizer/README.md#L1-L24).
- [IMPLEMENTED] Bilingual LLM Conversational Assistant (Offline Ollama `llama3.1:8b` + NumberGuard filter) [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L288-L309`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L288-L309).
- [PARTIAL] Background cinematic video loopers (fallback images currently active) [`ASSETS_NEEDED.md:L9-L20`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/ASSETS_NEEDED.md#L9-L20).
- [PARTIAL] Teammate integration shell views (`/simulation` for SO2, `/expenses` for SO3 pre-configured) [`COC folder/frontend/README_FRONTEND.md:L104-L105`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/frontend/README_FRONTEND.md#L104-L105).
- [PLANNED] Real-time live wholesale price scraping from Dambulla and Keppetipola market gates [`profit_engine/join_report.md:L171-L177`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/join_report.md#L171-L177).
- [PLANNED] Third-party return-trip commercial freight ride-sharing broker [`profit_engine/farmer_advisory_engine.py:L19-L21`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/farmer_advisory_engine.py#L19-L21).

*Active REST API Endpoints:*
- `POST /api/cost/predict`: Per-acre cost prediction with intervals & SHAP [`README.md:L276`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L276).
- `GET /api/price/forecast`: 1–12 week wholesale price trajectories for 32 crops [`README.md:L277`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L277).
- `POST /api/advisory-predict`: Unified cost, price, logistics & leafy advisory [`README.md:L278`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L278).
- `GET /health`: Model verification and server uptime monitoring [`README.md:L279`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L279).
- `GET /api/metadata`: Crops, districts, vehicles, and economic centres catalogs [`README.md:L280`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L280).

*Execution Commands:*
- Start Unified Backend: `uvicorn profit_engine.api:app --reload --port 8000` [`README.md:L272-L281`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L272-L281).
- Start Frontend Web Platform: `cd "profit_engine/frontend" && npm run dev` (Port 5173) [`COC folder/README.md:L241-L243`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L241-L243).

### 5. Key Results: Verified Metrics, Dataset Sizes & Model Comparisons

#### A. Cultivation Cost Prediction Engine (LOSO 12-Year Evaluation)
- **Dataset Size:** 641 clean field survey records, 23 crops, 25 districts, 2014–2025 [`COC folder/research_experiments/reports/modelling_report.md:L51`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L51).
- **Validation Method:** 12-Fold Leave-One-Season-Year-Out (LOSO) Cross-Validation [`COC folder/research_experiments/reports/modelling_report.md:L83-L86`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L83-L86).
- **Champion Model:** Tuned ExtraTrees Regressor (`extratrees`) [`COC folder/research_experiments/reports/modelling_report.md:L27-L35`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L27-L35):
  - **LOSO MAE:** **Rs 22,822.02 / acre** (Lowest among all 28 evaluated models) [`COC folder/research_experiments/reports/modelling_report.md:L28`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L28).
  - **LOSO $R^2$ Score:** **0.9329** (Surpasses Proposal Target of 0.80 by +16.6%) [`COC folder/research_experiments/reports/modelling_report.md:L28`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L28).
  - **LOSO RMSE:** **Rs 48,614.9 / acre** [`COC folder/research_experiments/reports/modelling_report.md:L103`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L103).
  - **LOSO MAPE:** **12.18%** | **Log-RMSE:** **0.1708** [`COC folder/research_experiments/reports/modelling_report.md:L103`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L103).
- **Comparison Against Baselines & Model Families:**
  - Naive Carry-Forward Baseline: MAE Rs 118,949.0 | $R^2 = 0.0220$ (**80.8% error reduction**) [`COC folder/research_experiments/reports/modelling_report.md:L125`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L125).
  - Historical Mean Baseline: MAE Rs 83,813.9 | $R^2 = 0.5826$ (**72.8% error reduction**) [`COC folder/research_experiments/reports/modelling_report.md:L121`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L121).
  - Dummy Median Baseline: MAE Rs 159,510.0 | $R^2 = -0.0630$ [`COC folder/README.md:L151`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L151).
  - Tuned Gradient Boosting Baseline: MAE Rs 25,197.7 | $R^2 = 0.9138$ [`COC folder/research_experiments/reports/modelling_report.md:L106`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L106).
  - Best Deep Learning (TabNet): MAE Rs 38,106.3 | $R^2 = 0.8044$ [`COC folder/research_experiments/reports/modelling_report.md:L118`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L118).
  - Best Statistical (SARIMAX): MAE Rs 62,463.5 | $R^2 = 0.6791$ [`COC folder/research_experiments/reports/modelling_report.md:L120`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L120).
  - Best Foundation Model (TabPFN): MAE Rs 103,285.9 | $R^2 = -2.7498$ [`COC folder/research_experiments/reports/modelling_report.md:L122`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L122).
  - Local LLM In-Context (LLaMA-3.1 8B): MAE Rs 107,006.7 | $R^2 = 0.4956$ [`COC folder/research_experiments/reports/modelling_report.md:L123`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L123).

#### B. Vegetable Market Price Forecaster (Multi-Horizon Evaluation)
- **Dataset Size:** 464 reporting weeks (9.6 years, 2017–2026), 32 commodities, 14,848 observations [`Price folder/veg_price_forecasting/README.md:L86-L90`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/README.md#L86-L90).
- **Validation Method:** Out-of-sample holdout test year (Weeks 417–464, 1,536 observations) [`Price folder/veg_price_forecasting/README.md:L90`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/README.md#L90).
- **Frozen Horizon Champions:**
  - Horizon $h=1$ week: **Lasso Regressor** | Test MASE: **0.2967** | Skill vs Naive: **+2.24%** [`Price folder/veg_price_forecasting/results/tables/per_horizon_significance.csv:L5`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/tables/per_horizon_significance.csv#L5).
  - Horizon $h=4$ weeks: **AutoARIMA Forecaster** | Test MASE: **0.8563** | Test sMAPE: **15.31%** | Test Coverage 80%: **74.36%** [`Price folder/veg_price_forecasting/results/tables/table1_main_model_comparison_h4.csv:L16`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/tables/table1_main_model_comparison_h4.csv#L16).
  - Horizon $h=8$ weeks: **CatBoost Regressor** | Test MASE: **0.9260** | Skill vs Naive: **+29.13%** ($p = 0.0027$) [`Price folder/veg_price_forecasting/results/tables/per_horizon_significance.csv:L46`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/tables/per_horizon_significance.csv#L46).
  - Horizon $h=12$ weeks: **Self-Attention Transformer** | Deep neural sequence capture [`README.md:L81`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L81), [`Price folder/veg_price_forecasting/freeze_models.py:L52`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/freeze_models.py#L52).
- **Baselines Comparison ($h=4$ weeks):**
  - Seasonal Naive (Lag 48): Test MASE **1.0042** | Test sMAPE **19.63%** [`Price folder/veg_price_forecasting/results/tables/table1_main_model_comparison_h4.csv:L32`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/tables/table1_main_model_comparison_h4.csv#L32).
  - 12-Week Moving Average: Test MASE **1.1617** | Test sMAPE **21.33%** [`Price folder/veg_price_forecasting/results/tables/table1_main_model_comparison_h4.csv:L31`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/tables/table1_main_model_comparison_h4.csv#L31).

#### C. Worked Reference Scenario (Tomato Maha Season, Badulla)
- **Scenario:** 1.0 acre, 8,000 kg harvest, DIMO Batta to Keppetipola (35 km) [`README.md:L181-L192`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L181-L192).
- **Channel A (Farm-Gate):** Collector price Rs 90.30/kg $\rightarrow$ Net Profit: **Rs 165,486** [`README.md:L196-L205`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L196-L205).
- **Channel B (Wholesale Centre):** Market price Rs 448.45/kg, logistics Rs 19,656 $\rightarrow$ Net Profit: **Rs 2,724,022** [`README.md:L196-L205`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L196-L205).
- **Net Gain:** **+Rs 2,558,536 (+1,546%)** proving middleman transport avoidance is irrational [`README.md:L205`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L205).
- **Leafy Green Cash Flow:** 5 perches Gotukola adds **+Rs 39,284 net liquid cash** [`README.md:L206`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L206).

### 6. User Requirements Addressed

| Requirement ID & Name | Requirement Type | How My Component Meets It | Evidence File |
|:---|:---:|:---|:---|
| **FR1: Pre-Planting Cost Estimation** | Functional | Predicts full per-acre production costs and out-of-pocket cash needs using leak-free features before sowing. | [`COC folder/README.md:L134-L165`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L134-L165) |
| **FR2: Harvest Price Forecasting** | Functional | Provides forward wholesale price predictions across 1, 4, 8, and 12-week horizons with 80% conformal bounds. | [`Price folder/veg_price_forecasting/README.md:L8-L13`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/README.md#L8-L13) |
| **FR3: Yield & Acreage Cost Scaling** | Functional | Dynamically adjusts pre-harvest fixed vs variable picking costs when expected yield or land size varies. | [`README.md:L52-L72`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L52-L72) |
| **FR4: Marketing Channel Comparison** | Functional | Simulates side-by-side net profits for farm-gate sales vs Dedicated Economic Centres with fleet deductions. | [`README.md:L117-L175`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L117-L175) |
| **FR5: Liquidity Cash-Flow Support** | Functional | Models bi-weekly income from short-cycle leafy border crops (Gotukola, Mukunuwenna) during main-crop gestation. | [`README.md:L89-L115`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L89-L115) |
| **FR6: Agronomic Guidance & Timing** | Functional | Delivers 26 digitalized DOA crop calendars specifying verified seed varieties, NPK stages, and pest guides. | [`INVENTORY.md:L9-L37`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/INVENTORY.md#L9-L37) |
| **FR7: Safe Bilingual Advisory** | Functional | Enables natural language interaction in Sinhala and English, strictly enforcing zero invented figures via NumberGuard. | [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L288-L309`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L288-L309) |
| **NFR1: Explainability & Transparency** | Non-Functional | Employs TreeSHAP local attribution to explain cost drivers as signed percentage contributions. | [`COC folder/README.md:L197-L220`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L197-L220) |
| **NFR2: Real-Time Offline Performance** | Non-Functional | Pre-warmed model inference executes in $< 10$ ms; runs on commodity CPUs without cloud or GPU dependencies. | [`COC folder/README.md:L228-L231`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L228-L231) |
| **NFR3: Zero Planning-Time Data Leakage**| Non-Functional | Prohibits realized harvest yield and post-harvest prices from cost feature pipelines, ensuring genuine budgeting. | [`README.md:L36-L47`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L36-L47) |
| **NFR4: Academic & Statistical Integrity**| Non-Functional | Demotes unvalidated Monte Carlo ranking to empirical reference margins (`ranking_validated = False`) when 95% CI spans zero. | [`agent/optimizer/CHANGELOG.md:L38-L57`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/agent/optimizer/CHANGELOG.md#L38-L57) |

### 7. Design Excellence and Technical Novelty
- **Strict Leak-Free Design:** Eliminates future yield features to enable true planning-time budgeting [`README.md:L38-L43`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L38-L43).
- **Dual-Tier Production Decomposition:** Implements DOA econometric scaling separating area fixed ($70\%$) from harvest variable ($30\%$) [`README.md:L44-L60`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L44-L60).
- **Multiplicative Log-Space Intervals:** Guarantees strictly positive lower bounds during macroeconomic inflation shocks [`COC folder/README.md:L169-L182`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L169-L182).
- **TreeSHAP Canonical Aggregation:** Groups high-cardinality one-hot encodings into 7 domain drivers with directional percentages [`COC folder/README.md:L200-L220`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L200-L220).
- **Physical Transport Logistics Fleet:** Models payload, fuel economy, maintenance wear, and gate fees for 10 vehicles across 54 routes [`profit_engine/farmer_advisory_engine.py:L91-L150`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/farmer_advisory_engine.py#L91-L150).
- **Zero-Arithmetic LLM Guardrail:** Intercepts hallucinations via regex NumberGuard, forcing reliance on deterministic Python tools [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L294-L309`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L294-L309).
- **CPU Deployment Without GPU:** Operates with $<10$ ms latency and offline Ollama LLM support on standard agricultural centre hardware [`COC folder/README.md:L228-L231`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L228-L231).

### 8. User Feedback on Prototype
- **Survey / Interview Results:** **NOT FOUND – needs input from me** *(Repo contains DOA agricultural survey data, but no end-user usability test logs or farmer survey responses)*.
- **3 Quick Suggested Questions for Test Users:**
  1. *"Does the separation between out-of-pocket cash outlay and total economic cost reflect your actual planting wallet needs?"*
  2. *"Does the transport deduction breakdown give you sufficient confidence to bypass farm-gate middlemen collectors?"*
  3. *"Is the 11-stage Farm Journey and crop calendar timeline easy to follow for planning field operations?"*

---

## B. Overall project context (Slides 1, 2 and last)

### 1. Problem and Its Impact on Sri Lankan Farmers
- **Macroeconomic Devaluation:** Sri Lankan Rupee depreciated by $>140\%$ against USD (130.54 to 326.63 LKR/USD) [`COC folder/README.md:L12`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L12).
- **Input Shock:** Overnight chemical fertilizer ban (April 2021) triggered acute shortages, black-market inflation, and yield drops [`COC folder/README.md:L13`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L13).
- **Logistics Inflation:** Fuel shortages and machinery hire tariff surges inflated mechanized land prep and transport [`COC folder/README.md:L14`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L14).
- **Price Volatility:** Severe seasonal price gluts (e.g., Tomato farm gate Rs 90.30 vs retail Rs 448.45/kg) [`README.md:L189`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L189).
- **The Middleman Trap:** Intermediaries claim transport is unprofitable, trapping farmers in depressed farm-gate prices [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L42-L44`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L42-L44).
- **Cash Drought:** Smallholders endure a 3 to 4-month waiting period with zero income before harvest [`README.md:L89-L93`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L89-L93).

### 2. Who Benefits from the Solution
- **Smallholder Farmers:** Gain pre-planting budget clarity, realistic wholesale price bands, and transport thresholds [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L48-L56`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L48-L56).
- **Agricultural Extension Officers:** Access verified historical cost benchmarks and batch scenario evaluations [`COC folder/frontend/README_FRONTEND.md:L9-L11`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/frontend/README_FRONTEND.md#L9-L11).
- **Agrarian Development Banks & Underwriters:** Underwrite agricultural credit and crop micro-insurance objectively [`COC folder/research_experiments/reports/modelling_report.md:L14-L16`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L14-L16).
- **National Policy Makers:** Monitor district production cost pressures to inform minimum support prices [`COC folder/research_experiments/reports/modelling_report.md:L14-L16`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L14-L16).

### 3. Overall Architecture and Fit with Other Modules
- **Overall System:** Aswenna (අස්වැන්න) Intelligent Agricultural Decision Support System (IT4010, `KND_CDAP_SE_03`) [`README.md:L1-L5`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L1-L5).
- **Module Structure & Allocation:**
  - **SO1 (My Individual Component):** Predictive Cultivation Cost Estimator, Price Forecaster & Profit Advisory Engine [`COC folder/DATA_DICTIONARY.md:L6`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/DATA_DICTIONARY.md#L6), [`profit_engine/farmer_advisory_engine.py:L1-L5`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/farmer_advisory_engine.py#L1-L5).
  - **SO2 (Teammate: K.U.R.C.T Rathnayake):** Interactive What-If Simulation (`/simulation` route) evaluating input subsidies, macro shocks, and policy scenarios [`COC folder/frontend/README_FRONTEND.md:L104`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/frontend/README_FRONTEND.md#L104).
  - **SO3 (Teammate: D.G.K.A Thasindu):** Daily Cultivation Expense Tracker (`/expenses` route) managing daily labor logs, invoices, and budget variance vs SO1 estimates [`COC folder/frontend/README_FRONTEND.md:L105`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/frontend/README_FRONTEND.md#L105).
  - **SO4:** **NOT FOUND – needs input from me** *(Codebase documents SO1, SO2, SO3 integration points; SO4 is unlisted)*.

### 4. Proposal / Supervisor Comments and How They Were Addressed

| # | Proposal / Supervisor Comment or Research Challenge | Action Taken & Implementation Details | Empirical Evidence File |
|:---|:---|:---|:---|
| **1** | **How to scale cultivation cost with yield without causing data leakage?** | Introduced the econometric Dual-Tier Production Scaling Function ($70\%$ fixed pre-harvest, $30\%$ variable harvest labor with $\eta=0.85$, $\epsilon=-0.06$). Base cost $C_{\text{base}}$ is supplied by the leak-free ExtraTrees model. | [`README.md:L36-L72`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L36-L72), [`profit_engine/farmer_advisory_engine.py:L177-L182`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/farmer_advisory_engine.py#L177-L182) |
| **2** | **Validation Target in Proposal ($R^2 \ge 0.80$)** | Benchmarked 28 models across 4 families under 12-fold LOSO CV; tuned ExtraTrees achieved $R^2 = 0.9329$ and MAE Rs 22,822, beating the proposal target by $+16.6\%$. | [`COC folder/scripts/train_evaluate_deep_models.py:L333`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/scripts/train_evaluate_deep_models.py#L333), [`COC folder/research_experiments/reports/modelling_report.md:L27-L35`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L27-L35) |
| **3** | **Additive Prediction Intervals Fail During Macro Shocks** | Traditional additive bounds ($\hat{y} \pm z\sigma$) produced impossible negative costs for low-cost crops; formulated multiplicative log-space intervals stratified across stable, crisis, and post-crisis regimes. | [`COC folder/README.md:L169-L195`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L169-L195), [`COC folder/predict_with_intervals.py:L13-L45`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/predict_with_intervals.py#L13-L45) |
| **4** | **Historical Duplicate Reprints in Survey Data** | Forensic audit discovered 19 duplicate clusters (40 rows) where DOA reprinted identical survey figures; built 9-tuple deduplication and re-computed chronological lags. | [`COC folder/README.md:L101-L111`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/README.md#L101-L111), [`COC folder/research_experiments/reports/modelling_report.md:L50`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/research_experiments/reports/modelling_report.md#L50) |
| **5** | **Simulated Margin Ranking Lacked Statistical Validity** | 2023–2025 backtests ($N=39$) showed Monte Carlo ranking confidence intervals crossed zero ($\rho=0.51$, 95% CI [-0.05, 0.77]); set `ranking_validated = False` and pivoted ranking to empirical survey reference margins with sample size guards ($N \ge 3$). | [`agent/optimizer/CHANGELOG.md:L10-L57`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/agent/optimizer/CHANGELOG.md#L10-L57), [`agent/optimizer/README.md:L55-L78`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/agent/optimizer/README.md#L55-L78), git commits `08d77f6`, `2bbfa45` |
| **6** | **LLM Arithmetic Hallucinations Risk Farmer Finance** | Implemented the Zero-Arithmetic Directive and NumberGuard regex safety net; generative AI cannot calculate numbers and is intercepted if non-tool numbers are output. | [`SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md:L294-L309`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/SYSTEM_WALKTHROUGH_AND_VIDEO_SCRIPT.md#L294-L309), [`agent/llm_agent/README.md:L12-L17`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/agent/llm_agent/README.md#L12-L17) |

### 5. Commercialization, Market Size, Uniqueness, Cost Recovery
- **Uniqueness & Defensibility:** Verified zero-leakage dual-tier scaling, explainable TreeSHAP drivers, split-conformal bounds, real transport logistics matrix, border crop liquidity, and NumberGuard safe LLM [`README.md:L43-L72`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/README.md#L43-L72).
- **Commercialization Business Model:** **NOT FOUND – needs input from me** *(No SaaS tiers, subscription pricing, or licensing model in repo)*.
- **Customer Persona Demographics:** **NOT FOUND – needs input from me** *(No formal demographic persona documents in repo)*.
- **Market Size (TAM, SAM, SOM):** **NOT FOUND – needs input from me** *(No market sizing calculations or TAM/SAM numbers in repo)*.
- **Cost Recovery & Unit Economics:** **NOT FOUND – needs input from me** *(No server hosting cost recovery or monetization projections in repo)*.

---

## C. Visual assets I can reuse

| Asset File Path | Visual Type | Content Description | Best Slide Fit |
|:---|:---:|:---|:---:|
| [`profit_engine/Aswenna Farmer Profit Dashboard.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/Aswenna%20Farmer%20Profit%20Dashboard.png) | UI Screenshot | High-res full web screenshot showing Channel A vs B shootout, vehicle picker, and summary cards. | **Slide 4 (Core Prototype Demo)** |
| [`COC folder/figures/residuals_plot.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/figures/residuals_plot.png) | Model Diagnostic Chart | Predicted vs actual cultivation costs across 12 years under Leave-One-Season-Out CV. | **Slide 5 (Evaluation & Validation)** |
| [`COC folder/figures/feature_importances.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/figures/feature_importances.png) | Feature Attribution Plot | Relative importance breakdown: Prior season cost (78.4%), USD rate (7.1%), Year (5.9%), Crop (4.8%). | **Slide 3 or 5 (Methodology / Drivers)** |
| [`COC folder/figures/exchange_rate_check.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/figures/exchange_rate_check.png) | Macroeconomic Plot | Dual-panel comparison contrasting 380% nominal LKR expenditure surge with stable USD real costs. | **Slide 1 or 2 (Problem Context)** |
| [`COC folder/figures/interval_calibration.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/figures/interval_calibration.png) | Calibration Plot | Nominal vs empirical coverage diagnostics demonstrating calibrated multiplicative intervals. | **Slide 5 (Uncertainty Quantification)** |
| [`COC folder/figures/model_comparison_full.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/COC%20folder/figures/model_comparison_full.png) | Leaderboard Bar Chart | Benchmark comparison across all 28 evaluated algorithms in 4 model families. | **Slide 5 (Experimental Results)** |
| [`Price folder/veg_price_forecasting/results/figures/horizon_degradation_mase.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/figures/horizon_degradation_mase.png) | Time-Series Plot | Forecast error (MASE) degradation curves across horizons $h=1, 4, 8, 12$ weeks. | **Slide 3 or 5 (Price Forecaster Performance)** |
| [`Price folder/veg_price_forecasting/results/figures/heatmap_smape_h4.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/figures/heatmap_smape_h4.png) | Matrix Heatmap | Commodity-by-commodity sMAPE forecast accuracy heatmap across 32 vegetable varieties. | **Slide 5 (Price Accuracy Breakdown)** |
| [`Price folder/veg_price_forecasting/results/figures/interval_coverage_h4.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/figures/interval_coverage_h4.png) | Calibration Fan Chart | Split-conformal 80% coverage calibration across upcountry, lowland, and leafy crops. | **Slide 5 (Conformal Prediction)** |
| [`Price folder/veg_price_forecasting/results/figures/nemenyi_critical_difference.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Price%20folder/veg_price_forecasting/results/figures/nemenyi_critical_difference.png) | Significance Diagram | Nemenyi critical difference diagram proving statistical significance of forecasting champions. | **Slide 5 (Statistical Rigor)** |
| [`Crop Calender/Paddy/paddy-DRYINTER_Irrigated_English-scaled.jpg`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/Crop%20Calender/Paddy/paddy-DRYINTER_Irrigated_English-scaled.jpg) | Illustrated Poster | Official high-res DOA/AFACI crop calendar poster showing timeline and NPK schedules. | **Slide 4 (Agronomic Knowledge Base)** |
| [`profit_engine/frontend/src/images/aswenna-logo-white.png`](file:///c:/Users/MSI/Desktop/Research/Profit%20Folder/profit_engine/frontend/src/images/aswenna-logo-white.png) | Brand Asset | Transparent high-resolution Aswenna brand crest. | **Slide 1 (Title / Branding)** |

---

## D. Gaps checklist

The following items are marked **NOT FOUND – needs input from me** as they are not documented in the repository:
1. **Specific Objective 04 (SO4):** Teammate name, module title, and responsibilities (codebase specifies SO1, SO2 [Rathnayake], and SO3 [Thasindu], but SO4 is unlisted).
2. **User Feedback & Usability Testing:** Usability test scores (e.g. SUS), farmer interview notes, pilot test logs, or survey responses on the prototype.
3. **Commercialization Business Model:** Monetization strategy, pricing tiers (SaaS / B2G / freemium), and partner revenue streams.
4. **Customer Persona Details:** Formal demographic profiles, smallholder acreage distributions, or farmer personas.
5. **Market Sizing Figures:** Total Addressable Market (TAM), Serviceable Addressable Market (SAM), and Serviceable Obtainable Market (SOM) for Sri Lankan agtech.
6. **Cost Recovery Model:** Infrastructure running costs (hosting, server maintenance) and break-even recovery plan.
