from types import SimpleNamespace
import pandas as pd
import pytest
from profit_engine import api
from agent.engine_tools import estimate_cost
from agent.farmer_dialogue import answer_cost_followup
from agent.llm_agent.tools import normalize_irrigation


@pytest.fixture
def engine(monkeypatch):
    frame = pd.read_csv(api.COC_DIR / 'data/processed/coc_model_ready.csv')
    monkeypatch.setattr(api, 'coc_model_ready_df', frame)
    monkeypatch.setattr(api, 'predict_with_interval_fn', lambda *args, **kwargs: SimpleNamespace(
        predicted_cost=500000, interval_low=400000, interval_high=750000,
        top_drivers=[], model_version='test'))
    return frame


@pytest.mark.parametrize('area', [.5, 1, 2])
def test_agent_and_estimator_use_identical_engine_inputs_and_amounts(engine, area):
    inputs = dict(crop='Potato', district='Badulla', season='Maha', irrigation_type='Irrigated', acreage=area)
    direct = api.predict_cultivation_cost_only(api.CostEstimateRequest(**inputs))
    agent = estimate_cost('Potato', 'Badulla', 'Maha', 'Irrigated', area)
    assert agent['predicted_cost']['economic_cost_lkr'] == direct['total_cost_incl_imputed']
    assert agent['predicted_cost']['cash_cost_lkr'] == direct['total_cost_excl_cash']
    assert agent['interval_low'] == direct['total_cost_interval_80']['low']
    assert agent['interval_high'] == direct['total_cost_interval_80']['high']
    assert agent['engine_inputs'] == direct['engine_inputs']
    assert agent['engine'] == 'cost_estimator'


def test_every_observed_combination_reaches_model_without_calendar(engine):
    for row in engine[['Crop', 'District', 'Season', 'Irrigation_Type']].drop_duplicates().itertuples(index=False):
        data = estimate_cost(row.Crop, row.District, row.Season, row.Irrigation_Type)
        assert data['status'] == 'success', row
        assert data['irrigation_type'] == row.Irrigation_Type


def test_unspecified_is_not_changed_to_irrigated(engine):
    assert normalize_irrigation('Unspecified') == 'Unspecified'
    out = answer_cost_followup('Cost for cabbage in Nuwara Eliya Maha 1 acre unspecified')
    assert out['tool_calls'][0]['name'] == 'estimate_cost'
    assert out['facts'][0]['irrigation_type'] == 'Unspecified'


def test_user_potato_question_asks_season_not_zone(engine):
    query = 'what is the cost to plant potato in badualla irrigated 1 acres'
    out = answer_cost_followup(query)
    assert out['farm_context']['district'] == 'Badulla'
    assert out['answer_status'] == 'needs_details'
    assert 'season' in out['answer']
    assert 'zone' not in out['answer']
    followup = answer_cost_followup('Maha', [query])
    assert followup['validation']['is_valid'], followup['validation']
    assert followup['facts'][0]['engine'] == 'cost_estimator'
    assert followup['facts'][0]['district'] == 'Badulla'


def test_unobserved_combination_provides_real_options(engine):
    out = estimate_cost('Potato', 'Colombo', 'Maha', 'Irrigated')
    assert out['status'] == 'not_observed'
    assert out['district'] == 'Colombo'
    assert out['supported_options']


def test_price_adapter_does_not_invent_missing_interval(monkeypatch):
    from agent.tools import price_tool
    monkeypatch.setattr(price_tool, '_get_forecaster_service', lambda: SimpleNamespace(get_forecast=lambda **kwargs: {
        'point_forecast': 100, 'category': 'unknown', 'unit': 'kg', 'target_date': '2026-09-22',
        'origin_date': '2026-08-25', 'model_used': 'test', 'interval_80': None}))
    data = price_tool.forecast_price('Tomato', 4, horizon_weeks=4)
    assert data['lower_range_lkr'] is None
    assert data['upper_range_lkr'] is None


def test_very_small_area_is_not_silently_increased(engine):
    data = estimate_cost('Potato', 'Badulla', 'Maha', 'Irrigated', .05)
    response = data['engine_response']
    assert response['acreage'] == .05
    assert response['total_harvest_kg'] == pytest.approx(response['yield_per_acre_kg'] * .05, abs=.01)


def test_real_chat_route_keeps_the_model_interval_coverage_grounded(engine):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from profit_engine.assistant_api import router
    app = FastAPI(); app.include_router(router)
    response = TestClient(app).post('/api/agent/chat', json={
        'message': 'Maha', 'history': ['what is the cost to plant potato in badualla irrigated 1 acres']})
    assert response.status_code == 200, response.text
    assert response.json()['facts'][0]['interval_coverage_percent'] == 80
    assert response.json()['facts'][0]['engine'] == 'cost_estimator'


def test_missing_price_history_is_a_gap_not_nan_or_zero():
    import json
    from agent.tools import price_tool  # Registers the price project's import path.
    from backend.inference import ForecasterService
    service = ForecasterService()
    service.vegetables_catalog = [{'name': 'Drumstick', 'category': 'lowland vegetables', 'unit': '1kg'}]
    service.df_long = pd.DataFrame({'product_name': ['Drumstick']*3, 'week_index': [1,2,3],
        'approx_date': ['2026-01-01','2026-01-08','2026-01-15'], 'price_lkr': [100,float('nan'),120]})
    out = service.get_history('Drumstick', 3)
    assert [v['price'] for v in out['history']] == [100,120]
    assert out['missing_observations'] == 1
    json.dumps(out, allow_nan=False)
