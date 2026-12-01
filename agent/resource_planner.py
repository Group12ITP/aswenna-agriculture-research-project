"""Bounded separate-plot planning, with exact shared calculator cost assumptions.

This is a historical-reference objective, not a validated future-profit model.
Enumerate allocations on a 5% land grid, at most three distinct crops. Never add
intercropping bonuses, shared-input discounts, or invented water/labour limits.
"""
import itertools
import math
import re
from statistics import median
from types import SimpleNamespace

from agent.conversation_fields import RESET
from agent.farmer_knowledge import (
    context_from, identify_intent, clarify, result, surveys, source, SURVEY, has,
)
from agent.tools.normalizer import CROP_CATALOG

GRID_UNITS = 20
# Fixed, common post-crisis Year_Start window present in the bundled survey.
# Two annual aggregate records are weak evidence, not independent farm samples.
RECENT_YEARS = (2023, 2024)
MIN_RECORDS = len(RECENT_YEARS)
TOOL = 'optimize_land_budget'
LIMITS = ('Historical margin references are not a forecast of your profit. '
          'Separate plots only; soil suitability, water quantities, labour availability, '
          'crop compatibility, market access and planting schedules have not been optimized. '
          'Only two annual survey aggregates underpin each crop reference, not independent farm samples. '
          'The cost model’s plot-size adjustment is a calculator assumption, not validated savings.')


def optimization_intent(text):
    if any(word in text for word in ['වියදම අඩු', 'වියදම් අඩු', 'අඩු වියදම', 'අයවැය තුළ', 'ලාභය වැඩි', 'වැඩි ලාභ', 'ඉඩම බෙද', 'බෝග දෙක', 'බෝග තුන']):
        return True
    return bool(re.search(
        r'\b(optimi[sz]e?|optimization|optimisation|diversif\w*|maximum (?:profit|return)|'
        r'maximi[sz]e\w*|same (?:cash )?(?:budget|cost)|more profit|higher profit|'
        r'split (?:my |the )?(?:land|farm|acreage)|separate (?:crop )?plots|alternative crops|other crops|'
        r'mix(?:ed)?[ -]cropping|crop mix|intercropp\w*|'
        r'all (?:supported |available )?crops|(?:two|three|2|3|multiple|several) (?:or more )?crops)\b', text.lower()))


def budget_mentioned(text):
    # A horizon, acreage, fertilizer line or previous cost is never a budget.
    if re.search(r'\b(fertilizer|seed)\s+budget\b', text.lower()):
        return None
    text = text.replace('අයවැය', 'budget').replace('රුපියල්', 'rs').replace('රු.', 'rs').replace('රු ', 'rs ')
    amount = r'(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?!\d|[.,]\d)\s*(million|lakhs?|k|m)?\b'
    patterns = [r'\b(?:cash |economic )?budget\s*(?:of|is|=|:)?\s*(?:rs\.?|lkr)?\s*' + amount,
                r'(?<![\w,.-])(?:(?:rs\.?|lkr)\s*)?' + amount + r'\s+(?:cash |economic )?budget\b',
                r'^\s*(?:rs\.?|lkr)\s*' + amount + r'\s*[.!]?\s*$']
    matches = [m for pattern in patterns for m in re.finditer(pattern, text.lower())]
    if not matches:
        return None
    match = max(matches, key=lambda m: m.start())
    scale = {'k': 1000, 'm': 1000000, 'million': 1000000, 'lakh': 100000, 'lakhs': 100000}.get(match.group(2), 1)
    return float(match.group(1).replace(',', '')) * scale


def build_candidates(context):
    """Same district/season/irrigation, same recent-year window and paired rows."""
    from agent.engine_tools import estimate_cost
    from profit_engine.cost_engine import build_cost_response, get_crop_cost_profile, local_runtime
    from profit_engine import api
    rows = [r for r in surveys() if all(r.get(column) == context[key] for key, column in
            [('district', 'District'), ('season', 'Season'), ('irrigation', 'Irrigation_Type')])]
    survey = api.coc_model_ready_df
    if survey is None:
        survey, _ = local_runtime()
    candidates, excluded = [], []
    for crop in sorted({r['Crop'] for r in rows}):
        paired = []
        crop_rows = [r for r in rows if r['Crop'] == crop]
        for row in crop_rows:
            try:
                year = int(float(row['Year_Start']))
                values = [float(row[k]) for k in ['Average_Yield_kg_ac', 'Price_of_Produce', 'Total_Cost_Incl_Imputed']]
                if year in RECENT_YEARS and all(math.isfinite(v) and v > 0 for v in values):
                    paired.append((row, values[0] * values[1] - values[2]))
            except (ValueError, TypeError, KeyError):
                continue
        # Count independent annual records, not repeated rows as separate farms.
        years = sorted({int(float(r['Year_Start'])) for r, _ in paired})
        if tuple(years) != RECENT_YEARS:
            excluded.append({'crop': crop, 'reason': 'Insufficient comparable recent annual survey records', 'years': years})
            continue
        annual_margins = [median(v for r, v in paired if int(float(r['Year_Start'])) == y) for y in years]
        quote = estimate_cost(crop, context['district'], context['season'], context['irrigation'], 1,
                              context.get('reference_year', 2025), context.get('usd_lkr_rate', 310))
        if quote['status'] != 'success':
            excluded.append({'crop': crop, 'reason': 'Cost engine unavailable for this combination'})
            continue
        engine = quote['engine_response']
        profile = get_crop_cost_profile(survey, crop)
        prediction = SimpleNamespace(predicted_cost=engine['base_planning_cost_per_acre_unrounded'],
            interval_low=engine['interval_80']['low'], interval_high=engine['interval_80']['high'],
            top_drivers=engine['top_drivers'], model_version=engine['model_version'])
        quotes = {}
        for units in range(1, GRID_UNITS + 1):
            acres = context['area_acres'] * units / GRID_UNITS
            req = SimpleNamespace(crop=crop, district=context['district'], season=context['season'],
                                  irrigation_type=context['irrigation'], acreage=acres, custom_yield_kg=None)
            calc = build_cost_response(req, prediction, profile, [context['district']])
            quotes[units] = {'area_acres': acres, 'cash_cost_lkr': calc['total_cost_excl_cash'],
                            'economic_cost_lkr': calc['total_cost_incl_imputed']}
        candidates.append({'crop': crop, 'historical_margin_per_acre_lkr': round(median(annual_margins), 2),
            'reference_years': years, 'annual_record_count': len(years), 'source_record_count': len(paired),
            'sources': [source(SURVEY, row=r) for r, _ in paired], 'quotes': quotes})
    return candidates, excluded


def allocations(total, count):
    """Positive integer compositions; unused land is allowed and reported."""
    if count == 1:
        for units in range(1, total + 1):
            yield (units,)
        return
    for units in range(1, total - count + 2):
        for tail in allocations(total - units, count - 1):
            yield (units, *tail)


def solve_allocations(candidates, area_acres, budget_lkr, budget_basis='cash', max_crops=3,
                      require_full_land=False, *, min_crops=1, cheapest=False, include_losses=False):
    """Exact optimum over the declared grid and candidate set, no profit forecast."""
    if not math.isfinite(area_acres) or not 0 < area_acres <= 10000:
        raise ValueError('Positive finite land area required')
    if not math.isfinite(budget_lkr) or budget_lkr <= 0 or budget_basis not in ('cash', 'economic'):
        raise ValueError('Positive finite budget and explicit basis required')
    if max_crops not in (1, 2, 3):
        raise ValueError('Only one to three crops are supported')
    best = {}
    for count in range(min_crops, min(max_crops, len(candidates)) + 1):
        winner = None
        for selected in itertools.combinations(candidates, count):
            for units in allocations(GRID_UNITS, count):
                if require_full_land and sum(units) != GRID_UNITS:
                    continue
                plots = [dict(crop=c['crop'], **c['quotes'][u],
                    historical_margin_reference_lkr=round(c['historical_margin_per_acre_lkr'] * c['quotes'][u]['area_acres'], 2),
                    reference_years=c['reference_years']) for c, u in zip(selected, units)]
                cost = round(sum(p[budget_basis + '_cost_lkr'] for p in plots), 2)
                if cost > budget_lkr:
                    continue
                score = round(sum(p['historical_margin_reference_lkr'] for p in plots), 2)
                if score <= 0 and not include_losses:
                    continue
                key = (-cost, score) if cheapest else (score, -cost, sum(units))
                if winner is None or key > winner[0]:
                    used_land = sum(p['area_acres'] for p in plots)
                    plan = {'crop_count': count, 'plots': plots, 'cash_cost_lkr': round(sum(p['cash_cost_lkr'] for p in plots), 2),
                        'economic_cost_lkr': round(sum(p['economic_cost_lkr'] for p in plots), 2),
                        'historical_margin_reference_lkr': score, 'unplanted_area_acres': round(area_acres - used_land, 6),
                        'budget_remaining_lkr': round(budget_lkr - cost, 2)}
                    winner = (key, plan)
        if winner:
            best[str(count)] = winner[1]
    return best


def plan_resources(context, budget_lkr=None, budget_basis='cash', max_crops=3, *, field_comparison=False):
    from agent.engine_tools import estimate_cost
    baseline = None
    if context.get('crop'):
        baseline = estimate_cost(context['crop'], context['district'], context['season'], context['irrigation'],
            context['area_acres'], context.get('reference_year', 2025), context.get('usd_lkr_rate', 310))
    if budget_lkr is None:
        if not baseline or baseline['status'] != 'success':
            return {'status': 'needs_budget', 'message': 'What cash budget can you spend across the whole farm?', 'baseline': baseline}
        budget_lkr = baseline['predicted_cost'][budget_basis + '_cost_lkr']
        budget_source = 'original_crop_estimate'
    else:
        budget_source = 'user'
    candidates, excluded = build_candidates(context)
    if context.get('allowed_crops'):
        allowed = set(context['allowed_crops'])
        candidates = [c for c in candidates if c['crop'] in allowed]
        for crop in sorted(allowed - {c['crop'] for c in candidates}):
            if not any(e['crop'] == crop for e in excluded):
                excluded.append({'crop': crop, 'reason': 'No comparable records for the confirmed district, season and irrigation'})
    plans = solve_allocations(candidates, context['area_acres'], budget_lkr, budget_basis, max_crops,
                              context.get('require_full_land', False),
                              min_crops=2 if field_comparison else 1, include_losses=field_comparison)
    comparison = {}
    if field_comparison and '2' not in plans:
        comparison['partial_split'] = solve_allocations(
            candidates, context['area_acres'], budget_lkr, budget_basis, 2,
            min_crops=2, include_losses=True).get('2')
        # Bound the search by a price that covers any two quoted plots.
        if len(candidates) >= 2:
            largest = max(quote[budget_basis + '_cost_lkr']
                          for candidate in candidates for quote in candidate['quotes'].values())
            cheapest = solve_allocations(candidates, context['area_acres'], max(1, 2 * largest), budget_basis, 2,
                                         require_full_land=True, min_crops=2, cheapest=True, include_losses=True)['2']
            comparison['minimum_full_split_budget'] = cheapest[budget_basis + '_cost_lkr']
    baseline_reference = next((c for c in candidates if c['crop'] == context.get('crop')), None)
    return {'status': 'success' if plans else 'no_feasible_plan', 'budget_lkr': budget_lkr,
        'budget_basis': budget_basis, 'budget_source': budget_source, 'area_acres': context['area_acres'],
        'baseline': baseline, 'baseline_historical_margin_reference_lkr': round(baseline_reference['historical_margin_per_acre_lkr'] * context['area_acres'], 2) if baseline_reference else None,
        'plans': plans, 'candidates': [{k: v for k, v in c.items() if k != 'quotes'} for c in candidates],
        'excluded': excluded, 'grid_share_percent': 100 / GRID_UNITS, 'max_crops': max_crops,
        'reference_window_years': list(RECENT_YEARS),
        'require_full_land': context.get('require_full_land', False),
        'allowed_crops': context.get('allowed_crops'),
        'objective': 'Maximize scaled historical annual margin reference, not predicted future profit',
        'ranking_validated': False, 'limits': LIMITS,
        'cost_inputs': {'reference_year': context.get('reference_year', 2025), 'usd_lkr_rate': context.get('usd_lkr_rate', 310)},
        'budget_note': 'Point cost estimates only; no joint crop-cost interval or guaranteed budget feasibility is available.',
        **comparison}


def render_plan(data):
    if data['status'] == 'needs_budget':
        return data['message']
    lines = ['Here are the land plans that fit your planning budget.' if data['plans'] else 'I could not find a supported land plan within your constraints and available evidence.',
             f"Budget: Rs {data['budget_lkr']:,.2f} ({data['budget_basis']}, whole farm)."]
    if data['budget_source'] == 'original_crop_estimate':
        lines.append('I used the original crop estimate as the budget ceiling; you can give a different budget.')
    baseline = data.get('baseline') or {}
    if baseline.get('status') == 'success':
        lines.append(f"Original {baseline['crop']} plan: cash Rs {baseline['predicted_cost']['cash_cost_lkr']:,.2f}; full economic cost Rs {baseline['predicted_cost']['economic_cost_lkr']:,.2f}.")
    if data.get('baseline_historical_margin_reference_lkr') is not None:
        lines.append(f"Original crop historical margin reference scaled to your land: Rs {data['baseline_historical_margin_reference_lkr']:,.2f}.")
    for plan in data['plans'].values():
        allocation = ' + '.join(f"{p['area_acres']:g} acres {p['crop']}" for p in plan['plots'])
        lines.append(f"• {allocation}: cash Rs {plan['cash_cost_lkr']:,.2f}; economic cost Rs {plan['economic_cost_lkr']:,.2f}; historical margin reference Rs {plan['historical_margin_reference_lkr']:,.2f}.")
        lines.append(f"  Unplanted land {plan['unplanted_area_acres']:g} acres; unused {data['budget_basis']} budget Rs {plan['budget_remaining_lkr']:,.2f}.")
    lines.append(f"Search uses {data['grid_share_percent']:g}% land increments and at most {data['max_crops']} crops. A mixed plan does not automatically improve the margin or reduce risk.")
    if data.get('require_full_land'):
        lines.append('Only options using all your land were considered.')
    if data.get('allowed_crops'):
        lines.append('Crops restricted to your selection: ' + ', '.join(data['allowed_crops']) + '.')
    lines.append('Reference margins use annual survey records from ' + ', '.join(map(str, RECENT_YEARS)) + '; they are not the returns of an observed mixed farm.')
    inputs = data['cost_inputs']
    lines.append(f"Cost model inputs: year {inputs['reference_year']}, USD/LKR {inputs['usd_lkr_rate']:g}.")
    if data['excluded']:
        lines.append('Insufficient comparable evidence: ' + ', '.join(x['crop'] for x in data['excluded']) + '.')
    lines.extend([data['budget_note'], data['limits'], 'Confirm local soil, water, labour and buyer access before selecting crops.'])
    return '\n'.join(lines)


def answer_resource_question(message, history=None, language='en'):
    messages = [*(history or [])[-6:], message]
    for index, text in enumerate(messages):
        if RESET.search(text):
            messages = messages[index:]
    active = optimization_intent(message)
    inherited = False
    if not active:
        if identify_intent(message) or re.search(r'\b(how|what|when|why|which)\b', message.lower()):
            return None
        for earlier in reversed(messages[:-1]):
            if optimization_intent(earlier):
                inherited = True
                break
            if identify_intent(earlier):
                break
        if not inherited or not (context_from([message]) or budget_mentioned(message) is not None):
            return None
    if identify_intent(message) == 'restricted':
        return None  # Existing chemical/dose refusal remains authoritative.
    context = context_from(messages)
    max_crops = 3
    for index, text in enumerate(messages):
        if optimization_intent(text) or inherited:
            named = [name for name, meta in CROP_CATALOG.items()
                     if any(has(text, a) for a in [name, meta.get('sinhala', ''), *meta.get('variants', [])] if a)]
            if len(named) > 1:
                # Multi-crop mentions are comparison candidates, not a new baseline crop.
                context['allowed_crops'] = named
                original = context_from(messages[:index]).get('crop')
                if original:
                    context['crop'] = original
                else:
                    context.pop('crop', None)
            if re.search(r'\ball (?:supported |available )?crops\b', text.lower()):
                context.pop('allowed_crops', None)
            if re.search(r'\b(use|plant|cultivate)\s+(?:all|the whole|my whole)\s+(?:of\s+)?(?:my\s+|the\s+)?(?:land|farm)\b', text.lower()):
                context['require_full_land'] = True
            if re.search(r'\b(two|2) crops\b', text.lower()) or 'බෝග දෙක' in text:
                max_crops = 2
            elif re.search(r'\b(three|3) crops\b', text.lower()) or 'බෝග තුන' in text:
                max_crops = 3
    if re.search(r'\b(?:4|5|6|four|five|six) crops\b', message.lower()):
        return clarify('This planner currently searches up to three crops. Would you like a comparison with up to three crops on separate plots?', TOOL, context, language)
    if re.search(r'\b(intercropp\w*|same (?:rows|beds)|companion planting)\b', message.lower()):
        return clarify('I can compare crops on separate plots. Do you want to split your land into plots? Same-row crop interactions need evidence that is not in this planner.', TOOL, context, language)
    missing = [k for k in ['district', 'season', 'irrigation', 'area_acres'] if context.get(k) is None]
    if missing:
        return clarify('Please confirm ' + ', '.join(missing).replace('_', ' ') + ' for the land-and-budget comparison. I will keep the farm details already provided.', TOOL, context, language)
    budget, basis = None, 'cash'
    for text in messages:
        stated_budget = budget_mentioned(text)
        if stated_budget is not None:
            budget = stated_budget
            basis = 'economic' if re.search(r'\beconomic\s+budget\b', text.lower()) or 'ආර්ථික අයවැය' in text else 'cash'
    if not 0 < context['area_acres'] <= 10000 or (budget is not None and (not math.isfinite(budget) or budget <= 0)):
        return clarify('Please give a positive land area and a positive whole-farm cash budget.', TOOL, context, language)
    if not 2014 <= context.get('reference_year', 2025) <= 2030 or not 50 <= context.get('usd_lkr_rate', 310) <= 1000:
        return clarify('Please confirm a supported model reference year and USD/LKR input before comparing costs.', TOOL, context, language)
    data = plan_resources(context, budget, basis, max_crops)
    if data['status'] == 'needs_budget':
        return clarify(data['message'], TOOL, context, language)
    refs = [ref for c in data['candidates'] for ref in c['sources']]
    answer = render_plan(data)
    response = result(answer, TOOL, facts=data, sources=refs, context=context, language=language,
                      status='answered' if data['plans'] else 'no_evidence')
    # Same number guard as the cost path; arithmetic is performed only in this tool.
    from agent.llm_agent.number_guard import NumberGuard
    response['validation'] = NumberGuard().validate(response['answer'], [data], response['tool_calls'], message).to_dict()
    return response
