# Department of Agriculture APIs used in Aswenna

Aswenna reads public CROPIX reference data through its FastAPI backend. Farm Journey shows these references in expandable panels, and the assistant can answer explicit DOA variety questions with a source link. [Public API catalogue](https://www.apiweb.doa.gov.lk/api-access/public)

| Public DOA GET route | What Aswenna reads | Where it appears |
| --- | --- | --- |
| `/cropix/api/v1/crop-details/crops` | Official crop name, numeric ID and string crop code | Resolves the crop for Farm Journey’s variety and district record lookups and the assistant’s DOA variety lookup. [Crop details](https://www.apiweb.doa.gov.lk/docs/crop-details) |
| `/cropix/api/v1/crop-details/crop-varieties/crop/cropId?cropId=<code>` | Variety name and code, published maturity text, bearing period in days and seed requirement with its original unit when provided | **Farm Journey → Planting & Seeds → DOA variety reference**. The assistant uses the same data for explicit official variety, maturity and seed reference questions. [Crop details](https://www.apiweb.doa.gov.lk/docs/crop-details) |
| `/cropix/api/v1/admin-divisions/districts` | District name, code and numeric ID | **Farm Journey → Plan Season → DOA season and district records**. The numeric ID also resolves district cultivation records. [Geographical structure](https://www.apiweb.doa.gov.lk/docs/geographical-structure) |
| `/cropix/api/v1/geo-data/agriculture-seasons/all-seasons` | Official season label and date range, matched by season and planting year | **Farm Journey → Plan Season → DOA season and district records**. The date range is reference context alongside the crop-specific calendar. [Agriculture seasons](https://www.apiweb.doa.gov.lk/docs/agriculture-season) |
| `/cropix/api/v1/historical-district-crop-cultivations/district-cultivation-by-year/cropId/<id>/districtId/<id>` | Years with historical records for the exact crop and district | **Farm Journey → Plan Season → DOA season and district records → District cultivation records**. This lookup shows record coverage. Cultivation totals need confirmed units before display or modeling. [Historical Crop Look](https://www.apiweb.doa.gov.lk/docs/crop-look-historical) |

All routes above use `https://data.doa.gov.lk` without credentials. Farm Journey calls the local endpoints `/api/doa/planning`, `/api/doa/varieties` and `/api/doa/cultivation-history`. The assistant calls the same backend variety lookup internally. Only public catalogue identifiers and lookup parameters go to DOA. Farm acreage, planting dates and chat messages stay within Aswenna’s existing flows.

The backend refreshes each snapshot on demand after 24 hours and reuses the last successful copy if refresh fails. The panels show retrieval dates and identify older data. Retrieval date describes when Aswenna fetched the data. It does not establish when DOA last changed a record. A gateway or matching failure leaves the existing calendar and planning tools usable.

The Cost Estimator, Market Price Predictor, Profit Calculator, Harvest Sales, and split-plot optimizer continue using the existing inputs and engines. The DOA references are supplementary. Seed class endpoints remain deferred after unauthenticated 403 responses in the gateway review. No registered endpoints are used. [Gateway inspection and access findings](DOA_API_INTEGRATION_REVIEW.md)

To try the integration, select **Potato** and **Badulla** in Farm Journey and open both DOA panels. In the assistant, ask **“What does the DOA list for the Hilstar potato variety?”** or **“What is the official seed requirement for Paddy Bg 360?”**
