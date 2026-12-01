# Farmer-facing advice and survey coverage audit

Date: 2026-10-27. Scope: integrated cost estimator, farm journey, and unified
cost/profit/benchmark API coverage guards. This is a repository evidence audit,
not independent agronomic validation of the historical source posters.

| Finding | Evidence reviewed | Action |
| --- | --- | --- |
| Fertilizer savings of 15%; irrigation cost increment of LKR 18,000–35,000 and 28% yield consistency gain | Hardcoded UI text; model uses survey categories, not intervention trials | Removed quantitative claims and causal promises |
| Preparation determines 80% of root development and saves 30% of water | Hardcoded stage text without a linked experiment | Removed |
| Water stress causes up to 50% loss; universal water withholding schedule and weekly volumes | Hardcoded stage defaults, not a field water model | Removed prescriptions and volume estimates; show data limitations |
| Invented cultivar names, seed rates, resistance claims and fixed 2027 harvest dates | UI fallbacks, absent from selected calendar entries | Removed; missing entries display unavailable |
| Variety kg/acre converted to tonnes using divisor 400 | Stage 5 conversion | Corrected divisor to 1000 |
| Fertilizer fallback schedule and compost quantity applied across crops | Hardcoded Stage 6 defaults | Removed; retain selected calendar schedule only |
| Pesticide doses and treatment thresholds in a canonical UI dictionary | Dictionary entries lacked linked crop-specific source evidence | Removed dictionary; retain pest names from selected calendar with management data gaps |
| Onion curing and maturity instructions used for other crops | Generic fallbacks in harvest and summary screens | Removed; replace with crop-specific confirmation prompts |
| Manufactured scouting dates and water-withholding events exported to ICS | Summary generated offsets independent of calendar entries | Export dated plan operations only; omit invalid/unknown dates; fix all-day event end dates |
| Generic 90–105-day harvest and unknown fertilizer timing set to planting date | Journey planner fallbacks | No invented harvest dates; unresolved fertilizer timing stays null |
| Survey coverage described as field certification or non-recommended regions | UI district labels and hardcoded backend map | Cost labels now describe survey coverage; backend validation reads actual survey combinations |
| Unsupported districts silently replaced | Unified cost and advisory handlers | HTTP 422 NOT_OBSERVED with observed options; original location remains unchanged |

## Evidence boundaries and remaining review

- Calendar records preserve `source_file`, `source_year`, and tile references.
  `DATA_AUDIT.md` documents extraction coverage. Those records support historical
  reference attribution, not present-day field certification or intervention effects.
- Source-poster transcription, fertilizer rates/units, scenario selection, and
  translated names still need crop-expert review. Retained calendar values have
  not been independently validated by this change.
- Historical weather icons are seasonal calendar context, not a live weather
  forecast. No meteorological or soil-moisture model was added.
- The audit does not cover every marketing sentence on the landing page, model
  registry, or standalone legacy frontends. Those remain outside this pass.
- Frontend district catalogs still filter displayed choices. The unified backend
  is authoritative for crop/district/season/irrigation coverage; lack of survey
  observations does not establish agricultural unsuitability.
