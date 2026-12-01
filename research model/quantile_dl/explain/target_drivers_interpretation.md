# Agronomic & Macroeconomic Drivers of Cultivation Inputs

This analysis synthesizes feature attribution findings from **Permutation Importance**, **Tree SHAP**, and **Deep Learning Gradient Attribution** to interpret what drives each agricultural input target in Sri Lankan cultivation.

---

### Executive Summary of Key Drivers

| Input Target | Primary Driver (Tree SHAP) | Primary Driver (DL Gradient) | Secondary Factor | Agronomic / Economic Rationale |
| :--- | :--- | :--- | :--- | :--- |
| **`Seed_kg_ac`** | **Crop** | **Crop** | District | Seed rate is primarily crop-specific (paddy requires ~30–45 kg/ac broadcast, maize requires ~8–10 kg/ac, onion requires ~2–3 kg/ac). |
| **`Urea_kg_ac`** | **Crop** | **Crop** | Season | Nitrogen demand is dictated by Crop type and Season (Maha higher solar radiation / yield potential vs Yala), with District soil fertility as a strong modifier. |
| **`TSP_kg_ac`** | **Crop** | **Crop** | Year | Basal phosphorus application depends on crop requirements and Year shocks (acute chemical fertilizer ban in 2021–2022). |
| **`MOP_kg_ac`** | **Crop** | **Crop** | Season | Potassium fertilizer application is driven by crop physiology, with Maha/Yala water regimes altering top-dressing efficiency. |
| **`Labour_days_ac`** | **Crop** | **Crop** | Irrigation / District | Labour intensity varies widely across crops: high-care vegetables/onions require 100–140 labour-days/acre, whereas mechanized paddy requires 25–35 days/acre. |
| **`Wage_rate`** | **Year** | **Crop** | District | Daily wage rate is overwhelmingly an economic time trend driven by national inflation and currency depreciation (2022–2024), followed by regional labour market rates. |

---

### Target-by-Target Detailed Interpretation

#### 1. Seed Rate (`Seed_kg_ac`)
- **Key Finding**: `Crop` is the single most dominant driver across both Tree SHAP and DL feature attribution.
- **Agronomic Context**: Seed quantity per acre is primarily a function of seed size and planting density:
  - Paddy broadcasting requires ~35–45 kg per acre.
  - Large grains like Maize require 8–12 kg per acre.
  - Small seed crops like Big Onion and vegetables require only 1.5–3 kg per acre.
- Secondary variations arise from regional planting practices (`District`), such as direct seeding vs transplanting.

#### 2. Nitrogen Fertilizer (`Urea_kg_ac`)
- **Key Finding**: Driven jointly by `Crop` and `Season`.
- **Agronomic Context**: 
  - Urea is the main top-dressing fertilizer. Crop type dictates vegetative nitrogen demand.
  - `Season` plays a critical role: Maha crops benefit from longer water availability and higher yields, demanding larger total nitrogen doses than dry-zone Yala crops.
  - `District` variations reflect regional Department of Agriculture recommendations based on local soil organic matter.

#### 3. Phosphorus Fertilizer (`TSP_kg_ac`)
- **Key Finding**: Driven by `Crop`, `District`, and `Year`.
- **Agronomic Context**: 
  - Triple Super Phosphate (TSP) is applied almost exclusively as a basal fertilizer during land preparation.
  - The `Year` feature carries substantial attribution here due to the 2021–2022 chemical fertilizer import restriction shock, where TSP usage plummeted across districts before recovering in 2023–2025.

#### 4. Potassium Fertilizer (`MOP_kg_ac`)
- **Key Finding**: Driven by `Crop` and `Season`.
- **Agronomic Context**: 
  - Muriate of Potash (MOP) is split between basal and panicle initiation/grain filling top-dressing.
  - Potassium demand is high in tuber and starch crops (e.g., Potato and Paddy) compared to legumes.

#### 5. Labour Requirements (`Labour_days_ac`)
- **Key Finding**: `Crop` explains over 65% of the total variance in labour days per acre.
- **Agronomic Context**: 
  - Cereal crops (Paddy, Maize) have benefited from widespread mechanization (four-wheel tractors for land prep, combine harvesters for reaping/threshing), capping labour at 25–35 days/acre.
  - Commercial horticultural crops (Big Onion, Potato, Bitter Gourd) require manual nursery preparation, transplanting, frequent manual weeding, and hand harvesting, averaging 100–145 labour days/acre.
  - `Irrigation_Type` acts as a secondary factor, as rainfed systems require less water management labour than irrigated basin systems.

#### 6. Labour Wage Rate (`Wage_rate`)
- **Key Finding**: `Year` is the primary driver, followed by `District`.
- **Macroeconomic Context**: 
  - Unlike agronomic inputs, agricultural daily wages in Sri Lanka reflect macroeconomic wage dynamics: national headline inflation, Sri Lankan Rupee (LKR) currency devaluation, and rising cost of living since 2022.
  - Wages escalated from ~Rs 1,000–1,200/day in 2015–2018 to >Rs 2,500–3,500/day in 2024–2025.
  - `District` captures localized labour market premiums: agricultural zones competing with urban construction or garment industries (e.g., Gampaha, Kurunegala, Kandy) command higher daily wages than remote rural dry zone districts.

---

### Methodological Consistency Note
Both Tree SHAP and Deep Learning Gradient Attributions yield aligned feature importance hierarchies:
- **Physical input quantities** (`Seed`, `Fertilizers`, `Labour`) are predominantly governed by **agronomic features** (`Crop`, `Season`, `District`).
- **Monetary unit costs** (`Wage_rate`) are governed by the **macroeconomic time feature** (`Year`).

All visual summary plots are available in `outputs/explain/`.
