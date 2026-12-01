"""Resource constraints and routing tests, with independent small-case oracles."""
import itertools
import math

import pytest

from agent.resource_planner import (
    GRID_UNITS, answer_resource_question, budget_mentioned, solve_allocations,
)


def candidate(crop, cost, margin, area=1):
    return {'crop': crop, 'historical_margin_per_acre_lkr': margin, 'reference_years': [2023, 2024, 2025],
        'quotes': {u: {'area_acres': area * u / GRID_UNITS,
                      'cash_cost_lkr': cost * area * u / GRID_UNITS,
                      'economic_cost_lkr': cost * 2 * area * u / GRID_UNITS} for u in range(1, GRID_UNITS + 1)}}


def test_budget_and_land_constraints_match_independent_exhaustive_oracle():
    candidates = [candidate('A', 100, 120), candidate('B', 40, 70), candidate('C', 80, 85)]
    budget = 65
    plans = solve_allocations(candidates, 1, budget)
    # Independent Cartesian allocation oracle, includes unused land.
    expected = {}
    for units in itertools.product(range(21), repeat=3):
        if sum(units) > 20 or not any(units):
            continue
        cost = sum(c['quotes'][u]['cash_cost_lkr'] for c, u in zip(candidates, units) if u)
        if cost > budget:
            continue
        score = round(sum(c['historical_margin_per_acre_lkr'] * u / 20 for c, u in zip(candidates, units)), 2)
        count = sum(u > 0 for u in units)
        expected[count] = max(expected.get(count, 0), score)
    for key, plan in plans.items():
        assert plan['historical_margin_reference_lkr'] == expected[int(key)]
        assert plan['cash_cost_lkr'] <= budget
        assert sum(p['area_acres'] for p in plan['plots']) <= 1 + 1e-9
        assert len({p['crop'] for p in plan['plots']}) == int(key)
    assert plans['2']['historical_margin_reference_lkr'] > plans['1']['historical_margin_reference_lkr']


def test_cash_and_economic_budget_are_not_interchanged():
    rows = [candidate('A', 100, 120)]
    cash = solve_allocations(rows, 1, 100, 'cash')['1']
    economic = solve_allocations(rows, 1, 100, 'economic')['1']
    assert cash['unplanted_area_acres'] == 0
    assert economic['unplanted_area_acres'] == .5
    assert economic['economic_cost_lkr'] <= 100


def test_no_forced_planting_when_budget_or_margin_does_not_support_it():
    assert not solve_allocations([candidate('A', 100, 20)], 1, 1)
    assert not solve_allocations([candidate('A', 100, -20)], 1, 1000)
    assert '2' not in solve_allocations([candidate('A', 100, 20)], 1, 1000)


def test_full_land_constraint_cannot_silently_leave_land_idle():
    rows = [candidate('A', 100, 120)]
    assert solve_allocations(rows, 1, 50)
    assert not solve_allocations(rows, 1, 50, require_full_land=True)


def test_field_comparison_finds_partial_split_and_minimum_full_budget(monkeypatch):
    from agent import engine_tools, resource_planner as planner

    rows = [candidate('A', 100, 120), candidate('B', 40, 70)]
    monkeypatch.setattr(planner, 'build_candidates', lambda context: (rows, []))
    monkeypatch.setattr(engine_tools, 'estimate_cost', lambda *args: {
        'status': 'success', 'predicted_cost': {'cash_cost_lkr': 100},
    })
    context = {'crop': 'A', 'district': 'D', 'season': 'Maha', 'irrigation': 'Irrigated',
               'area_acres': 1, 'require_full_land': True}
    partial = planner.plan_resources(context, 30, max_crops=2, field_comparison=True)
    assert '2' not in partial['plans']
    assert partial['partial_split']['cash_cost_lkr'] <= 30
    assert partial['partial_split']['unplanted_area_acres'] > 0
    assert partial['minimum_full_split_budget'] == 43
    full = planner.plan_resources(context, 43, max_crops=2, field_comparison=True)
    assert full['plans']['2']['unplanted_area_acres'] == 0


def test_crop_selection_and_full_land_requirement_survive_followup(monkeypatch):
    from agent import resource_planner as planner
    captured = {}
    def plan(context, budget, basis, max_crops):
        captured.update(context=context, max_crops=max_crops)
        return {'status': 'needs_budget', 'message': 'Test clarification'}
    monkeypatch.setattr(planner, 'plan_resources', plan)
    out = planner.answer_resource_question('cash budget Rs 500000', [
        'Cost for potato Badulla Maha irrigated 1 acre',
        'Optimize with two crops, tomato and potato; use all my land',
    ])
    assert set(captured['context']['allowed_crops']) == {'Tomato', 'Potato'}
    assert captured['context']['crop'] == 'Potato'
    assert captured['context']['require_full_land'] is True
    assert captured['max_crops'] == 2


@pytest.mark.parametrize('area,budget,basis', [(0, 100, 'cash'), (math.nan, 100, 'cash'), (1, math.inf, 'cash'), (1, -1, 'cash'), (1, 100, 'retail')])
def test_invalid_resources_rejected(area, budget, basis):
    with pytest.raises(ValueError):
        solve_allocations([], area, budget, basis)


@pytest.mark.parametrize('message,amount', [('cash budget Rs 500,000', 500000), ('budget of LKR 1.2 million', 1200000), ('Rs 500k budget', 500000), ('Rs 500000', 500000), ('budget -50', -50), ('fertilizer budget Rs 20000', None), ('cost Rs 500000 on 2 acres', None)])
def test_only_explicit_whole_farm_budget_is_parsed(message, amount):
    assert budget_mentioned(message) == amount


def test_cost_followup_retains_original_crop_and_resources(monkeypatch):
    from agent import resource_planner as planner
    captured = {}
    def plan(context, budget, basis, max_crops):
        captured.update(context=context, budget=budget, basis=basis)
        return {'status': 'needs_budget', 'message': 'What cash budget can you spend across the whole farm?'}
    monkeypatch.setattr(planner, 'plan_resources', plan)
    out = planner.answer_resource_question('How can I optimize this cost?', ['Cost for potato Badulla Maha irrigated 1 acre'])
    assert captured['context']['crop'] == 'Potato'
    assert captured['context']['district'] == 'Badulla'
    assert captured['context']['area_acres'] == 1
    assert captured['budget'] is None  # Tool derives original cash cost; parser does not invent it.
    assert out['answer_status'] == 'needs_details'


def test_missing_resources_and_reset_do_not_reuse_old_farm():
    out = answer_resource_question('New farm, optimize my cost', ['paddy Anuradhapura irrigated Maha 2 acres'])
    assert out['farm_context'] == {}
    assert out['answer_status'] == 'needs_details'
    assert 'district' in out['answer']


def test_other_topics_and_intercropping_are_not_converted_to_plot_plans():
    history = ['Optimize my cost potato Badulla Maha irrigated 1 acre']
    assert answer_resource_question('How many seed kg do I need?', history) is None
    assert answer_resource_question('Reduce fertilizer dose to optimize cost', history) is None
    out = answer_resource_question('What about intercropping in the same rows?', history)
    assert out['answer_status'] == 'needs_details'
    assert 'Separate' in out['answer'] or 'separate' in out['answer']


def test_budget_punctuation_and_bare_amount():
    assert budget_mentioned('For that same land and budget, how can I earn more profit?') is None
    assert budget_mentioned('Budget 12,34') is None
    assert budget_mentioned('With a 100,000 budget, what can I grow?') == 100000


def test_followup_budget_is_routed_back_to_optimizer(monkeypatch):
    from agent import resource_planner as planner
    captured = {}
    def plan(context, budget, basis, max_crops):
        captured.update(budget=budget, basis=basis)
        return {'status': 'needs_budget', 'message': 'Test clarification'}
    monkeypatch.setattr(planner, 'plan_resources', plan)
    planner.answer_resource_question('Cash budget Rs 500000', ['Optimize my cost potato Badulla Maha irrigated 1 acre'])
    assert captured == {'budget': 500000, 'basis': 'cash'}


def test_real_candidate_quotes_follow_shared_cost_engine():
    from agent.resource_planner import build_candidates
    from agent.engine_tools import estimate_cost
    context = {'crop': 'Potato', 'district': 'Badulla', 'season': 'Maha', 'irrigation': 'Irrigated', 'area_acres': 1}
    candidates, excluded = build_candidates(context)
    assert candidates
    for row in candidates:
        assert row['reference_years'] == [2023, 2024]
        for units in (5, 10, 20):
            actual = estimate_cost(row['crop'], 'Badulla', 'Maha', 'Irrigated', units / 20)
            quote = row['quotes'][units]
            assert quote['cash_cost_lkr'] == actual['predicted_cost']['cash_cost_lkr']
            assert quote['economic_cost_lkr'] == actual['predicted_cost']['economic_cost_lkr']


def test_real_followup_has_finite_budget_feasible_plans_and_guard():
    from agent.farmer_dialogue import answer_cost_followup
    from agent.answer_presentation import present_answer
    out = answer_cost_followup('How can I optimize this cost?', ['Cost for potato Badulla Maha irrigated 1 acre'])
    assert out['validation']['is_valid'], out['validation']
    data = out['facts'][0]
    assert data['budget_source'] == 'original_crop_estimate'
    assert data['budget_lkr'] == data['baseline']['predicted_cost']['cash_cost_lkr']
    assert data['ranking_validated'] is False
    assert data['plans']
    for plan in data['plans'].values():
        assert plan['cash_cost_lkr'] <= data['budget_lkr']
        assert math.isfinite(plan['historical_margin_reference_lkr'])
    assert 'not a forecast' in out['answer']
    view = present_answer(out)
    assert 'not future profit' in view['note']
    assert len(view['points']) <= 4
