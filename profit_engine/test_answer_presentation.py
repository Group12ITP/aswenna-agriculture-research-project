from agent.answer_presentation import present_answer, readable_passage
from agent.farmer_knowledge import answer_farmer_question


def test_seed_answer_leads_with_total_preserves_range_and_qualification():
    data = answer_farmer_question('Seed for 2 acres dry zone hybrid maize?')
    view = present_answer(data)
    assert view['headline'] == '10–14 kg of maize seed'
    assert 'Historical' in view['note']
    assert 'confirm' in view['note'].lower()
    assert 'hybrid_varieties' not in view['summary']
    assert len(view['speech_text']) < len(data['answer'])
    assert data['answer'].startswith('Historical calendar')  # Original evidence is retained.


def test_purchase_total_first_with_exclusions_visible():
    view = present_answer(answer_farmer_question('Fertilizer: urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg'))
    assert view['headline'].startswith('Rs 25,000.00')
    assert len(view['points']) == 2
    assert 'Transport' in view['note']
    assert 'dose' in view['speech_text']


def test_kandy_does_not_turn_shortlist_into_recommendation():
    view = present_answer(answer_farmer_question('What is best suited for me in Kandy?'))
    assert 'zone and water access' in view['summary']
    assert 'not a suitability or profit ranking' in view['note']
    assert 'irrigation' in view['next_step']
    assert 'IM-1' not in view['speech_text']


def test_missing_seed_details_do_not_create_a_quantity():
    view = present_answer(answer_farmer_question('How many seed kg for maize?'))
    assert view['kind'] == 'question'
    assert view['headline'] == 'Which zone is your field in?'
    assert not view['points']


def test_partial_historical_bill_cannot_be_called_full_budget():
    view = present_answer({'answer': 'Original detail', 'answer_status': 'answered',
        'tool_calls': [{'name': 'fertilizer_cost_reference'}], 'farm_context': {'crop': 'Tomato', 'area_acres': 2},
        'facts': [{'recorded_subtotal_lkr': 200, 'components': [], 'missing': ['MOP'], 'area_acres': 2}],
        'sources': [{'year': '2022'}]})
    assert 'subtotal' in view['headline']
    assert '2022' in view['summary']
    assert 'Incomplete bill' in view['note']
    assert 'MOP' in view['speech_text']


def test_archived_price_warning_is_not_hidden_or_omitted_from_audio():
    view = present_answer({'answer': 'The target date is already in the past',
        'tool_calls': [{'name': 'market_price_evidence'}], 'farm_context': {'crop': 'Tomato'},
        'facts': [{'point_forecast': 120, 'unit': 'kg', 'target_date': '2020-01-29', 'origin_date': '2020-01-01', 'interval_80': None}]})
    assert 'archived' in view['headline']
    assert 'target date has passed' in view['speech_text']
    assert 'farm-gate' in view['note']


def test_calendar_dates_read_as_month_names_without_json():
    text = 'Planting window {"month": 9, "week": 3} to {"month": 10, "week": 1}; transcription verified=False.'
    assert readable_passage(text) == 'Planting window September, week 3 to October, week 1.'


def test_unreviewed_sinhala_not_rewritten_in_english():
    text = 'කරුණාකර බෝගය සඳහන් කරන්න.'
    assert present_answer({'answer': text}, 'si')['speech_text'] == text
