"""Regression checks without loading trained models or running startup hooks."""
from types import SimpleNamespace

import pandas as pd
import pytest
from fastapi import HTTPException

from profit_engine import api


@pytest.fixture
def services(monkeypatch):
    survey = pd.read_csv(api.COC_DIR / 'data' / 'processed' / 'coc_model_ready.csv')
    monkeypatch.setattr(api, 'coc_model_ready_df', survey)
    monkeypatch.setattr(api, 'predict_with_interval_fn', lambda *args, **kwargs: SimpleNamespace(
        predicted_cost=500000, interval_low=400000, interval_high=750000,
        top_drivers=[], model_version='test'))
    monkeypatch.setattr(api, 'joined_df', pd.read_csv(api.PROFIT_DIR / 'joined_cost_price.csv'))
    for attr, name in [('distances_df', 'district_distances.csv'), ('vehicles_df', 'vehicles.csv')]:
        monkeypatch.setattr(api, attr, pd.read_csv(api.PROFIT_DIR / name))
    monkeypatch.setattr(api, 'forecaster_service', SimpleNamespace(get_forecast=lambda **kwargs: {
        'point_forecast': 150, 'last_observed_price': 140, 'model_used': 'test'}))
    return survey


@pytest.mark.parametrize('acreage,yield_kg', [(1, None), (2, 9000), (0.5, 4000)])
def test_calculators_agree_on_production_costs(services, acreage, yield_kg):
    inputs = dict(crop='Tomato', district='Badulla', season='Maha',
                  acreage=acreage, custom_yield_kg=yield_kg)
    cost = api.predict_cultivation_cost_only(api.CostEstimateRequest(**inputs))
    advisory = api.predict_farmer_advisory(api.AdvisoryRequest(**inputs, enable_leafy=False))
    combined = advisory['cost_prediction']
    for field in ['total_cost_incl_imputed', 'total_cost_excl_cash']:
        assert cost[field] == combined[field]
    assert cost['yield_per_acre_kg'] == advisory['production_and_logistics']['yield_kg_per_acre']
    assert cost['cost_per_kg_produced'] == combined['cost_per_kg_produced']
    rows = services[services.Crop == 'Tomato']
    ratio = (rows.Total_Cost_Excl_Imputed / rows.Total_Cost_Incl_Imputed).median()
    assert cost['total_cost_excl_cash'] == round(cost['total_cost_incl_imputed'] * ratio, 2)
    assert sum(part['amount_lkr'] for part in cost['cost_breakdown']) == pytest.approx(cost['total_cost_incl_imputed'])


@pytest.mark.parametrize('endpoint,request_type', [
    (api.predict_cultivation_cost_only, api.CostEstimateRequest),
    (api.predict_farmer_advisory, api.AdvisoryRequest),
])
def test_failed_inference_is_not_reported_as_prediction(services, monkeypatch, endpoint, request_type):
    def fail(*args, **kwargs):
        raise RuntimeError('model unavailable')
    monkeypatch.setattr(api, 'predict_with_interval_fn', fail)
    with pytest.raises(HTTPException) as error:
        endpoint(request_type(enable_leafy=False))
    assert error.value.status_code == 503


def test_all_survey_profiles_are_valid(services):
    for crop in services.Crop.unique():
        profile = api.get_crop_cost_profile(crop)
        assert 0 < profile['cash_ratio'] <= 1
        assert profile['benchmark_yield_kg_ac'] > 0
        assert sum(profile[key] for key in ['labour_pct', 'material_pct', 'machinery_pct']) == pytest.approx(100)


def test_retail_proxy_is_not_a_validated_recommendation(services, monkeypatch):
    monkeypatch.setattr(api, 'forecaster_service', SimpleNamespace(get_forecast=lambda **kwargs: {
        'point_forecast': 150, 'origin_date': '2020-01-01', 'target_date': '2020-02-01'}))
    result = api.predict_farmer_advisory(api.AdvisoryRequest(enable_leafy=False))
    assert result['evidence']['uses_retail_proxy'] is True
    assert result['evidence']['forecast_stale'] is True
    assert result['price_forecast']['price_basis'] == 'retail'
    assert result['channel_decision']['preferred_channel'] is None
    assert result['channel_decision']['recommendation_validated'] is False
    assert result['profit_trajectory_weeks'] == []


def test_market_quote_drives_revenue_without_changing_retail_forecast(services):
    result = api.predict_farmer_advisory(api.AdvisoryRequest(
        enable_leafy=False, custom_market_price=75))
    market = result['channel_b_market']
    assert result['price_forecast']['point_forecast_lkr_kg'] == 150
    assert market['price_basis'] == 'user_quote'
    assert result['evidence']['uses_retail_proxy'] is False
    assert market['gross_revenue_nominal_lkr'] == pytest.approx(
        market['effective_market_yield_kg'] * 75, abs=5)


def test_journey_harvest_uses_calendar_yield_and_matching_retail_forecast(services, monkeypatch):
    monkeypatch.setattr(api, 'forecaster_service', SimpleNamespace(
        get_vegetables=lambda: [{'name': 'Tomato No1.', 'unit': '1kg'}],
        get_forecast=lambda **kwargs: {
            'point_forecast': 200,
            'target_date': f"2099-01-{kwargs['horizon']:02}",
            'origin_date': '2098-12-01',
        }))
    request = api.HarvestSalesRequest(acreage=2, custom_yield_kg=6000,
        harvest_start='2099-01-04', harvest_end='2099-01-09')
    result = api.predict_harvest_sales(request)
    assert result['forecast']['matches_harvest_window'] is True
    assert result['forecast']['target_date'] == '2099-01-04'
    assert result['sale_price']['basis'] == 'retail_proxy'
    assert result['cost']['total_harvest_kg'] == 12000
    assert result['profit']['gross_revenue_lkr'] == 2400000
    assert result['profit']['net_profit_lkr'] == pytest.approx(
        2400000 - result['cost']['total_cost_incl_imputed'])


def test_journey_excludes_stale_forecast_from_sales(services, monkeypatch):
    monkeypatch.setattr(api, 'forecaster_service', SimpleNamespace(
        get_vegetables=lambda: [{'name': 'Tomato No1.', 'unit': '1kg'}],
        get_forecast=lambda **kwargs: {'point_forecast': 9999, 'target_date': '2020-01-04'}))
    result = api.predict_harvest_sales(api.HarvestSalesRequest(
        harvest_start='2020-01-01', harvest_end='2020-01-31'))
    assert result['forecast']['stale'] is True
    assert result['forecast']['matches_harvest_window'] is False
    assert result['sale_price'] == {'basis': 'historical_farm_gate', 'price_lkr_kg': 245.0, 'reference_year': 2024}
    assert result['profit']['gross_revenue_lkr'] == pytest.approx(result['cost']['total_harvest_kg'] * 245)


def test_journey_potato_uses_matching_survey_price_without_retail_model(services, monkeypatch):
    monkeypatch.setattr(api, 'forecaster_service', None)
    result = api.predict_harvest_sales(api.HarvestSalesRequest(crop='Potato', custom_yield_kg=6000))
    assert result['forecast'] is None
    assert result['sale_price'] == {'basis': 'historical_farm_gate', 'price_lkr_kg': 223.0, 'reference_year': 2024}
    assert result['profit']['gross_revenue_lkr'] == 1338000


def test_failed_price_inference_has_no_synthetic_fallback(services, monkeypatch):
    def fail(**kwargs):
        raise RuntimeError('price model unavailable')
    monkeypatch.setattr(api, 'forecaster_service', SimpleNamespace(get_forecast=fail))
    with pytest.raises(HTTPException) as error:
        api.predict_farmer_advisory(api.AdvisoryRequest(enable_leafy=False))
    assert error.value.status_code == 503


def test_benchmark_endpoint_rejects_unobserved_combination(services, monkeypatch):
    def unexpected(_):
        pytest.fail('Unobserved combination must not invoke model')
    monkeypatch.setattr(api, 'run_cost_benchmark', unexpected)
    with pytest.raises(HTTPException) as error:
        api.benchmark_reported_cost(api.BenchmarkRequest(crop='Tomato', district='Jaffna',
            season='Maha', irrigation_type='Irrigated', reported_cost=500000))
    assert error.value.status_code == 422


def test_benchmark_endpoint_preserves_tool_output(services, monkeypatch):
    row = services.iloc[0]
    captured = {}
    def run(arguments):
        captured.update(arguments)
        return dict(status='success', interval_unit='LKR/acre', classification='inside')
    monkeypatch.setattr(api, 'run_cost_benchmark', run)
    result = api.benchmark_reported_cost(api.BenchmarkRequest(crop=row.Crop, district=row.District,
        season=row.Season, irrigation_type=row.Irrigation_Type, reported_cost=500000, area_acres=2))
    assert result['classification'] == 'inside'
    assert captured['area_acres'] == 2
    assert captured['reported_cost'] == 500000


@pytest.mark.parametrize('endpoint,request_type', [
    (api.predict_cultivation_cost_only, api.CostEstimateRequest),
    (api.predict_farmer_advisory, api.AdvisoryRequest),
])
def test_unobserved_location_is_never_silently_changed(services, monkeypatch, endpoint, request_type):
    def unexpected(*args, **kwargs):
        pytest.fail('Unobserved location must not invoke inference')
    monkeypatch.setattr(api, 'predict_with_interval_fn', unexpected)
    with pytest.raises(HTTPException) as error:
        endpoint(request_type(crop='Tomato', district='Jaffna'))
    assert error.value.status_code == 422
    assert error.value.detail['code'] == 'NOT_OBSERVED'
    assert 'not been changed' in error.value.detail['message']
    assert error.value.detail['supported_options']


def test_survey_guard_checks_season_and_irrigation_not_just_district(services):
    with pytest.raises(HTTPException) as error:
        api.validate_cost_survey_combination('Tomato', 'Badulla', 'NotASeason', 'Irrigated')
    assert error.value.status_code == 422
