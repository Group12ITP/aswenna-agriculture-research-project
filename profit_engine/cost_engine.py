"""Shared calculation used by the Cost Estimator screen and agent.

Model amounts come from the COC inference pipeline, never crop-poster economics.
The existing acreage/yield sensitivity remains an explicit scenario assumption.
"""
import math
from functools import lru_cache
from pathlib import Path
import sys
from typing import Optional, Dict, Any
import numpy as np
import pandas as pd
from fastapi import HTTPException

def apply_yield_and_scale_adjustment(
    base_cost_per_acre: float,
    benchmark_yield_kg_ac: float,
    expected_yield_kg_ac: Optional[float],
    acreage: float,
    harvest_cost_share: float = 0.30,
    harvest_elasticity: float = 0.85,
    scale_elasticity: float = -0.06
) -> Dict[str, Any]:
    """
    Dual-Tier Agronomic Cost & Production Modeling:
    1. Base planning cost per acre predicted leak-free by ExtraTrees Champion Regressor.
    2. Variable harvesting and post-harvest handling labor scales with realized/expected yield.
    3. Acreage scale factor models smallholder overhead (0.25-0.5 ac) vs medium-holding efficiencies (2-5 ac).
    """
    bench_yield = max(50.0, float(benchmark_yield_kg_ac))
    actual_yield_per_acre = float(expected_yield_kg_ac) if expected_yield_kg_ac and expected_yield_kg_ac > 0 else bench_yield

    # Yield intensity ratio
    yield_ratio = actual_yield_per_acre / bench_yield
    clipped_ratio = max(0.3, min(3.0, yield_ratio))
    harvest_factor = (1.0 - harvest_cost_share) + harvest_cost_share * (clipped_ratio ** harvest_elasticity)

    # Acreage economies of scale
    safe_acreage = float(acreage)
    scale_factor = (safe_acreage / 1.0) ** scale_elasticity

    adjusted_cost_per_acre = base_cost_per_acre * harvest_factor * scale_factor
    total_cost = adjusted_cost_per_acre * safe_acreage
    total_harvest_kg = actual_yield_per_acre * safe_acreage
    cost_per_kg = total_cost / total_harvest_kg if total_harvest_kg > 0 else 0.0

    return {
        "adjusted_cost_per_acre": round(adjusted_cost_per_acre, 2),
        "total_cost": round(total_cost, 2),
        "yield_per_acre": round(actual_yield_per_acre, 1),
        "total_harvest_kg": round(total_harvest_kg, 1),
        "cost_per_kg": round(cost_per_kg, 2),
        "harvest_factor": round(harvest_factor, 4),
        "scale_factor": round(scale_factor, 4),
        "yield_delta_pct": round((yield_ratio - 1.0) * 100.0, 1),
        "economies_of_scale_pct": round((scale_factor - 1.0) * 100.0, 1)
    }

def get_crop_cost_profile(survey, crop):
    """Shared model inference and DOA crop accounting for both calculator endpoints.

    Component shares are historical allocations, not independently predicted costs.
    Cash ratios follow the optimizer's crop-level median-of-ratios convention.
    """
    if survey is None:
        raise HTTPException(status_code=503, detail="Cost survey data is not loaded.")
    rows = survey[survey['Crop'] == crop]
    if rows.empty:
        raise HTTPException(status_code=422, detail="Crop has no cost survey records.")
    economic = pd.to_numeric(rows['Total_Cost_Incl_Imputed'], errors='coerce')
    economic = economic.where(np.isfinite(economic) & (economic > 0))
    cash = pd.to_numeric(rows['Total_Cost_Excl_Imputed'], errors='coerce') / economic
    cash_ratio = float(cash.where(np.isfinite(cash) & cash.between(0, 1)).median())
    yields = pd.to_numeric(rows['Average_Yield_kg_ac'], errors='coerce')
    benchmark = float(yields.where(np.isfinite(yields) & (yields > 0)).median())
    shares = {}
    for key, column in [('labour', 'Labour_Cost'), ('material', 'Material_Cost'), ('machinery', 'Machinery_Cost')]:
        ratio = pd.to_numeric(rows[column], errors='coerce') / economic
        shares[key] = float(ratio.where(np.isfinite(ratio) & (ratio >= 0)).median())
    share_total = sum(shares.values())
    if not all(math.isfinite(v) for v in [cash_ratio, benchmark, share_total]) or share_total <= 0:
        raise HTTPException(status_code=422, detail="Crop has insufficient valid cost accounting or yield records.")
    profile = {f'{key}_pct': value / share_total * 100 for key, value in shares.items()}
    profile.update(cash_ratio=cash_ratio, benchmark_yield_kg_ac=benchmark)
    return profile


def validate_cost_survey_combination(survey, crop, district, season, irrigation_type):
    """Survey coverage is an inference boundary, not a suitability assessment."""
    if survey is None:
        raise HTTPException(status_code=503, detail="Cost survey data is not loaded.")
    crop_rows = survey[survey['Crop'] == crop]
    districts = sorted(crop_rows['District'].dropna().unique().tolist())
    observed = crop_rows[
        (crop_rows['District'] == district) & (crop_rows['Season'] == season)
        & (crop_rows['Irrigation_Type'] == irrigation_type)]
    if observed.empty:
        options = crop_rows[['District', 'Season', 'Irrigation_Type']].drop_duplicates().to_dict(orient='records')
        raise HTTPException(status_code=422, detail={
            "code": "NOT_OBSERVED",
            "message": "This crop, district, season, and irrigation combination is not observed in the cost survey records. Your location has not been changed. This does not establish agricultural suitability.",
            "supported_options": options,
        })
    return districts



def build_cost_response(req, cost_pred, profile, valid_dists):
    effective_district = req.district
    district_auto_adjusted = False
    cost_model_version = 'extratrees_champion_v2'
    pred_cost_incl_ac = float(cost_pred.predicted_cost)
    interval_80 = {"low": float(cost_pred.interval_low), "high": float(cost_pred.interval_high)}
    top_drivers = cost_pred.top_drivers
    cash_ratio = profile['cash_ratio']
    bench_yield = profile['benchmark_yield_kg_ac']

    # Dual-tier agronomic yield and scale sensitivity
    adj = apply_yield_and_scale_adjustment(
        base_cost_per_acre=pred_cost_incl_ac,
        benchmark_yield_kg_ac=bench_yield,
        expected_yield_kg_ac=req.custom_yield_kg,
        acreage=req.acreage,
        harvest_cost_share=0.30
    )

    adjusted_cost_incl_ac = adj['adjusted_cost_per_acre']
    adjusted_cost_excl_ac = round(adjusted_cost_incl_ac * cash_ratio, 2)
    total_cost_incl = adj['total_cost']
    total_cost_excl = round(total_cost_incl * cash_ratio, 2)

    # Calculate confident, grounded monetary breakdown (Labour + Materials + Machinery = Total Cost)
    labour_val = round(total_cost_incl * (profile['labour_pct'] / 100.0), 2)
    material_val = round(total_cost_incl * (profile['material_pct'] / 100.0), 2)
    machinery_val = round(total_cost_incl - labour_val - material_val, 2)

    return {
        "status": "success",
        "crop": req.crop,
        "district": effective_district,
        "requested_district": req.district,
        "district_auto_adjusted": district_auto_adjusted,
        "valid_districts_for_crop": valid_dists,
        "season": req.season,
        "irrigation_type": req.irrigation_type,
        "acreage": req.acreage,
        "predicted_cost_incl_imputed_per_acre": adjusted_cost_incl_ac,
        "predicted_cost_excl_cash_per_acre": adjusted_cost_excl_ac,
        "base_planning_cost_per_acre": round(pred_cost_incl_ac, 2),
        "total_cost_incl_imputed": total_cost_incl,
        "total_cost_excl_cash": total_cost_excl,
        "yield_per_acre_kg": adj['yield_per_acre'],
        "total_harvest_kg": adj['total_harvest_kg'],
        "cost_per_kg_produced": adj['cost_per_kg'],
        "yield_sensitivity_factor": adj['harvest_factor'],
        "economies_of_scale_factor": adj['scale_factor'],
        "yield_delta_pct": adj['yield_delta_pct'],
        "economies_of_scale_pct": adj['economies_of_scale_pct'],
        "interval_80": interval_80,
        "top_drivers": top_drivers,
        "model_version": getattr(cost_pred, 'model_version', cost_model_version),
        "model_algorithm": "ExtraTreesRegressor (Champion)",
        "historical_benchmark_yield_kg_ac": round(bench_yield, 1),
        "cost_breakdown": [
            {
                "name": "Labour (Hired & Family Operations)",
                "amount_lkr": labour_val,
                "pct": profile['labour_pct'],
                "color": "#f59e0b"
            },
            {
                "name": "Materials & Inputs (Seeds, Fertilizer, Agro-chemicals)",
                "amount_lkr": material_val,
                "pct": profile['material_pct'],
                "color": "#10b981"
            },
            {
                "name": "Machinery & Equipment Hire (Tractors, Threshers, Power)",
                "amount_lkr": machinery_val,
                "pct": profile['machinery_pct'],
                "color": "#8b5cf6"
            }
        ]
    }


def predict_with_runtime(req, survey, predictor):
    if predictor is None:
        raise HTTPException(status_code=503, detail='Cost prediction model is not loaded.')
    valid = validate_cost_survey_combination(survey, req.crop, req.district, req.season, req.irrigation_type)
    profile = get_crop_cost_profile(survey, req.crop)
    features = dict(District=req.district, Crop=req.crop, Season=req.season,
        Irrigation_Type=req.irrigation_type, Year_Start=req.year_start,
        USD_LKR_Rate=req.usd_lkr_rate, Prev_Season_Total_Cost_Incl_Imputed=np.nan)
    try:
        prediction = predictor(features, confidence=0.80)
        values = [float(prediction.predicted_cost), float(prediction.interval_low), float(prediction.interval_high)]
        if not all(math.isfinite(v) and v > 0 for v in values) or not values[1] <= values[0] <= values[2]:
            raise ValueError('Invalid model amount or interval')
    except Exception as error:
        raise HTTPException(status_code=503, detail='Cost prediction is unavailable. Please retry later.') from error
    response = build_cost_response(req, prediction, profile, valid)
    # Preserve the original model point for reusing this prediction at other
    # plot sizes. Rounding before the acreage transform can drift on large farms.
    response['base_planning_cost_per_acre_unrounded'] = values[0]
    # Use the unrounded scenario factor for transformed ranges, matching the
    # same adjustment function used for the model point estimate.
    low = apply_yield_and_scale_adjustment(float(prediction.interval_low), profile['benchmark_yield_kg_ac'], req.custom_yield_kg, req.acreage)['total_cost']
    high = apply_yield_and_scale_adjustment(float(prediction.interval_high), profile['benchmark_yield_kg_ac'], req.custom_yield_kg, req.acreage)['total_cost']
    response['total_cost_interval_80'] = {'low': low, 'high': high}
    response['interval_80_basis'] = 'Base model per-acre interval; total_cost_interval_80 applies the same acreage/yield scenario as the total.'
    response['engine_inputs'] = {'year_start': req.year_start, 'usd_lkr_rate': req.usd_lkr_rate,
        'acreage': req.acreage, 'custom_yield_kg': req.custom_yield_kg}
    response['engine'] = 'cost_estimator'
    response['confidence_level'] = 0.80
    response['interval_coverage_percent'] = 80
    response['sensitivity_note'] = 'Acreage/yield adjustments are existing calculator scenario assumptions, not validated causal savings.'
    return response


@lru_cache(maxsize=1)
def local_runtime():
    coc = Path(__file__).resolve().parents[1] / 'COC folder'
    for folder in [coc, coc / 'scripts']:
        if str(folder) not in sys.path: sys.path.insert(0, str(folder))
    from predict_with_intervals import predict_with_interval
    return pd.read_csv(coc / 'data/processed/coc_model_ready.csv'), predict_with_interval


def predict_for_agent(req):
    # Reuse initialized app dependencies; standalone research callers use the
    # same model file and shared calculation without mutating API globals.
    from profit_engine import api
    if api.coc_model_ready_df is not None and api.predict_with_interval_fn is not None:
        return predict_with_runtime(req, api.coc_model_ready_df, api.predict_with_interval_fn)
    survey, predictor = local_runtime()
    return predict_with_runtime(req, survey, predictor)

