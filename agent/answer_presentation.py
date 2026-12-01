"""Concise display copy derived from existing tool facts, without LLM rewriting."""
import re


def money(value):
    return f"Rs {value:,.2f}"


def friendly(value):
    return str(value or '').replace('_', ' ').strip().capitalize()


def span(low, high, unit='kg'):
    return f"{low:g}{f'–{high:g}' if low != high else ''} {unit}"


def present_answer(result, language='en'):
    answer = result.get('answer', '')
    facts = result.get('facts') or []
    calls = result.get('tool_calls') or []
    tool = calls[0].get('name') if calls else None
    fact = facts[0] if facts else {}
    ctx = result.get('farm_context') or {}
    status = result.get('answer_status', 'answered')
    first = next((line.strip('• ') for line in answer.splitlines() if line.strip()), '')
    view = {'headline': first, 'summary': '', 'points': [], 'note': '', 'next_step': '', 'kind': 'answer'}
    # Keep existing Sinhala wording intact until its short-form copy is reviewed.
    if language != 'en':
        view['speech_text'] = first
        return view
    if status in ['needs_details', 'no_evidence']:
        view['kind'] = 'question' if status == 'needs_details' else 'unavailable'
        view['headline'] = first
        if status == 'no_evidence' and tool == 'optimize_land_budget':
            view['summary'] = 'The planner needs comparable survey evidence and a positive historical-reference allocation within your land and budget constraints.'
            excluded = fact.get('excluded', [])
            view['note'] = ('Missing comparable records: ' + ', '.join(r['crop'] for r in excluded) + '. ' if excluded else '') + 'This does not establish that crops cannot grow here or that no real-world plan is possible.'
            view['next_step'] = 'Check the full explanation and confirm locally supported crops, costs and buyer prices.'
        if status == 'needs_details' and tool == 'seed_requirements':
            if not ctx.get('crop'):
                view['headline'] = 'Which crop are you planting?'
                view['summary'] = 'Please also tell me the land area and whether your field is in the dry, intermediate or wet zone.'
            elif not ctx.get('zone'):
                view['headline'] = 'Which zone is your field in?'
                view['summary'] = 'Dry, intermediate or wet? Seed rates can differ by zone.'
            else:
                view['headline'] = 'How much land will you plant?'
                view['summary'] = 'Give a positive area in acres or hectares, plus your variety or planting method if known.'
        elif status == 'needs_details' and tool == 'fertilizer_cost_reference':
            view['headline'] = 'What fertilizer quantity and price are you using?'
            view['summary'] = 'Send the total kg and price per kg for each product, and I can calculate your purchase budget.'
            view['note'] = 'A historical spending comparison needs crop, district, season, irrigation and area. It cannot determine a recommended dose.'
    elif tool == 'doa_variety_reference':
        view['points'] = fact['points']
        view['note'] = fact['note']
    elif tool == 'seed_requirements' and fact.get('options'):
        options = fact['options']
        if len(options) == 1:
            item = options[0]
            view['headline'] = f"{span(item['total_low_kg'], item['total_high_kg'])} of {ctx.get('crop', 'crop').lower()} seed"
            view['summary'] = f"For your {ctx.get('area_acres', 0):g} acres · {friendly(item['method'].split('—')[0])}"
            view['points'] = [f"Based on {span(item['rate_low_kg_ac'], item['rate_high_kg_ac'])} per acre."]
        else:
            view['headline'] = 'Seed quantity depends on your planting method'
            view['summary'] = f"For {ctx.get('area_acres', 0):g} acres of {ctx.get('crop', 'your crop').lower()}:"
            view['points'] = [f"{friendly(o['method'])}: {span(o['total_low_kg'], o['total_high_kg'])}" for o in options]
            view['next_step'] = 'Which variety and planting method will you use? These are alternatives; do not add them together.'
        view['note'] = 'Historical calendar reference. Confirm the rate and germination locally before buying.'
    elif tool == 'fertilizer_purchase_budget' and 'total_lkr' in fact:
        view['headline'] = f"{money(fact['total_lkr'])} for the fertilizer you listed"
        view['summary'] = 'Using the quantities and prices you provided.'
        view['points'] = [f"{i['product']}: {i['quantity_kg']:g} kg × {money(i['price_lkr_kg'])}/kg = {money(i['subtotal_lkr'])}" for i in fact.get('items', [])]
        view['note'] = 'Includes only these products. Transport, application labour and other inputs are extra. This does not recommend a fertilizer dose.'
    elif tool == 'fertilizer_cost_reference' and fact.get('recorded_subtotal_lkr') is not None:
        view['headline'] = f"{money(fact['recorded_subtotal_lkr'])} recorded fertilizer subtotal"
        year = next((s.get('year') for s in result.get('sources', []) if s.get('year')), None)
        view['summary'] = f"Historical survey{' ' + str(year) if year else ''} · {ctx.get('crop', '')} · {ctx.get('area_acres', 0):g} acres"
        view['points'] = [f"{i['product']}: {money(i['cost_per_acre_lkr'] * fact['area_acres'])}" for i in fact.get('components', [])]
        missing = fact.get('missing', [])
        view['note'] = ('Incomplete bill: ' + ', '.join(missing) + ' data is missing. ' if missing else '') + 'These are historical prices and farmer use, not today’s quote or a recommended dose.'
        view['next_step'] = 'Share your confirmed total kg and current price per kg for a purchase budget.'
    elif tool == 'district_crop_evidence':
        view['headline'] = f"Let’s narrow down the crops for your field in {ctx.get('district', 'your district')}"
        view['summary'] = 'Your local zone and water access are needed before choosing the best fit.'
        if fact.get('survey_crops'):
            view['points'].append('Cost survey records cover: ' + ', '.join(fact['survey_crops']) + '.')
        crops = sorted({v['crop'] for v in fact.get('calendar_matches', [])})
        if crops: view['points'].append('Local calendar references also mention: ' + ', '.join(crops) + '.')
        view['note'] = 'These are options to investigate, not a suitability or profit ranking.'
        view['next_step'] = 'Which village or agro-ecological zone are you in, and do you have irrigation?'
    elif tool == 'survey_seed_reference' and 'scaled_quantity' in fact:
        view['headline'] = f"{fact['scaled_quantity']:g} {fact['unit']} in the historical seed-use reference"
        view['summary'] = f"Scaled to your {fact['area_acres']:g} acres."
        view['note'] = 'Observed farmer use is not a recommended planting rate. Confirm variety, method and germination locally.'
        if fact['unit'].lower() not in ['kg', 'kgs', 'kilograms', 'kilogram']:
            view['note'] += ' This unit has not been converted to kg.'
    elif tool == 'market_price_evidence' and fact.get('history'):
        latest = fact['history'][-1]
        view['headline'] = f"{money(latest['price'])}/{fact['unit']} — latest stored retail price"
        view['summary'] = f"{ctx.get('crop', '')} · recorded {str(latest['date'])[:10]}"
        view['note'] = 'Not a live price today or a farm-gate offer. Check a local buyer quote.'
    elif tool == 'market_price_evidence' and 'point_forecast' in fact:
        archived = 'already in the past' in answer
        view['headline'] = f"{money(fact['point_forecast'])}/{fact['unit']} — {'archived' if archived else 'dated'} retail forecast"
        view['summary'] = f"{ctx.get('crop', '')} · target {str(fact['target_date'])[:10]} · based on data at {str(fact['origin_date'])[:10]}"
        interval = fact.get('interval_80')
        if interval: view['points'] = [f"80% forecast range: {money(interval['lo'])}–{money(interval['hi'])}/{fact['unit']}."]
        view['note'] = ('The target date has passed. ' if archived else '') + 'Not a current farm-gate price or a guaranteed selling price.'
    elif tool == 'estimate_cost' and fact.get('engine') == 'cost_estimator':
        pred = fact['predicted_cost']
        view['headline'] = f"{money(pred['economic_cost_lkr'])} predicted cultivation cost"
        view['summary'] = f"{fact['crop']} · {fact['district']} · {fact['season']} · {fact['area_acres']:g} acres"
        view['points'] = [f"Estimated cash spending: {money(pred['cash_cost_lkr'])}.",
                          f"80% model range for your area/scenario: {money(fact['interval_low'])}–{money(fact['interval_high'])}."]
        view['note'] = 'Same prediction engine as the Cost Estimator. Acreage/yield adjustments are calculator assumptions, not guaranteed savings.'
    elif tool == 'estimate_cost' and fact.get('typical_cost_estimate_lkr') is not None:
        view['headline'] = f"{money(fact['typical_cost_estimate_lkr'])} typical cultivation cost"
        view['summary'] = f"{fact.get('crop', '')} · {fact.get('district', '')} · {fact.get('season', '')} · {fact.get('area_acres', 1):g} acres"
        if fact.get('interval_low') is not None and fact.get('interval_high') is not None:
            view['points'] = [f"80% expected cost range: {money(fact['interval_low'])}–{money(fact['interval_high'])}."]
        view['note'] = 'Planning reference based on historical survey data; your actual costs may differ.'
    elif tool == 'benchmark_cost' and fact.get('classification'):
        classification = str(fact['classification']).lower()
        label = {'inside': 'within', 'above': 'above', 'below': 'below'}.get(classification)
        if label:
            view['headline'] = f"Your spending is {label} the survey range"
            if fact.get('reported_cost_per_acre_lkr') is not None:
                view['summary'] = f"You reported {money(fact['reported_cost_per_acre_lkr'])} per acre."
            view['note'] = 'Historical comparison only. It does not establish whether your spending was necessary or efficient.'
    elif tool == 'optimize_land_budget' and fact.get('plans'):
        plans = list(fact['plans'].values())
        view['headline'] = 'Compare plans within your land and budget'
        view['summary'] = f"{fact['area_acres']:g} acres · {money(fact['budget_lkr'])} {fact['budget_basis']} budget for the whole farm"
        if fact.get('budget_source') == 'original_crop_estimate':
            view['summary'] += ' · budget taken from your original crop estimate'
        view['points'] = [f"{' + '.join(str(round(p['area_acres'], 4)) + ' ac ' + p['crop'] for p in plan['plots'])}: cash {money(plan['cash_cost_lkr'])}; historical margin reference {money(plan['historical_margin_reference_lkr'])}." for plan in plans]
        if any(p['unplanted_area_acres'] > 0 for p in plans):
            view['points'].append('Some options leave land unplanted to stay within budget; see the plan details.')
        view['note'] = f"Separate plots, searched in {fact['grid_share_percent']:g}% land increments. Historical margins are not future profit and use only two annual survey records per crop. Water, labour and field suitability still need checking. Budget uses point cost estimates and may be exceeded in practice."
        view['next_step'] = 'Confirm the crops you can grow locally and share buyer prices, water access and available labour before choosing a plan.'
    elif tool == 'compare_scenarios':
        rows = fact.get('ranked') or []
        view['headline'] = 'Compare the historical crop figures'
        view['summary'] = 'These records can help you investigate options; they do not identify the best crop for your field.'
        view['points'] = [f"{row.get('crop', 'Crop')}: historical margin {money(row['reference_margin_latest_lkr'])}" for row in rows[:3] if row.get('reference_margin_latest_lkr') is not None]
        view['note'] = 'Historical margins are not a forecast of your profit. Check the full comparison and local growing conditions.'
    elif tool == 'explain_limits':
        view['headline'] = 'I can help compare costs and plan your budget'
        view['summary'] = 'Ask about seed references, input spending, historical prices and crop records.'
        view['note'] = 'I cannot guarantee profit, certify field suitability or prescribe fertilizer and pesticide doses.'
    elif tool == 'list_supported_options' and fact.get('candidate_crops'):
        crops = fact['candidate_crops']
        view['headline'] = f"{len(crops)} crops have survey records in {fact.get('district', 'this district')}"
        view['summary'] = ', '.join(crops) + '.'
        view['note'] = 'Survey coverage does not establish which crop suits your field best.'
    elif tool == 'search_crop_knowledge' and fact.get('excerpts'):
        view['headline'] = f"{ctx.get('crop', 'Your crop')} calendar guidance"
        view['summary'] = f"For the {ctx.get('zone', '')} zone."
        view['points'] = [readable_passage(p) for p in fact['excerpts'][:3]]
        view['note'] = 'Historical calendar guidance. Unverified timings need local confirmation.'
        if fact['excerpts'][0].startswith('Historical seasonal weather'):
            view['headline'] = 'The calendar describes seasonal weather, not today’s forecast'
            view['points'] = []
            view['note'] = 'Check a current local weather forecast before making field decisions.'
    elif len(calls) > 1 and len(facts) == len(calls):
        parts = [present_answer({**result, 'tool_calls': [call], 'facts': [data]}) for call, data in zip(calls, facts)]
        view['headline'] = 'Your farm input figures'
        view['points'] = [p['headline'] for p in parts]
        view['note'] = 'Seed rates are historical references; purchase budgets use your quoted prices. Confirm field requirements locally.'
    # Spoken output follows the same short, qualified result. Long calculations
    # and references remain available on explicit request in the interface.
    spoken_points = ' '.join(view['points']) if len(calls) > 1 else ''
    view['speech_text'] = ' '.join(v for v in [view['headline'], view['summary'], spoken_points, view['note'], view['next_step']] if v)
    return view


def readable_passage(text):
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
    def replace(match):
        month, week = map(int, match.groups())
        return f"{months[month - 1]}, week {week}" if 1 <= month <= 12 else match.group(0)
    text = re.sub(r'\{"month":\s*(\d+),\s*"week":\s*(\d+)\}', replace, text)
    return re.sub(r'; transcription verified=(True|False)\.', '.', text).replace('_', ' ')
