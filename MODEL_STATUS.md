# Deployed model and evidence status

Reviewed 2026-10-27. This record distinguishes runtime inspection from historical
research claims. No retraining or fresh accuracy evaluation was performed.

## Verified artifacts

The cost loader resolves `COC folder/models/best_model_pipeline.pkl`. Inspection
of that local artifact found a `TransformedTargetRegressor`, whose fitted
regressor pipeline has a preprocessing `Pipeline` and an `ExtraTreesRegressor`.
The runtime version string is `extratrees_champion_v2`.

Cost artifact SHA-256:
`b8a4f2768b9fbad3bdda1150adaeced489cd8d1b84c1a9d1a91a4dcdcc29db8c`

The four selected price files were hashed and all matched
`Price folder/veg_price_forecasting/models/frozen/frozen_model_manifest.json`:

| Horizon | Selected artifact | Manifest model |
| --- | --- | --- |
| 1 | `selected_h1_lasso.joblib` | Lasso |
| 4 | `selected_h4_auto_arima.joblib` | AutoARIMA |
| 8 | `selected_h8_catboost.joblib` | CatBoost |
| 12 | `selected_h12_transformer.joblib` | Transformer |

Matching hashes establish file identity against the manifest, not predictive
accuracy or freshness. The reviewed manifest ends training at reporting week 464,
dated 2026-08-25. Runtime serves a precomputed forecast cache when present; this
audit did not validate cache provenance against every model and input revision.

## Uncertainty contracts

| Output | Actual method | Units and limitations |
| --- | --- | --- |
| Unified cost `interval_80` | Normal-quantile multiplicative log-residual interval, regime-specific sigma | LKR/acre, base model before scenario scaling; nominal level is not an empirical coverage guarantee |
| Optimizer cost benchmark | Configurable empirical conformal multipliers | LKR/acre in `interval_low/high`; separate whole-farm interval fields; coverage varies by year |
| Retail price `interval_80` | Category multipliers from frozen calibration metadata | Category-based scale-aware interval; do not infer horizon-specific coverage without evaluation |
| Retail price `interval_95` | Not calibrated in the deployed implementation | Null, with an explanatory note |

The runtime cost sigmas are hardcoded in `COC folder/predict_with_intervals.py`:
0.14495 for 2014–2020, 0.22446 for 2021–2023, 0.14724 for 2024–2025, and 0.17074
otherwise. Exchange rates outside the training range widen sigma by 1.5.
The API also passes expected yield and farm size through separate scenario
equations; these adjustments are not separately calibrated uncertainty models.

## Performance and validation boundaries

- Cost source comments report LOSO MAE LKR 22,822.02 and R² 0.9329. This audit
  confirmed model class and file identity, not reproduction of those metrics.
- Leave-one-year/season-out validation can train on years later than a held-out
  year. It must not automatically be described as forward-only deployment testing.
  Keep it distinct from the optimizer's rolling-origin evaluations.
- `agent/optimizer/config.py` sets `PROFIT_DISPLAY_TIER_A = "reference_only"`,
  `PROFIT_DISPLAY_TIER_B = False`, and `RANKING_VALIDATED = False`.
  Its active ranking reason reports within-district rho 0.24 vs baseline 0.25,
  with difference CI [-0.25, +0.21]. Older README ranking figures must not override
  this active configuration or be combined without matching the experiment.
- The integrated calculator returns illustrative scenarios and no validated
  preferred channel. A retail forecast is a proxy unless a market quote is entered.
- Price horizons use the research reporting index (48 periods/year). Runtime
  target dates currently add seven calendar days per horizon step. Those dates
  are approximate, not an exact mapping of the four-period monthly calendar.
- Shared currency/fuel defaults and leafy-crop yield/cost assumptions are configured
  values, not verified current quotations or validated interventions.
- SHAP attribution is used when available; the inference module contains an
  importance-based fallback. Do not describe every attribution as verified SHAP
  without checking the runtime dependency path.

## Remaining work

Reproduce deployment metrics from the matching artifacts and exact splits;
validate cache freshness/provenance; reconcile price target dates to reporting
periods; review historical calendar transcription and rate units with crop experts;
and validate clean-environment dependency installation. The advice audit is in
`ADVICE_EVIDENCE_AUDIT.md`. None of these checks is implied by a successful build.
