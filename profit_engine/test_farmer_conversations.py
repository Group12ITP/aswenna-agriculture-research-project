import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from agent.farmer_knowledge import context_from, answer_farmer_question
from agent.farmer_dialogue import answer_cost_followup
from agent.conversation_fields import area_mentioned


@pytest.mark.parametrize('text,expected', [
    ('Actually, half an acre', .5), ('one and a half acres', 1.5),
    ('two acres', 2), ('a quarter of an acre', .25), ('3/4 acre', .75),
    ('1 1/2 acres', 1.5), ('not 2 acres, actually 1/2 acre', .5),
    ('half a hectare', 1.23552690735), ('අක්කර 2', 2), ('2 අක්කර', 2),
    ('1/0 acre', 0), ('-2 acres', -2),
])
def test_explicit_area_corrections(text, expected):
    assert area_mentioned(text) == pytest.approx(expected)


def test_negated_names_and_water_access():
    ctx = context_from(['maize Anuradhapura dry irrigated 2 acres', 'Not Anuradhapura, I am in Kandy; no irrigation'])
    assert ctx['district'] == 'Kandy'
    assert ctx['irrigation'] == 'Rainfed'
    assert 'zone' not in ctx
    assert context_from(['not rainfed, irrigated'])['irrigation'] == 'Irrigated'


def test_seed_second_correction_keeps_original_topic():
    out = answer_farmer_question('Actually half an acre', ['How many seed kg for maize?', '2 acres, dry zone, hybrid variety'])
    assert out['facts'][0]['options'][0]['total_low_kg'] == 2.5
    assert out['facts'][0]['options'][0]['total_high_kg'] == 3.5


def test_method_correction_does_not_leave_old_selector():
    out = answer_farmer_question('Not hybrid, open pollinated', ['Seed for maize dry zone on 2 acres hybrid'])
    assert all(o['total_low_kg'] == 16 for o in out['facts'][0]['options'])


def test_reset_clears_values_and_topic():
    out = answer_cost_followup('Start over, new farm', ['Seed for maize dry zone 2 acres'])
    assert out['farm_context'] == {}
    assert out['answer_status'] == 'needs_details'


def test_negation_without_replacement_clears_old_values():
    ctx = context_from(['maize Kandy dry irrigated 2 acres hybrid', 'Not Kandy. Not irrigated. Not 2 acres.'])
    assert 'district' not in ctx
    assert 'irrigation' not in ctx
    assert ctx['area_acres'] == 0


def test_explicit_crop_alternatives_ask_instead_of_pick():
    out = answer_cost_followup('Seed for maize or paddy on 2 acres dry zone')
    assert out['answer_status'] == 'needs_details'
    assert 'Which crop' in out['answer']


def test_cost_followup_forwards_corrected_area_and_keeps_guard(monkeypatch):
    from agent.llm_agent import tools, template_engine, number_guard
    captured = {}
    def execute(name, args):
        captured.update(name=name, args=args)
        return {'status': 'success', 'amount': 500}
    monkeypatch.setattr(tools, 'execute_tool', execute)
    monkeypatch.setattr(template_engine, 'render_fallback_from_tool', lambda *args, **kwargs: 'Cost Rs 500')
    def validate(*args, **kwargs):
        captured['guard_ran'] = True
        return SimpleNamespace(to_dict=lambda: {'is_valid': True})
    monkeypatch.setattr(number_guard.NumberGuard, 'validate', validate)
    out = answer_cost_followup('Actually half an acre', ['Cost for paddy in Anuradhapura Maha irrigated 2 acres?'])
    assert captured['args']['area_acres'] == .5
    assert captured['args']['district'] == 'Anuradhapura'
    assert captured['guard_ran'] is True
    assert out['farm_context']['area_acres'] == .5


def test_cost_does_not_silently_default_missing_farm_details():
    out = answer_cost_followup('What will cultivation cost?', ['Seed for maize dry zone half an acre'])
    assert out['answer_status'] == 'needs_details'
    assert 'district' in out['answer']
    assert 'season' in out['answer']
    assert 'irrigation' in out['answer']


def test_new_safety_topic_never_inherits_old_cost_intent():
    out = answer_cost_followup('What insecticide should I spray?', ['Cost for paddy Anuradhapura Maha?'])
    assert out['tool_calls'][0]['name'] == 'explain_limits'


def test_benchmark_spending_basis_is_required():
    out = answer_cost_followup('I spent Rs 150000, is that high?', ['paddy Anuradhapura Maha irrigated 2 acres'])
    assert out['answer_status'] == 'needs_details'
    assert 'per-acre' in out['answer']


def test_comparison_followup_and_guard_with_real_tools():
    out = answer_cost_followup('Matale Maha', ['Compare cropping options'])
    assert out['tool_calls'][0]['name'] == 'compare_scenarios'
    assert out['validation']['is_valid'] is True
    assert 'per-acre' in out['answer']


def test_unspaced_sinhala_crop_spelling_retains_seed_quantity():
    out = answer_farmer_question('බීජ බඩඉරිඟු අක්කර 2 වියළි hybrid', language='si')
    assert out['facts'][0]['options'][0]['total_high_kg'] == 14
