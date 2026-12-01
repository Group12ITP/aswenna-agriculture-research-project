"""Adapters to the same COC engine used by the application estimator."""
from fastapi import HTTPException
from agent.tools.normalizer import to_cost_crop, normalize_district, normalize_season


def estimate_cost(crop, district, season, irrigation='Irrigated', area_acres=1.0,
                  reference_year=2025, usd_lkr_rate=310.0):
    from profit_engine.api import CostEstimateRequest
    from profit_engine.cost_engine import predict_for_agent
    canonical = to_cost_crop(crop)
    if canonical is None:
        return {'status': 'not_supported', 'crop': crop, 'message': 'This crop is not supported by the cost model.'}
    req = CostEstimateRequest(crop=canonical, district=normalize_district(district) or district,
        season=normalize_season(season) or season, irrigation_type=irrigation,
        acreage=area_acres, year_start=reference_year, usd_lkr_rate=usd_lkr_rate)
    try:
        engine = predict_for_agent(req)
    except HTTPException as error:
        if error.status_code != 422: raise
        detail = error.detail if isinstance(error.detail, dict) else {'message': error.detail}
        return {'status': 'not_observed', 'crop': canonical, 'district': req.district,
                'season': req.season, 'irrigation_type': irrigation,
                'reason': detail.get('message'), 'supported_options': detail.get('supported_options', []),
                'source': 'Cost Estimator survey coverage; no district substituted.'}
    interval = engine['total_cost_interval_80']
    return {'status': 'success', 'crop': engine['crop'], 'district': engine['district'],
        'season': engine['season'], 'irrigation_type': engine['irrigation_type'], 'area_acres': engine['acreage'],
        'predicted_cost': {'economic_cost_lkr': engine['total_cost_incl_imputed'],
            'economic_cost_per_acre_lkr': engine['predicted_cost_incl_imputed_per_acre'],
            'cash_cost_lkr': engine['total_cost_excl_cash'],
            'cash_cost_per_acre_lkr': engine['predicted_cost_excl_cash_per_acre']},
        'interval_low': interval['low'], 'interval_high': interval['high'],
        'engine': 'cost_estimator', 'model_version': engine['model_version'],
        'interval_coverage_percent': engine['interval_coverage_percent'],
        'engine_inputs': engine['engine_inputs'], 'engine_response': engine,
        'source': 'COC ExtraTrees prediction engine; same calculation as /api/cost/predict',
        'sensitivity_note': engine['sensitivity_note']}
