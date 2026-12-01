# Separate-plot land and budget planner

Implemented 2026-10-28 in the app-facing `/api/agent/chat` route. After a cost
estimate, ask **“How can I optimize this cost?”**, or use **Compare ways to use
this budget**. The action fills an editable follow-up; sending remains explicit.

The agent keeps explicit farm details from the last six user messages and asks
for missing district, season, irrigation and area. With an original crop it
recalculates that plan using the same cost inputs and uses its **cash estimate**
as the default whole-farm cash budget. An explicit `cash budget Rs 500000`
overrides that ceiling. `economic budget` uses full economic cost instead.
Cash and economic budgets are not interchangeable.

## What is optimized

- Separate crop plots within the same district, season and recorded irrigation.
- At most three distinct crops, using increments of **5% of the available land**.
- Total selected cash/economic point cost must not exceed the chosen budget.
- Each selected crop occupies at least one increment. Unplanted land is allowed
  and shown. `Use all my land` restricts the search to full-land allocations.
- Naming multiple crops in the optimization request restricts the candidate
  set to those crops. A two-crop request searches up to two crops.
- The engine returns the best single-crop, two-crop and three-crop plans when
  supported and feasible. Diversification is not forced to outperform a single
  crop, and no numerical risk-reduction claim is made.

The search enumerates all allocations in this bounded grid. Its objective is
the sum of each crop's **historical annual margin reference per acre × allocated
acres**. This is an optimum only for the declared candidate set, grid, objective
and constraints. It is not an unconstrained or validated optimum for a real farm.

`agent/resource_planner.py` handles arithmetic; the language model does not
calculate allocations or money. The public route also applies the existing
number guard. Failed numerical validation is not returned as a successful answer.

## Cost consistency

Each eligible crop uses the existing COC engine with the same reference year
and exchange-rate inputs as the original estimate (defaults: 2025 and 310).
Plot costs use the shared `build_cost_response` and crop cash-accounting profile,
including the calculator's existing acreage sensitivity. One-acre model results
are reused across plot sizes with the original unrounded model point, avoiding
rounding drift before the acreage transform. Parity tests check representative
plot sizes against the actual estimator.

No input-sharing discount or yield bonus is assumed. Budget feasibility uses
**point estimates**. It is not a guarantee, and the system does not sum per-crop
intervals into a purported joint confidence interval. Year and exchange-rate
defaults are model inputs, not verified current economic conditions.

## Historical evidence and its limits

The bundled comparable Maha examples contain annual aggregate records with
`Year_Start` 2023 and 2024. Both years are required for every candidate. This
fixed common window avoids comparing crops from unrelated nominal-price years.
For each year, margin is calculated within each matched survey row as
`Average_Yield_kg_ac × Price_of_Produce − Total_Cost_Incl_Imputed`.
Multiple records within a year are reduced to a median; the two annual medians
then form the crop reference. The interface links the underlying source records.

These are **two annual aggregates, not two independent farms**, and do not
validate a future-profit ranking. A scaled mixture of historical crop margins
is not an observed or predicted mixed-farm profit. No data coverage threshold
here establishes statistical reliability. Missing years or unsupported irrigation
combinations are excluded and reported; another district is never substituted.

The engine does not optimize physical water volumes, labour calendars, equipment
capacity, crop compatibility, rotation, soil suitability or market access.
Same-row intercropping is not supported. Farmer and officer review remain needed.
Current buyer quotes, defensible crop-specific expected yields, resource-use
coefficients, agronomic eligibility and held-out/field evaluation are still needed
before describing this as **maximizing future farm profit**.

## Verification

`profit_engine/test_resource_planner.py` checks the allocation result against an
independent exhaustive oracle, land/budget constraints, full-land use, cash versus
economic accounting, nonpositive references, missing details, resets, follow-ups,
crop restrictions, actual shared-engine quotes and numerical validation.
`scripts/evaluate_resource_planner.py` runs real-data examples; these are
integration checks, not independent agronomic or profit-model validation.
