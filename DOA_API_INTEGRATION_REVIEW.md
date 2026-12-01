# Department of Agriculture API integration review

The best first integration is the public CROPIX crop, variety, district and season catalogue. It can give Farm Journey and the assistant shared official identifiers and newer reference information. Keep the crop calendars, survey data, cost model and price model in use for the calculations they already support.

The gateway catalogue contained **246 route entries across 19 groups**, of which **102 were explicitly marked public**, when inspected. A public label establishes how the route is listed. The live HTTP checks below establish which examples were accessible from this machine. [Department of Agriculture gateway](https://www.apiweb.doa.gov.lk/) · [Public API catalogue](https://www.apiweb.doa.gov.lk/api-access/public) · [Published catalogue JSON](https://www.apiweb.doa.gov.lk/doa-assets/data/api.json)

## Verified API access and response shapes

The documentation portal is `https://www.apiweb.doa.gov.lk`. The catalogue's copy helper uses `http://data.doa.gov.lk` and prepends `/cropix` to CROPIX paths. The working probes used **`https://data.doa.gov.lk`** directly. SCS and SPMDC have their own prefixes. All probes were read-only GET requests without credentials, and no registration request was submitted.

| Data | Example route on the data host | Observed |
| --- | --- | --- |
| Districts | `/cropix/api/v1/admin-divisions/districts?page=0&size=30` | **200**, 25 districts. Default page size was 10. Stores numeric `id` separately from string `code`. Badulla was ID `22`, code `8-1`. |
| DS divisions | `/cropix/api/v1/admin-divisions/districts/8-1/ds-divisions` | **200**, 10 rows on the first page, 15 total. This route takes the district **code**. |
| Crops | `/cropix/api/v1/crop-details/crops?page=0&size=150` | **200**, 106 records; includes numeric ID, string crop code, taxonomy and nullable agronomic fields. |
| Detailed varieties | `/cropix/api/v1/crop-details/crop-varieties?page=0&size=3` | **200**, 723 total. Includes variety code, maturity, seed requirement and yield fields where populated. |
| Detailed varieties by crop | `/cropix/api/v1/crop-details/crop-varieties/crop/cropId?cropId=03%2F02%2F013` | **200**, 15 Potato varieties. This filter matched the **string crop code**. The tested numeric query `cropId=1` returned an empty list. |
| Lightweight variety list | `/cropix/api/v1/crop-details/crop-varieties/all-crop-varieties` | **200**, 723 rows. Useful for names and crop codes. The detailed route provides planting fields. |
| Agriculture seasons | `/cropix/api/v1/geo-data/agriculture-seasons/all-seasons` | **200**, 54 records. Maha 2026/27 was ID `9`, with dates spanning September 2026 to March 2027. |
| Historical district cultivation | `/cropix/api/v1/historical-district-crop-cultivations/district-cultivation-by-year/cropId/45/districtId/22` | **200** for Potato in Badulla. It returned one year in this lookup, so it cannot establish a trend by itself. Confirm units before displaying the totals. |
| Approved national crop extent | `/cropix/api/v1/crop-look/dashboard/approved/category/1/crop/1/season/9` | **200** for Paddy, but the three totals were null. The approved biweekly route for this season returned **500**. A Yala 2024 biweekly example returned a populated series. |
| SPMDC seed classes | `/spmdc/v1/seasonal-crop-varieties/available-seed-classes` | **403** with and without paging parameters, despite the public catalogue label. The documented sample describes variety and seed class. It provides no evidence of a current quantity, supplier quote or sale price. |
| SCS seed configuration | `/scs/v1/public/basic-data/seed-crop-configurations` | **403** without credentials, despite the public catalogue label. Its documented purpose is classification of crops and seed classes. |
| Crop activities | `/cropix/api/v1/crop/crop-activity` | **403** without credentials, consistent with registered access. Other registered crop management routes were reviewed from documentation. |

[Geography](https://www.apiweb.doa.gov.lk/docs/geographical-structure) · [Crop details](https://www.apiweb.doa.gov.lk/docs/crop-details) · [Seasons](https://www.apiweb.doa.gov.lk/docs/agriculture-season) · [Historical Crop Look](https://www.apiweb.doa.gov.lk/docs/crop-look-historical) · [Approved Crop Look](https://www.apiweb.doa.gov.lk/docs/crop-look-approved) · [SPMDC](https://www.apiweb.doa.gov.lk/docs/spmdc) · [SCS](https://www.apiweb.doa.gov.lk/docs/scs) · [Crop management](https://www.apiweb.doa.gov.lk/docs/crop-management)

List responses used a `payloadDto` array. Some lists included `totalPages`, `number`, `size`, and `last`, while observed non-paged lists used zero pagination totals despite containing records. Some singleton and aggregate endpoints used `payload`. Validate shape and status per endpoint. Keep HTTP error, missing report, empty list, and reported zero distinct.

## Where this improves Aswenna

| Priority | Feature | Integration point and how to use the data |
| --- | --- | --- |
| 1 | **Farm Journey** | Extend the existing calendar flow in `profit_engine/frontend/src/services/calendarLoader.js` with a separate DOA reference for a matched crop and variety. Show official variety name, maturity duration or seed rate when present and applicable. Keep calendar operations and date calculations from `src/data/calendars`. Resolve official district and season IDs separately from Farm Journey's agro-ecological zone. District and DS codes do not identify the field's agro-ecological zone. |
| 1 | **Assistant** | Add a cited DOA lookup to `agent/farmer_knowledge.py` for variety, maturity and seed-rate questions. Resolve crop, variety and units before calculating quantities. A null field falls back to documented local evidence. For example, the tested Potato records included maturity values but had null seed and yield fields in the first page. Keep source and applicability visible when calendar and gateway values differ. |
| 2 | **Optimization and market context** | Add approved or historical Crop Look figures as a separate context panel for crop extent or progress. Start with known crop, district and season IDs and preserve the reported period and geography. Aggregate cultivated area can support research into supply signals. Changing the optimizer's ranking requires backtesting against the existing baseline. |
| 2 | **Planting and protection references** | Request read access to crop activities, stages, pests, diseases and cultivation methods. Assess whether the responses link entries to the correct crop and stage before using them. Use them as reference data when they have sufficient coverage. |
| 3 | **Seed sourcing and statistics** | Ask DOA to clarify the SPMDC/SCS access behavior. Seed class results can enrich variety lookups once verified. Ask whether a separate feed provides actual stock, district or supplier locations and dated prices. The registered agricultural-statistics routes are candidates for production and trade evidence. |

DOA crop codes, numeric IDs and local model names need an explicit crosswalk. The live catalogue labels include `Finger millet`, `Cluster Onion` and `Chilli`, while the app uses names such as `Kurakkan`, `Red Onion` and `Green Chilli`. Review those mappings individually for calendar and survey compatibility. Keep the exact upstream labels and codes in source records.

The inspected catalogue did not identify a direct endpoint for current market quotes, farm-gate prices, current input prices or cost-of-cultivation survey records. Continue to use the existing CBSL forecast, COC estimator and profit calculation in **Plan Your Harvest Sales**. Crop Look extent and production statistics are supplementary context. A variety's `averageYield` may be provided as an unlabeled numeric string. Confirm unit, crop purpose and applicability before it can drive sales or profit.

## First implementation

1. Add a server-side DOA client in the FastAPI backend. Allowlist the observed HTTPS host and the approved read paths. Limit request time and page counts, and keep upstream credentials server-side if registered access is later approved.
2. Cache the crop, variety, district and season tables as a versioned snapshot. A daily refresh is a starting application setting, subject to the department's limits. Retain the last valid snapshot when upstream is unavailable. Record the retrieval time and any upstream data date separately.
3. Normalize just the approved fields. Store official IDs and codes, source links, units, and freshness. Be careful with nested fields such as transient signed image URLs. Omit these from the normalized reference payload. Add source labels to Farm Journey and assistant answers without modifying the calendar JSON.
4. Use Potato/Badulla and one named paddy variety as acceptance cases. Verify full pagination, field-level fallback, units, seasonal ID resolution, alias matching, null/zero distinction and behavior during an outage.

For registered endpoints, use the department's key request process. Ask DOA to confirm the HTTPS host, credential and header format, provisioned routes, rate limits, update cadence, reuse terms, unit definitions, and the exact access requirements for SPMDC/SCS. Confirm whether a separate official farm-gate price, input price or cost-of-cultivation data feed is available. [Registered API catalogue](https://www.apiweb.doa.gov.lk/api-access/registered)
