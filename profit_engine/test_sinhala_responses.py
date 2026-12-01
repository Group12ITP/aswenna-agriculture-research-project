import pytest
from agent.farmer_knowledge import answer_farmer_question
from agent.farmer_dialogue import answer_cost_followup
from agent.sinhala_responses import bilingual_result


@pytest.mark.parametrize('message,history', [
    ('Seed for 2 acres dry zone hybrid maize?', []),
    ('Fertilizer: urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg', []),
    ('What is best suited for me in Kandy?', []),
    ('How many seed kg for maize?', []),
    ('What will it cost to plant potato Badulla Maha irrigated 1 acre?', []),
    ('How can I optimize this cost?', ['Cost for potato Badulla Maha irrigated 1 acre']),
])
def test_sinhala_is_built_from_facts_and_keeps_validated_numbers(message, history):
    out = answer_cost_followup(message, history) or answer_farmer_question(message, history)
    localized = bilingual_result(out, 'si')
    assert localized['translation_validation']['is_valid'], localized['translation_validation']
    assert localized['answer'] != out['answer']
    assert any('\u0d80' <= c <= '\u0dff' for c in localized['presentation']['headline'])
    assert localized['translations']['en']['answer'] == out['answer']
    assert '[NEEDS NATIVE REVIEW]' not in localized['answer']
    assert localized['facts'] == out['facts']
    assert localized['validation'] == out['validation']


def test_sinhala_purchase_total_and_dose_warning_are_visible_and_spoken():
    original = answer_farmer_question('Fertilizer: urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg')
    out = bilingual_result(original, 'si')
    assert '25,000.00' in out['presentation']['headline']
    assert 'මාත්‍රාවක්' in out['presentation']['note']
    assert 'මාත්‍රාවක්' in out['presentation']['speech_text']


def test_unsupported_language_template_is_honest_instead_of_claiming_translation():
    out = bilingual_result({'answer': 'An unsupported English explanation', 'facts': [], 'tool_calls': [], 'validation': {'is_valid': True}}, 'si')
    assert out['presentation']['kind'] == 'unavailable'
    assert out['translations']['en']['answer'] == 'An unsupported English explanation'


def test_translation_cannot_add_a_new_number(monkeypatch):
    import agent.sinhala_responses as locale
    monkeypatch.setattr(locale, 'render_sinhala', lambda result: {'answer': 'රු 999999', 'presentation': {'speech_text': 'රු 999999'}})
    out = locale.bilingual_result({'answer': 'Rs 25000', 'facts': [], 'tool_calls': []}, 'si')
    assert out['translation_validation']['is_valid'] is False
    assert 'si' not in out['translations']


def test_sinhala_water_and_planning_words_are_recognized():
    from agent.farmer_knowledge import context_from
    from agent.resource_planner import optimization_intent, budget_mentioned
    assert context_from(['වාරි ජලය'])['irrigation'] == 'Irrigated'
    assert context_from(['වාරි ජලය නැහැ'])['irrigation'] == 'Rainfed'
    assert optimization_intent('මෙම වියදම අඩු කරන්නේ කොහොමද?')
    assert budget_mentioned('අයවැය රුපියල් 500000') == 500000


def test_sinhala_restricted_question_retains_the_explicit_dose_boundary():
    out = answer_cost_followup('What insecticide should I spray?')
    si = bilingual_result(out, 'si')
    assert 'මාත්‍රා' in si['presentation']['note']
    assert 'කළ නොහැක' in si['presentation']['note']


def test_sinhala_public_api_delivers_both_languages_with_identical_facts():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from profit_engine.assistant_api import router
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)
    response = client.post('/api/agent/chat', json={'message': 'Fertilizer: urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg', 'language': 'si'})
    assert response.status_code == 200
    data = response.json()
    assert data['facts'][0]['total_lkr'] == 25000
    assert data['answer'] == data['translations']['si']['answer']
    assert '25,000.00' in data['translations']['si']['presentation']['headline']
    assert '25,000.00' in data['translations']['en']['presentation']['headline']
    assert data['translation_validation']['is_valid']
