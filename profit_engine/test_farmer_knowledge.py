import pytest
from agent import farmer_knowledge as kb


def answer(message, history=None):
    return kb.answer_farmer_question(message, history)


def test_kandy_is_a_shortlist_not_suitability_or_default_zone():
    out = answer('I am from Kandy. What is best suited for me?')
    assert out['facts'][0]['suitability_validated'] is False
    assert out['farm_context']['district'] == 'Kandy'
    assert 'zone' not in out['farm_context']
    assert out['facts'][0]['calendar_matches']
    assert all('Kandy' in ' '.join(v['regions']) for v in out['facts'][0]['calendar_matches'])
    assert out['sources']
    assert 'soil/drainage' in out['answer']


def test_hybrid_seed_preserves_printed_range_and_ignores_relay_crop():
    out = answer('How many seed kg for 2 acres of hybrid maize in the dry zone?')
    options = out['facts'][0]['options']
    assert len(options) == 1
    assert options[0]['total_low_kg'] == 10
    assert options[0]['total_high_kg'] == 14
    assert 'gingelly' not in out['answer']


def test_onion_printed_fraction_range_not_stored_midpoint():
    out = answer('Seed needed for 2 acres big onion in the intermediate zone?')
    option = out['facts'][0]['options'][0]
    assert (option['total_low_kg'], option['total_high_kg']) == (5, 6)


def test_seed_methods_are_alternatives_not_added():
    out = answer('How much seed for paddy in the wet zone on 2 acres?')
    assert len(out['facts'][0]['options']) > 1
    assert 'alternatives' in out['answer']


@pytest.mark.parametrize('query', [
    'How much seed for maize on 2 acres?',
    'How much seed for maize in the dry zone?',
    'How much seed for maize in the dry zone on -2 acres?',
])
def test_seed_requires_zone_and_valid_explicit_area(query):
    assert answer(query)['answer_status'] == 'needs_details'


def test_seed_followup_uses_user_details():
    out = answer('2 acres dry zone hybrid', ['How much seed do I need for maize?'])
    assert out['facts'][0]['options'][0]['total_high_kg'] == 14
    out = answer('2 acres, dry zone, hybrid variety', ['How many seed kg do I need for maize?'])
    assert out['tool_calls'][0]['name'] == 'seed_requirements'
    assert out['facts'][0]['options'][0]['total_high_kg'] == 14


def test_hectares_and_missing_crop():
    out = answer('Seed for 1 hectare hybrid maize dry zone?')
    assert out['facts'][0]['options'][0]['total_low_kg'] == pytest.approx(12.355, abs=.001)
    assert answer('How many seed kgs do I need?')['answer_status'] == 'needs_details'


def test_fertilizer_purchase_uses_supplied_prices_once():
    out = answer('Fertilizer for 2 acres: urea 100 kg at LKR 150/kg and TSP 50 kg at Rs 200/kg')
    assert out['facts'][0]['total_lkr'] == 25000
    assert 'not multiplied by acreage again' in out['answer']
    assert not out['sources']  # Farmer quote, not a falsely cited source price.


def test_old_purchase_quote_is_not_reused_as_new_farm_budget():
    out = answer('What will fertilizer cost for maize?', ['urea 100 kg at LKR 150/kg'])
    assert out['tool_calls'][0]['name'] == 'fertilizer_cost_reference'


def test_survey_missing_components_not_zero_and_source_retained(monkeypatch):
    row = dict(Crop='Tomato', District='Kandy', Season='Yala', Irrigation_Type='Irrigated',
               Year_Start='2022', Year_End='2022', Year_Range='2022', Source_File='example.xlsx',
               Source_Sheet='Tomato Kandy', Fertilizer_Urea_Qty='160', Fertilizer_Urea_Price='428',
               Material_Cost='293806', Fertilizer_Cost_Pct_of_Total='.55')
    monkeypatch.setattr(kb, 'surveys', lambda: [row])
    out = answer('Fertilizer cost for 2 acres of irrigated tomato in Kandy Yala?')
    assert out['facts'][0]['recorded_subtotal_lkr'] == 136960
    assert out['facts'][0]['missing'] == ['TSP', 'MOP']
    assert 'not a complete fertilizer bill' in out['answer']
    assert out['sources'][0]['sheet'] == 'Tomato Kandy'


def test_no_cross_district_substitution():
    out = answer('Fertilizer cost for 2 acres irrigated maize in Colombo Maha?')
    assert out['answer_status'] == 'no_evidence'
    assert out['farm_context']['district'] == 'Colombo'


def test_context_zone_cleared_on_district_change():
    ctx = kb.context_from(['maize in Anuradhapura dry zone irrigated 2 acres', 'I am now farming in Kandy'])
    assert 'zone' not in ctx
    assert 'irrigation' not in ctx


def test_original_optimizer_and_unsupported_paths_preserved():
    assert answer('Estimate cost for paddy in Anuradhapura Maha') is None
    assert answer('Reduce urea to improve profit') is None
    assert answer('Which pesticide should I spray on maize?') is None


def test_cited_record_can_be_resolved_and_arbitrary_path_cannot():
    out = answer('Seed for 2 acres hybrid maize dry zone')
    record = kb.source_record(out['sources'][0]['id'])
    assert record['seed_requirement']
    assert kb.source_record('../../secrets') is None


def test_no_calendar_no_invented_answer():
    out = answer('When to plant tomato in wet zone?')
    assert out['answer_status'] == 'no_evidence'


def test_sinhala_keyword_and_english_source_status():
    out = kb.answer_farmer_question('බීජ අවශ්‍යයි බඩඉරිඟු අක්කර 2 වියළි', language='si')
    assert out['answer'].startswith('මෙම මූලාශ්‍ර')
    assert out['tool_calls'][0]['name'] == 'seed_requirements'


def test_price_preserves_missing_interval_and_stale_target(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(kb, 'get_price_service', lambda: SimpleNamespace(get_forecast=lambda **kwargs:
        dict(point_forecast=123.45, unit='kg', origin_date='2020-01-01', target_date='2020-01-29',
             model_used='test frozen model', interval_80=None)))
    out = answer('Predict tomato price in 4 weeks')
    assert out['facts'][0]['interval_80'] is None
    assert 'already in the past' in out['answer']
    assert 'none is invented' in out['answer']
    assert 'national retail' in out['answer']


def test_current_price_is_dated_not_live(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(kb, 'get_price_service', lambda: SimpleNamespace(get_history=lambda **kwargs:
        dict(unit='kg', history=[dict(price=99, date='2020-01-01')])))
    out = answer('What is the current tomato price?', ['Predict tomato price in 4 weeks'])
    assert 'not a verified live price' in out['answer']
    assert 'horizon_weeks' not in out['farm_context']


def test_bad_forecast_horizon_and_unsupported_crop():
    assert answer('Predict tomato price in 3 weeks')['answer_status'] == 'needs_details'
    assert answer('What is paddy price today?')['answer_status'] == 'no_evidence'


def test_seed_quantity_never_routes_as_commodity_seed_price():
    out = answer('How much seed for 1 acre maize hybrid dry zone?')
    assert out['tool_calls'][0]['name'] == 'seed_requirements'


def test_combined_seed_and_fertilizer_request():
    out = answer('Seed and fertilizer for 2 acres hybrid maize dry zone: urea 100 kg at LKR 150/kg')
    assert [c['name'] for c in out['tool_calls']] == ['seed_requirements', 'fertilizer_purchase_budget']
    assert out['facts'][1]['total_lkr'] == 15000


def test_survey_seed_keeps_unit_and_historical_basis(monkeypatch):
    row = dict(Crop='Tomato', District='Kandy', Season='Yala', Irrigation_Type='Irrigated',
               Year_Start='2022', Year_End='2022', Year_Range='2022', Source_File='example.xlsx',
               Source_Sheet='Tomato Kandy', Seed_Quantity='4', Seed_Unit='bags')
    monkeypatch.setattr(kb, 'surveys', lambda: [row])
    out = answer('How many seed kg for 2 acres irrigated tomato Kandy Yala?')
    assert out['facts'][0]['scaled_quantity'] == 8
    assert out['facts'][0]['unit'] == 'bags'
    assert 'not kg' in out['answer']
    assert 'observed survey use' in out['answer']
