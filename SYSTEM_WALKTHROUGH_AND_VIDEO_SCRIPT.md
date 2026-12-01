# Aswenna (අස්වැන්න) Decision Support System
## Comprehensive System Walkthrough, Architecture Reference & Video Presentation Script

> **Document Version:** 2.0  
> **Target Audience:** Video Voiceover Script & Plain-Language Explanation for Non-Technical Viewers, Evaluators, and Investors  
> **System Scope:** Cultivation Cost Estimator, Vegetable Price Forecaster, Profit Calculator, Harvest Logistics Engine, Crop Calendars, Farm Journey (Interactive 3D), Deterministic Optimizer, and Bilingual LLM Agent.

---

# Table of Contents
1. [The Big Picture: What Problem Does Aswenna Solve?](#1-the-big-picture-what-problem-does-aswenna-solve)
2. [High-Level System Architecture & Folder Directory Guide](#2-high-level-system-architecture--folder-directory-guide)
3. [Deep-Dive: Module Explanations & Functionality](#3-deep-dive-module-explanations--functionality)
   - [3.1 Cultivation Cost Estimator (COC Engine)](#31-cultivation-cost-estimator-coc-engine)
   - [3.2 Vegetable Market Price Forecaster](#32-vegetable-market-price-forecaster)
   - [3.3 Farmer Profit Calculator & Dual-Channel Decision Engine](#33-farmer-profit-calculator--dual-channel-decision-engine)
   - [3.4 Interactive Crop Calendars & Agronomic Scheduling](#34-interactive-crop-calendars--agronomic-scheduling)
   - [3.5 Farm Journey: 11-Stage Interactive Cultivation Adventure](#35-farm-journey-11-stage-interactive-cultivation-adventure)
   - [3.6 Deterministic Cropping Optimizer (`agent/optimizer`)](#36-deterministic-cropping-optimizer-agentoptimizer)
   - [3.7 Bilingual Conversational LLM Agent (`agent/llm_agent`)](#37-bilingual-conversational-llm-agent-agentllm_agent)
4. [Complete Video Presentation Script (Scene-by-Scene)](#4-complete-video-presentation-script-scene-by-scene)
   - [Scene 1: Introduction & The Smallholder Dilemma](#scene-1-introduction--the-smallholder-dilemma-0000--0115)
   - [Scene 2: Cultivation Cost Estimator (Frontend & AI Explainability)](#scene-2-cultivation-cost-estimator-0115--0245)
   - [Scene 3: Vegetable Market Price Forecaster (Time-Series AI)](#scene-3-vegetable-market-price-forecaster-0245--0400)
   - [Scene 4: The Combined Profit Calculator & Transport Fleet](#scene-4-the-combined-profit-calculator--transport-fleet-0400--0545)
   - [Scene 5: Crop Calendars (Agronomic Wisdom Digitalized)](#scene-5-crop-calendars-0545--0645)
   - [Scene 6: Farm Journey (Interactive 3D Field Simulation)](#scene-6-farm-journey-0645--0815)
   - [Scene 7: Conversational LLM Assistant & Safety Guardrails](#scene-7-conversational-llm-assistant--safety-guardrails-0815--0930)
   - [Scene 8: Conclusion & Research Impact](#scene-8-conclusion--research-impact-0930--1000)
5. [Frequently Asked Questions (FAQ) for Video Q&A](#5-frequently-asked-questions-faq-for-video-qa)

---

# 1. The Big Picture: What Problem Does Aswenna Solve?

### The Sri Lankan Farmer's Struggle
Every year, thousands of smallholder farmers across Sri Lanka step onto their land with a heavy heart and deep uncertainty. Before spending their life savings, taking high-interest loans, or preparing their nursery beds, they face four agonising questions:
1. **"How much will it actually cost me to cultivate this crop?"**  
   With soaring fertilizer prices, fuel inflation, and wage hikes, input costs fluctuate wildly.
2. **"What will the market price be in 3 to 4 months when I harvest?"**  
   Vegetable prices are notoriously volatile. A crop that sells for Rs 400 today might crash to Rs 30 at harvest time due to seasonal gluts.
3. **"Should I sell to the middleman collector at my farm gate, or hire a vehicle to the Wholesale Economic Centre?"**  
   Middlemen frequently convince farmers that transporting produce to dedicated wholesale markets (like Dambulla or Keppetipola) is "too expensive, risky, and fuel-consuming," pressuring them into accepting rock-bottom prices.
4. **"How will my family survive the 3 to 4-month waiting period before the main harvest?"**  
   Farmers face a severe cash-flow drought while crops mature in the field.

### The Solution: Aswenna (අස්වැන්න)
**Aswenna** (meaning *"Harvest"* in Sinhala) is an intelligent, research-grade **Agricultural Decision Support System (DSS)**. It brings together over a decade of verified data from the **Department of Agriculture (DOA)**, weekly retail market records from the **Central Bank of Sri Lanka (CBSL)**, and logistics data across Sri Lanka's transport network.

Aswenna transforms raw agricultural and economic statistics into simple, beautiful, interactive tools that tell a farmer:
- Exactly how much money they need to plant,
- What price they can realistically expect at harvest time,
- Which marketing channel puts the highest net profit in their pocket, and
- How fast-growing leafy greens (like Gotukola and Mukunuwenna) can generate continuous weekly cash flow along the borders of their main field.

---

# 2. High-Level System Architecture & Folder Directory Guide

Below is how the entire codebase is structured across the frontend, backend, machine learning models, and data pipelines:

```
c:\Users\MSI\Desktop\Research\Profit Folder\
│
├── COC folder/                                # [Cost of Cultivation Engine]
│   ├── data/                                  # 12 years of DOA field survey records (2014–2025)
│   ├── models/best_model_pipeline.pkl         # ExtraTrees champion model (LOSO MAE Rs 22,822, R² = 0.933)
│   ├── predict_with_intervals.py              # Multiplicative log-space prediction intervals & SHAP explainability
│   ├── prediction_api.py                      # Dedicated FastAPI backend for Cost Estimation (Port 8000)
│   ├── nl_interface.py                        # Natural language query parsing via local Ollama (llama3.1:8b)
│   └── frontend/                              # React + Vite + TypeScript dashboard for Agricultural Extension Officers
│
├── Price folder/                              # [Vegetable Price Forecasting Engine]
│   ├── raw_bulletins/                         # CBSL & HARTI weekly price bulletins (2017–2026)
│   ├── etl/build_master.py                    # Automated multi-year Excel ingestion & normalization pipeline
│   └── veg_price_forecasting/
│       ├── models/frozen/                     # Frozen champion models across 4 horizons:
│       │   ├── selected_h1_lasso.joblib       # 1-Week Horizon Champion (Lasso Regressor)
│       │   ├── selected_h4_auto_arima.joblib  # 4-Week Horizon Champion (AutoARIMA Forecaster)
│       │   ├── selected_h8_catboost.joblib    # 8-Week Horizon Champion (CatBoost Regressor)
│       │   └── selected_h12_transformer.joblib# 12-Week Horizon Champion (Self-Attention Transformer)
│       ├── backend/main.py                    # Dedicated FastAPI service for 32 commodities & conformal intervals
│       └── frontend/                          # Interactive Recharts price trajectory visualization app
│
├── Crop Calender/                             # [DOA / AFACI Crop Calendar Posters]
│   ├── Paddy/, Potato/, Chilli/, Big Onion/.. # 26 high-resolution posters across 13 major crop varieties
│   └── calendar.schema.json                   # Draft-07 JSON Schema validating agronomic schedules
│
├── profit_engine/                             # [Unified Farmer Decision Platform & Dashboard]
│   ├── api.py                                 # Master unified FastAPI gateway aggregating all engines
│   ├── farmer_advisory_engine.py              # Dual-tier scaling, logistics calculations & leafy cash flow
│   ├── vehicles.csv                           # Fleet directory (DIMO Batta, Three-Wheelers, Bolero, etc.)
│   ├── economic_centres.csv                   # 15 Dedicated Economic Centres across Sri Lanka
│   ├── district_distances.csv                 # 54 curated road distance routes (district to wholesale market)
│   └── frontend/                              # The flagship Aswenna web application (React + Vite + Three.js)
│       └── src/
│           ├── components/                    # Reusable UI widgets, interactive map, 3D vehicle viewers
│           ├── features/journey/              # The 11-stage 3D "Farm Journey" adventure
│           └── pages/                         # Home, Calculator, Cost Estimator, Price Forecast, Models, Logistics
│
├── agent/                                     # [Algorithmic Optimizer & Conversational LLM]
│   ├── optimizer/                             # Deterministic optimization engine (Zero-LLM, Monte Carlo N=5000)
│   ├── llm_agent/                             # Conversational assistant (Zero-Arithmetic Directive, NumberGuard)
│   └── tools/                                 # Leak-free API wrappers connecting models to the assistant
│
├── prediction_api.py                          # Workspace root entrypoint redirecting to profit_engine.api
└── README.md                                  # Research project documentation & econometric formulations
```

---

# 3. Deep-Dive: Module Explanations & Functionality

---

## 3.1 Cultivation Cost Estimator (COC Engine)

### What it does in simple terms:
Imagine you want to cultivate 1 acre of tomatoes in Badulla during the upcoming Maha season. Before buying a single seed, you open the Cost Estimator. It tells you: *"Cultivation will require approximately Rs 545,461 in total economic resources, but you only need Rs 321,800 in cash out of pocket because the rest represents your own family labor and land."* Furthermore, it explains *why* the cost is at that level and gives you a safety range (Rs 448,000 to Rs 664,000).

### How it works under the hood (The Engineering & Data Science):
1. **The Data Foundation:**  
   Trained on 12 years (2014 to 2025) of field survey records published by the Socio Economics and Planning Centre (SEPC) of the Department of Agriculture. It covers **23 crops** and **25 administrative districts**, spanning both **Maha** and **Yala** seasons under different irrigation systems (**Irrigated** vs. **Rainfed**).
2. **Zero Planning-Time Leakage:**  
   A critical research breakthrough. In past academic models, researchers made the mistake of feeding "realized harvest yield" into cost models. But when a farmer is sitting at the kitchen table planning their budget, *yield is unknown*! Aswenna enforces strict **leak-free modeling**: it relies exclusively on information known *before planting* (Crop, District, Season, Water Regime, Year, CBSL Exchange Rate, and Prior Season Cost Lag).
3. **The Champion Machine Learning Model:**  
   An **ExtraTrees Regressor** with continuous target encoding and standard scaling, evaluated using **Leave-One-Season-Out (LOSO) Cross-Validation** over 11 distinct calendar years. It achieved an outstanding **MAE of Rs 22,822** and an **$R^2$ of 0.9329**, outperforming Ridge Regression, Random Forest, and standard Gradient Boosting.
4. **Multiplicative Prediction Intervals:**  
   Traditional $+/-$ confidence intervals fail during high-inflation crises—they can produce negative costs on low-cost crops! Aswenna operates symmetrically in log-space:
   $$\text{log\_low} = \log(1 + \hat{y}) - z \cdot \sigma_{\log}, \quad \text{log\_high} = \log(1 + \hat{y}) + z \cdot \sigma_{\log}$$
   This guarantees that predicted costs are **strictly positive** and properly account for post-crisis inflation surges.
5. **Explainable AI (TreeSHAP):**  
   No "black box" decisions. The system runs **TreeSHAP** to show the farmer a visual bar chart of what factors pushed their cost up or down:
   - *Example:* "Prior season cost in Badulla increased the prediction by +34%", "Irrigation pump fuel added +12%", "Currency rate adjustment added +8%".

### Frontend Features:
- Built in **React + TypeScript + Tailwind CSS** with **Recharts** for horizontal TreeSHAP attribution.
- Extension officers don't have to guess historical year numbers—the system defaults forward to current baselines (2025/2026).
- Batch CSV mode: upload a spreadsheet of 100 farm plots and get cost estimates in seconds.

---

## 3.2 Vegetable Market Price Forecaster

### What it does in simple terms:
Farmers usually have no idea what prices will be when their crops are ready for picking. Aswenna's Market Price Predictor acts like a weather forecast for vegetable prices. A farmer planning to harvest Cabbage in 4 weeks can see the predicted wholesale price per kilogram, whether the price is on an upward or downward trend, and an 80% confidence band so they can prepare for worst-case and best-case market conditions.

### How it works under the hood (The Engineering & Data Science):
1. **The Dataset:**  
   Ingests weekly retail price bulletins published by the **Central Bank of Sri Lanka (CBSL)** and **HARTI** from **2017 to 2026** (over 9.6 years of continuous records) covering **32 commercial vegetable commodities** grouped into 3 distinct categories:
   - *Upcountry Vegetables:* Carrot, Leeks, Nuwara Eliya Potato, Beetroot, Cabbage, etc.
   - *Lowland Vegetables:* Brinjal, Bitter Gourd, Capsicum, Green Chilli, Pumpkin, Snake Gourd, etc.
   - *Leafy Greens:* Gotukola, Mukunuwenna, Kankun, Kathurumurunga, etc.
2. **The 48-Week Agricultural Calendar:**  
   In Sri Lankan agricultural economics, the standard calendar is structured into 4 reporting weeks per month across 12 months, equaling **48 reporting weeks per year**. Aswenna models seasonality using a strict **48-week lag**, capturing true annual cyclic price peaks (such as April Sinhala/Tamil New Year and December festive demand).
3. **Multi-Horizon Specialized Model Champions:**  
   Rather than using one generic model for all timeframes, the system benchmarks 31 models and freezes the winning champion for each specific planning horizon:
   - **$h = 1$ week ahead (Immediate Harvest):** **Lasso Linear Regressor** — captures high-frequency persistence.
   - **$h = 4$ weeks ahead (1 Month Planning):** **AutoARIMA Forecaster** — models seasonal trends and moving averages.
   - **$h = 8$ weeks ahead (Mid-Season Review):** **CatBoost Regressor** — nonlinear gradient boosted decision trees.
   - **$h = 12$ weeks ahead (Full Cultivation Cycle):** **Self-Attention Transformer** — deep learning architecture capturing multi-year macroeconomic cycles.
4. **Scale-Aware Split-Conformal Prediction Intervals:**  
   Quantifies market uncertainty without unrealistic Gaussian assumptions. Calibrated on holdout data, returning realistic, empirical bounds:
   - Leafy vegetables exhibit narrow volatility ($+/- 8.1\%$).
   - Upcountry vegetables show high volatility ($+/- 37.7\%$) due to rainstorms and highland road blocks.

---

## 3.3 Farmer Profit Calculator & Dual-Channel Decision Engine

### What it does in simple terms:
This is the **flagship financial brain** of Aswenna. It brings together the Cost Estimator, the Price Predictor, and the Transport Logistics Module into a single, intuitive interface. It answers the ultimate question:  
**"Should I sell my harvest to the collector who comes to my farm gate, or should I load my produce into a DIMO Batta and drive to the Dedicated Economic Centre?"**

### How it works under the hood:

#### 1. Dual-Tier Production Cost Scaling (Yield & Acreage Adjustment)
When a farmer specifies that they expect a high yield (e.g., 8,000 kg/acre on Tomato) or changes their field size, the cost doesn't stay static. Aswenna applies the Department of Agriculture economic decomposition:
$$\text{Cost/ac}(Y, A) = C_{\text{base}} \times \left[ 0.70 + 0.30 \times \left(\frac{Y}{Y_{\text{bench}}}\right)^{0.85} \right] \times \left(\frac{A}{1.0}\right)^{-0.06}$$
- **Fixed Operations (~70%):** Land preparation, ploughing, seed nursery, and basal fertilizer depend strictly on land area, not harvest volume.
- **Variable Operations (~30%):** Picking labor, bagging, and field hauling scale with harvest yield ($Y$).

#### 2. Channel A vs. Channel B Marketing Comparison
The engine performs a side-by-side economic shootout:
- **Channel A (Farm-Gate Middleman Collector):**
  - Produce sold immediately at farm gate: zero transport costs, zero road losses.
  - *The Catch:* Farm gate collectors offer significantly lower prices (e.g., Rs 90.30/kg vs. Rs 448.45/kg wholesale).
- **Channel B (Dedicated Economic Centre):**
  - Produce transported to a regional or national trading terminal (e.g., Keppetipola, Dambulla, Meegoda).
  - Deducts **Post-Harvest Sorting & Transit Spoilage Loss** (default: 8.0%).
  - Deducts **Fleet Logistics Deduction**:
    $$\text{Trips} = \left\lceil \frac{\text{Harvest Weight}}{\text{Vehicle Payload}} \right\rceil$$
    $$\text{Fuel Cost} = \left( \frac{\text{Trips} \times 2 \times \text{Distance}}{\text{Fuel Economy}} \right) \times \text{Pump Price}$$
    $$\text{Maintenance Wear} = \text{Total km} \times \text{Rs } 8.00/\text{km}$$
    $$\text{Market Gate Fees} = \text{Trips} \times \text{Rs } 600.00$$
- **The AI Recommendation:**  
  Calculates $\Delta \Pi = \Pi_B - \Pi_A$ and the **Maximum Allowable Freight** ($\text{Freight}_{\max}$ in LKR/kg). If third-party transporters charge less than this threshold, driving to market is guaranteed to be more profitable!

#### 3. 3D Interactive Transport Fleet Inspection:
- Farmers can visually inspect their vehicle in **3D WebGL (Sketchfab orbit integration)** or switch to a **2.5D technical schematic blueprint**.
- Includes 10 real-world Sri Lankan vehicles:
  - **DIMO Batta HT2** (1,000 kg payload, 17 km/L Diesel) — *The rural agricultural workhorse*
  - **DIMO Batti** (600 kg payload, 22 km/L Diesel)
  - **Tata Ace Gold** (1,000 kg payload)
  - **Suzuki Carry** (650 kg payload, Petrol)
  - **Mahindra Bolero Pik-Up** (1,750 kg payload)
  - **Bajaj Three-Wheelers (Petrol & Diesel)** (300–350 kg payload)
  - **Bajaj CT100 Motorbike** (50 kg payload, 72.5 km/L)
  - **Shared Commercial Lorry** (8,000 kg payload)

#### 4. Leafy Green Cash-Flow Diversification (The Hunger-Gap Solution):
- While waiting 90 to 120 days for tomatoes or onions to mature, smallholders cultivate 5 to 10 perches of Gotukola, Mukunuwenna, or Kankun along field boundaries.
- Harvested every 21–28 days (4 cycles per season), yielding 35 bunches per perch.
- Generates **Rs 30,000 to Rs 60,000 in net liquid profit**, providing the family with money for groceries, schoolbooks, and fertilizer top-dressings without taking loans!

---

## 3.4 Interactive Crop Calendars & Agronomic Scheduling

### What it does in simple terms:
Every traditional farmer knows that planting a week too late can ruin a harvest. Aswenna digitalizes the official, beautifully illustrated crop calendar posters published by the **Department of Agriculture (DOA)** and the **AFACI project**, transforming static posters into interactive digital timetables.

### How it works under the hood:
1. **Curated Collection:**  
   26 poster records across **13 staple crops**: Paddy, Big Onion, Red Onion, Potato, Chilli, Maize, Black Gram, Green Gram, Cowpea, Groundnut, Soya Bean, Finger Millet (Kurakkan), and Sesame (Gingelly).
2. **Validated JSON Schema (`calendar.schema.json`):**  
   Every calendar is parsed into structured, machine-readable data detailing:
   - **Agro-Ecological Zones:** Dry Zone, Intermediate Zone, and Wet Zone.
   - **Recommended DOA Seed Varieties:** Maturity duration (e.g., 2.5 months, 3 months, 3.5 months, 4–4.5 months) and yield potentials.
   - **Weekly Operations Schedule:** Land preparation, nursery maintenance, transplanting, weeding, and water management.
   - **DOA N-P-K Fertilizer Schedule:** Stage-by-stage dosage for Basal dressing, 1st Top Dressing, 2nd Top Dressing, and Heading stage.
   - **Integrated Pest Management (IPM):** Canonical pests (Paddy Stem Borer, Gall Midge, Brown Plant Hopper), symptom checklists, and biological/chemical mitigation.
   - **Monthly Weather Shaders:** Interactive sky shaders depicting historic rainfall, cloudy periods, and drought vulnerability.
3. **Strict Zone Fallback Policy:**  
   The system enforces strict agronomic integrity. If a user asks for a Big Onion calendar in the Wet Zone (where Big Onions cannot be grown due to excessive moisture and fungal rot), the system **never makes a guess or substitutes another zone**—it explicitly returns `NO_CALENDAR_FOR_ZONE`, protecting the farmer from crop failure.

---

## 3.5 Farm Journey: 11-Stage Interactive Cultivation Adventure

### What it does in simple terms:
The Farm Journey is a **gamified, 3D interactive roadmap** that walks a user step-by-step through a complete agricultural season—from an empty plot of bare red soil to a bountiful, profitable harvest.

### The 11 Progressive Stages:
1. **Stage 1: Choose Crop** — Select from verified Sri Lankan crops (Paddy, Tomato, Potato, Chilli, etc.) with agronomic viability badges.
2. **Stage 2: Locate Farm** — Interactive district selector resolving agro-climatic zones (Dry, Intermediate, Wet) and soil suitability.
3. **Stage 3: Plan Season** — Pick Maha (Northeast Monsoon) or Yala (Southwest Monsoon) with official DOA planting windows.
4. **Stage 4: Prepare Land** — Soil preparation guidance: primary ploughing, harrowing, bund construction, and organic manure incorporation.
5. **Stage 5: Plant** — Seed selection, certified germination rates, nursery bed prep, and spacing recommendations.
6. **Stage 6: Feed** — Visual fertilizer timing timeline (Basal, Urea, TSP, MOP) aligned with growth stages.
7. **Stage 7: Water & Weather** — Irrigation scheduling (Irrigated vs. Rainfed), seasonal rainfall patterns, and weather station monitoring.
8. **Stage 8: Protect** — Visual pest & disease identification guide with Integrated Pest Management (IPM) recommendations.
9. **Stage 9: Harvest** — Maturity signs checklist, optimal picking moisture levels, and yield estimation.
10. **Stage 10: Sell & Profit** — Interactive logistics routing to Wholesale Economic Centres vs. Farm-Gate collectors with vehicle selection.
11. **Stage 11: Summary** — Executive seasonal financial scorecard, profit breakdown, and downloadable PDF report.

### Visual & 3D Engineering (React Three Fiber / Three.js):
- **Dynamic 3D Soil Bed (`MorphingSoilBed.jsx`):** The 3D ground morphs smoothly from dry unploughed clods into lush furrows and raised planting beds.
- **Persistent Animated Crops (`CropInstances.jsx`, `StylizedCropPlant.jsx`):** Watch crops sprout from seeds to green vegetative foliage, flower, and ripen into harvest-ready produce.
- **Particle Effects:**
  - Water droplet particles spray across the crops in Stage 7 (`WateringFx.jsx`).
  - Nutrient particles dusting the soil in Stage 6 (`FertilizerFx.jsx`).
  - Sparkling harvest collection crates popping up in Stage 9 (`HarvestFx.jsx`).
- **Interactive Farmer Avatar (`FarmerCharacter.jsx`):** A friendly stylized 3D farmer companion who celebrates milestones along the journey.

---

## 3.6 Deterministic Cropping Optimizer (`agent/optimizer`)

### What it does in simple terms:
If an extension officer or bank loan manager needs to evaluate 20 different cropping possibilities for a district, they don't want guesswork. The Optimizer deterministically calculates every possible scenario, simulates 5,000 market futures via Monte Carlo simulation, and ranks options based on cold, hard historical evidence.

### Core Principles & Scientific Safeguards:
1. **Zero LLM Calls:**  
   The optimizer is **100% deterministic code**—no AI text generator is ever used to calculate money or risk.
2. **137 Empirical Combinations:**  
   Restricted strictly to real historical combinations observed in official Department of Agriculture records. It never hallucinates unobserved scenarios (like growing highland potatoes in coastal Mannar).
3. **Revenue Taxonomy (Tier A vs. Tier B):**
   - **Tier A (9 Commercial Vegetables with active price models):** Evaluated against forward weekly price forecasts and conformal intervals.
   - **Tier B (Staple Grains, Pulses & Tubers like Black Gram, Cowpea, Kurakkan):** Evaluated against 3-year historical farm-gate medians.
4. **Uncertainty Propagation (Monte Carlo $N=5,000$):**  
   Simulates 5,000 simultaneous possible variations of cost, yield, and market price to calculate the exact probability of loss and worst-case margins ($P_{10}$, $P_{50}$, $P_{90}$).
5. **Transparent Integrity Flag (`ranking_validated = False`):**  
   In empirical backtests across the 2023–2025 economic crisis, ranking confidence intervals spanned zero due to national market turbulence. Rather than hiding this, Aswenna explicitly marks `ranking_validated = False` on its rankings—upholding the highest standard of academic honesty.

---

## 3.7 Bilingual Conversational LLM Agent (`agent/llm_agent`)

### What it does in simple terms:
A Sri Lankan farmer can type or speak in plain **Sinhala** or **English** (e.g., *"මට හම්බන්තොට තක්කාලි වගා කරන්න කොච්චර වියදමක් යයිද?"* or *"What will it cost to grow tomato in Hambantota?"*). The AI assistant understands the question, calls the verified mathematical models behind the scenes, and replies with a friendly, accurate, and completely grounded explanation.

### Architectural Innovations:
1. **The "Zero Invented Numbers" Directive:**  
   Generative AI models (like ChatGPT or Llama) are notoriously bad at math and prone to hallucinating plausible-sounding statistics. In Aswenna, **the LLM is strictly forbidden from performing arithmetic or generating numbers.**
2. **Deterministic Tool Wrappers:**  
   The assistant has access to 7 dedicated tools:
   - `estimate_cost`
   - `benchmark_cost`
   - `compare_scenarios`
   - `list_supported_options`
   - `get_price_seasonality`
   - `get_planting_window`
   - `explain_limits`
3. **The NumberGuard Safety Net:**  
   Every single sentence generated by the LLM passes through a rigorous regex verification filter (`number_guard.py`). If the model attempts to invent a number that did not come directly from the underlying tool execution, NumberGuard intercepts it and immediately falls back to a pre-verified deterministic template.
4. **Open-Source & Locally Hostable:**  
   Runs completely offline on local hardware using **Ollama (`llama3.1:8b`)** or **Hugging Face Transformers**, guaranteeing farmer privacy and zero dependency on expensive cloud APIs.

---

# 4. Complete Video Presentation Script (Scene-by-Scene)

> **Video Title:** *Aswenna: Empowering Sri Lankan Smallholder Farmers with AI & Agronomic Economics*  
> **Target Duration:** 10:00 Minutes  
> **Tone:** Professional, Inspiring, Clear, and Accessible to Anyone.  
> **Visual Conventions:** Screen recording of the web dashboard with clean cursor movements and highlighted clicks.

---

### Scene 1: Introduction & The Smallholder Dilemma (00:00 – 01:15)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **00:00** | Cinematic slow pan of the **Aswenna Launchpad (`HomePage.jsx`)**. Emerald-green sleek dark mode, glowing badges, and the Aswenna logo: *“Agricultural Decision Support System”*. | *"Ayubowan, and welcome! In Sri Lanka, farming is more than an occupation—it is the lifeblood of our nation. Yet, for decades, smallholder farmers have operated in the dark."* |
| **00:25** | Quick cut to a slide or graphic showing three question marks: **Input Cost?**, **Harvest Price?**, **Middleman Trap?**. | *"Before putting a single seed into the soil, every farmer faces the same dilemmas: How much will cultivation cost after currency and fertilizer inflation? What price will I get at harvest time 3 months later? And should I sell to the middleman at my farm gate, or risk hiring a truck to the wholesale market?"* |
| **00:50** | Cursor clicks **"Launch Farmer Decision Platform"** on the home screen. The splash screen reveals the unified dashboard. | *"Meet Aswenna (අස්වැන්න)—an intelligent, state-of-the-art Agricultural Decision Support System. Developed as an advanced research platform, Aswenna combines 12 years of Department of Agriculture records, Central Bank market price bulletins, and logistics data to give farmers the clarity they deserve. Let’s take a tour of how it works."* |

---

### Scene 2: Cultivation Cost Estimator (01:15 – 02:45)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **01:15** | Click on **Sidebar ➔ Cultivation Cost Estimator (`CostEstimatorPage.jsx`)**. | *"Our first stop is the Cultivation Cost Estimator. This isn't a generic calculator—it is powered by an ExtraTrees machine learning model trained on over a decade of official field survey data."* |
| **01:35** | In the form, select: **Crop:** `Tomato` \| **District:** `Badulla` \| **Season:** `Maha` \| **Irrigation:** `Irrigated` \| **Area:** `1.0 Acre`. Click **"Calculate Cost Estimate"**. | *"Notice how clean this is. The system automatically populates the latest reference data from the Department of Agriculture and current exchange rates. When we click 'Calculate'..."* |
| **01:55** | Highlight the **Result Summary Cards**:  
- Expected Economic Cost: **Rs 545,461**  
- Cash Outlay Required: **Rs 321,800**  
- 80% Confidence Interval: **Rs 448,000 – Rs 664,000**. | *"Boom! In under half a second, the farmer gets a comprehensive financial breakdown. First, the total economic cost: 545,000 rupees. But look right beside it—the cash outlay is only 321,000 rupees! The system understands that family labor and owned land don't require immediate cash out of pocket."* |
| **02:20** | Scroll down to the **TreeSHAP Explainability Bar Chart**. Hover over the green and amber contribution bars. | *"Even better, Aswenna is completely transparent. Using TreeSHAP explainable AI, we show the farmer exactly why their cost is at this number: showing the impact of district soil, prior season costs, and irrigation pump fuel. No black boxes—just clear, understandable science."* |

---

### Scene 3: Vegetable Market Price Forecaster (02:45 – 04:00)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **02:45** | Click on **Sidebar ➔ Market Prices (`PriceForecastPage.jsx`)**. | *"Knowing your cultivation cost is only half the battle. You also need to know what your produce will sell for at harvest time. Let's head over to the Market Price Forecaster."* |
| **03:00** | Select **Vegetable:** `Carrot` (Upcountry) and switch between horizons: **1 Week**, **4 Weeks**, **8 Weeks**, and **12 Weeks**. | *"Here, we track 32 fresh vegetables using weekly price bulletins from the Central Bank of Sri Lanka across nearly 10 years. We can forecast up to 12 weeks ahead—the exact time it takes for a vegetable crop to grow!"* |
| **03:20** | Point out the **Champion Model badge** updating dynamically:  
- $h=1$: *Lasso*  
- $h=4$: *AutoARIMA*  
- $h=8$: *CatBoost*  
- $h=12$: *Transformer*. | *"Notice something fascinating here: the machine learning model automatically switches depending on the horizon! For 1-week forecasts, it uses a Lasso regressor; for 1-month planning, AutoARIMA; and for 12 weeks, a deep learning Transformer that captures complex annual cycles."* |
| **03:40** | Highlight the **80% Split-Conformal Prediction Fan Chart**. | *"And because no one can predict the future with 100% certainty, the system displays an 80% conformal prediction band. This lets the farmer prepare for realistic market volatility instead of false promises."* |

---

### Scene 4: The Combined Profit Calculator & Transport Fleet (04:00 – 05:45)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **04:00** | Click on **Sidebar ➔ Farmer Profit Calculator (`ProfitCalculatorPage.jsx`)**. | *"Now, let’s see the true crown jewel of Aswenna: the Combined Farmer Profit Calculator. This brings together cost, harvest price, and transport logistics into a single decision engine."* |
| **04:20** | Scroll to **Step 5: Vehicle Selection**. Click on the **3D Orbit Model of the DIMO Batta HT2**. Rotate the vehicle 360° on screen. | *"Look at this! The farmer can select their actual vehicle—whether it's a Bajaj three-wheeler, a Mahindra Bolero, or Sri Lanka’s rural favorite: the DIMO Batta HT2. You can even inspect the truck in full interactive 3D!"* |
| **04:45** | Scroll down to the **Market Channel Comparison: Channel A vs. Channel B Shootout**. | *"Now for the million-rupee question: Do you sell to the middleman collector at your farm gate, or do you drive to the Keppetipola Wholesale Economic Centre?"* |
| **05:05** | Hover over the comparison table:  
- Farm Gate Revenue: **Rs 722,400** (Net: Rs 165,486)  
- Economic Centre Revenue: **Rs 3,300,592** (Net: Rs 2,724,022 after fuel & wear)  
- Difference: **+Rs 2,558,536 (+1,546%)**. | *"Look at the math: The collector offers Rs 90 a kilo. At the Economic Centre, wholesale is Rs 448. Even after accounting for 8 trips, 33 liters of diesel, vehicle maintenance wear, and market gate fees, driving to the Economic Centre puts an extra 2.5 MILLION rupees into the farmer’s household! The system proves mathematically that the middleman’s excuse was a myth."* |
| **05:30** | Toggle on the **Leafy Green Diversification Switch** (+5 perches Gotukola). | *"And to solve the 3-month cash drought before harvest, the farmer adds 5 perches of Gotukola along the field border, creating an extra 39,000 rupees in recurring bi-weekly cash flow!"* |

---

### Scene 5: Crop Calendars (05:45 – 06:45)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **05:45** | Navigate to the **Crop Calendar Viewer** or show calendar data in **AdvisoryPage**. | *"Next, let's explore Crop Calendars. The Department of Agriculture and AFACI created world-class visual calendar posters, but they were trapped as static images or paper posters on clinic walls."* |
| **06:05** | Select **Crop:** `Paddy` ➔ **Zone:** `Dry & Intermediate (Irrigated)`. Display the interactive timeline of operations, varieties (e.g. Bg 300, Bg 352), and fertilizer schedules. | *"Aswenna has converted 26 of these posters into verified, interactive digital calendars. Farmers can see exact recommended seed varieties for 3-month or 3.5-month maturity, day-by-day land prep steps, and precise fertilizer top-dressing schedules."* |
| **06:25** | Point out the **Sky Shader Weather Banner** and the **Integrated Pest Management (IPM)** tab. | *"It even shows monthly weather shaders and Integrated Pest Management guides, teaching farmers how to recognize pests like Brown Plant Hopper before they destroy the field."* |

---

### Scene 6: Farm Journey (06:45 – 08:15)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **06:45** | Click on **Sidebar ➔ Farm Journey (Adventure) (`JourneyPage.jsx`)**. | *"Now, what if a new farmer or student wants to understand the entire farming journey from start to finish? That is why we created the Farm Journey—an 11-stage cinematic interactive adventure!"* |
| **07:05** | Step through:  
- **Stage 1 (Choose Crop):** Pick `Tomato`.  
- **Stage 2 (Locate):** Select `Badulla`.  
- **Stage 4 (Prepare Land):** Watch the 3D soil morph. | *"Watch the interactive 3D field at the center. As we select our crop, locate our district, and prepare our land, the 3D ground actually transforms—moving from dry clay into moist, ploughed furrows."* |
| **07:30** | Click through **Stage 6 (Feed)** and **Stage 7 (Water & Weather)**. Trigger the fertilizer and rain particle animations. | *"In Stage 6 and 7, we learn how to feed and water our crops, with real-time particle effects showing irrigation spray and nutrient application."* |
| **07:50** | Advance through **Stage 9 (Harvest)** to **Stage 11 (Summary Scorecard)**. | *"From pest protection to harvesting and market routing, the journey ends with a beautiful executive financial scorecard that can be printed or shared with an agricultural credit officer."* |

---

### Scene 7: Conversational LLM Assistant & Safety Guardrails (08:15 – 09:30)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **08:15** | Open the **AI Conversational Assistant (`ChatPage.tsx`)**. | *"Finally, how do farmers actually communicate with Aswenna? Through our AI Conversational Assistant, built specifically for Sri Lankan smallholders."* |
| **08:35** | Type in Sinhala:  
`"මට හම්බන්තොට තක්කාලි වගා කරන්න කොච්චර වියදමක් යයිද?"`  
*(Or in English: "What will it cost to grow tomato in Hambantota?")*. | *"Farmers can chat naturally in Sinhala or English. But unlike generic chatbots that make up numbers, Aswenna operates under a strict Zero Invented Numbers policy."* |
| **08:55** | Highlight the assistant response showing the exact cost, 80% range, and break-even price. Show the tool calls under the hood. | *"Notice what happened here: The LLM didn't calculate anything in its head. It called our deterministic cost tool, fetched the certified Department of Agriculture model prediction, and explained it in simple language. If the model ever tries to guess a number, our NumberGuard safety filter immediately intercepts it."* |
| **09:15** | Show the **Offline Badge**: Powered by local **Ollama (llama3.1:8b)**. | *"Best of all, this can run 100% offline on a local laptop or agrarian service centre computer without internet connection or expensive cloud subscriptions."* |

---

### Scene 8: Conclusion & Research Impact (09:30 – 10:00)

| Time | Visual on Screen | Voiceover Narration |
|:---|:---|:---|
| **09:30** | Return to the **Aswenna Dashboard Overview**. Pan over the tabs: Calculator, Cost Estimator, Market Prices, Fleet Logistics, and Farm Journey. | *"Aswenna bridges the divide between cutting-edge data science and the hardworking farmers who feed our country. By replacing fear and guesswork with explainable machine learning, transparent logistics, and proven agronomy, we are helping Sri Lankan agriculture step boldly into the future."* |
| **09:50** | Closing title screen:  
**Aswenna (අස්වැන්න) — Agricultural Decision Support System**  
*IT4010 Research Project • Sri Lanka* | *"Thank you for watching, and thank you for supporting the future of Sri Lankan smallholder farmers. Ayubowan!"* |

---

# 5. Frequently Asked Questions (FAQ) for Video Q&A

### Q1: "Why does the Cost in the Profit Calculator look slightly different from the Standalone Cost Estimator?"
**Answer:**  
The Standalone Cost Estimator measures strictly **On-Farm Production Cost** (Labour + Materials + Machinery = ~Rs 545,461).  
The Profit Calculator (Channel B) measures **Total Economic Outlay** including post-harvest logistics (On-Farm Cost + Round-Trip Transport Freight & Gate Fees = ~Rs 560,531). When you switch to Channel A (Farm-Gate Collector), transport is zero and the cost becomes identical!

### Q2: "Why didn't you include harvest yield as an input feature when training the cost model?"
**Answer:**  
Because doing so creates **Target Leakage**! Farmers use this tool *at planning time* before planting. Harvest yield is determined months later by rainfall, pests, and weather. If a model required yield to predict cost, a farmer couldn't use it to plan. Instead, we use an econometric dual-tier scaling formula that adjusts fixed vs. variable harvest costs without leaking data.

### Q3: "Can the Price Forecaster tell me the price in my specific village or district?"
**Answer:**  
No, and we are proud to be honest about that! The Central Bank price bulletins record retail prices aggregated across national urban and economic terminal markets. Our model produces national benchmark prices. Local village variations are captured through our transport logistics module, which calculates the exact distance and fuel required to reach those central markets.

### Q4: "What makes the LLM Agent safe for real farmers?"
**Answer:**  
Our **Zero-Arithmetic Directive** and **NumberGuard Safety Net**. The LLM is prohibited from inventing numbers or doing mental math. All figures are generated by deterministic, frozen Python models, and every answer is verified before being shown to the farmer.

---
*Created for the Aswenna IT4010 Research Demonstration & Video Recording.*
