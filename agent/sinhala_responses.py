"""Sinhala response templates over existing tool facts; no model translation/math.

All Sinhala wording and pronunciation remain pending native/agriculture review.
The English source response is retained for comparison, never silently replaced.
"""
import re
from agent.tools.normalizer import CROP_CATALOG, DISTRICT_CATALOG

REVIEW = 'සිංහල පෙළ සහ උච්චාරණය දේශීය සමාලෝචනයකට ලක් කළ යුතුය.'
HISTORICAL = 'මෙය පසුගිය සමීක්ෂණ දත්ත මත පදනම් වූ යොමුවකි. අනාගත ලාභය පිළිබඳ සහතිකයක් නොවේ.'
FIELDS = {'crop': 'බෝගය', 'district': 'දිස්ත්‍රික්කය', 'season': 'කන්නය', 'irrigation': 'ජල සැපයුම් ක්‍රමය',
          'area_acres': 'ඉඩම් ප්‍රමාණය', 'zone': 'කෘෂි දේශගුණික කලාපය'}


def name(value, catalog=CROP_CATALOG):
    return catalog.get(value, {}).get('sinhala') or str(value or '')


def money(value):
    return f'රු {value:,.2f}'


def quantity(low, high, unit='කි.ග්‍රෑ.'):
    return f'{low:g}' + (f'–{high:g}' if low != high else '') + f' {unit}'


def method(value):
    value = str(value).lower()
    for token, translated in [('hybrid', 'දෙමුහුන් ප්‍රභේද'), ('open pollinated', 'විවෘත පරාගිත ප්‍රභේද'),
                              ('transplant', 'පැළ සිටුවීම'), ('broadcast', 'බීජ වැපිරීම'),
                              ('nadu', 'නාඩු'), ('samba', 'සම්බා'), ('nursery', 'තවාන් ක්‍රමය')]:
        if token in value.replace('_', ' '):
            return translated
    return 'මූලාශ්‍රයේ සඳහන් වගා ක්‍රමය'


def farm_summary(ctx):
    water = {'Irrigated': 'වාරි ජලය යටතේ', 'Rainfed': 'වැසි ජලය යටතේ', 'Unspecified': 'ජල ක්‍රමය වාර්තා කර නොමැත'}
    return ' · '.join(filter(None, [name(ctx.get('crop')), name(ctx.get('district'), DISTRICT_CATALOG),
        {'Maha': 'මහ කන්නය', 'Yala': 'යල කන්නය'}.get(ctx.get('season'), ''),
        f"අක්කර {ctx['area_acres']:g}" if ctx.get('area_acres') else '', water.get(ctx.get('irrigation'), '')]))


def render_sinhala(result):
    calls, facts = result.get('tool_calls') or [], result.get('facts') or []
    tool = calls[0].get('name') if calls else ''
    fact, ctx = (facts[0] if facts else {}), result.get('farm_context') or {}
    status = result.get('answer_status', 'answered')
    view = {'headline': 'ඔබේ ගොවිපළ ගැන තවත් විස්තර ලබා දෙන්න', 'summary': '', 'points': [],
            'note': '', 'next_step': '', 'kind': 'answer'}
    details = []
    if status == 'needs_details':
        view['kind'] = 'question'
        if tool == 'optimize_land_budget' and 'budget' in result.get('answer', '').lower():
            view['headline'] = 'මුළු ඉඩම සඳහා ඔබේ මුදල් අයවැය කොපමණද?'
            view['summary'] = 'රුපියල්වලින් මුළු අයවැය සඳහන් කරන්න. මෙය අක්කරයකට වියදම නොව මුළු ඉඩමට ඇති මුදලයි.'
        elif tool == 'fertilizer_cost_reference':
            view['headline'] = 'පොහොර ප්‍රමාණය සහ මිල සඳහන් කරන්න'
            view['summary'] = 'එක් එක් පොහොර වර්ගයේ මුළු කිලෝග්‍රෑම් ප්‍රමාණය සහ කිලෝග්‍රෑමයක මිල ලබා දෙන්න.'
            view['note'] = 'මෙය මිලදී ගැනීමේ වියදම ගණනය කිරීම සඳහා පමණි. පොහොර යෙදිය යුතු මාත්‍රාවක් නිර්දේශ නොකරයි.'
        else:
            required = ['crop', 'zone', 'area_acres'] if tool == 'seed_requirements' else ['district', 'season', 'irrigation', 'area_acres'] if tool == 'optimize_land_budget' else ['crop', 'district', 'season', 'irrigation', 'area_acres']
            missing = [FIELDS[k] for k in required if ctx.get(k) is None]
            view['headline'] = 'කරුණාකර ' + (', '.join(missing) if missing else 'ගොවිපළේ තොරතුරු') + ' තහවුරු කරන්න'
            view['summary'] = 'ඔබ දැනට ලබා දී ඇති තොරතුරු තබාගෙන අඩු විස්තර පමණක් විමසමි.'
            original = result.get('answer', '').lower()
            if 'per-acre' in original or 'per acre' in original:
                view['headline'] = 'වියදම මුළු ඉඩමටද, අක්කරයකටද?'
                view['summary'] = 'ගෙවූ මුදල සහ එය මුළු වියදමද අක්කරයක වියදමද යන්න සඳහන් කරන්න.'
            if 'separate plots' in original or 'same-row' in original:
                view['headline'] = 'ඉඩම වෙන වෙනම බෝග කොටස්වලට බෙදීමට අවශ්‍යද?'
                view['summary'] = 'එකම පේළියේ බෝග එකට වගා කිරීමේ බලපෑම් සඳහා මෙම සැලසුම්කරු සතුව ප්‍රමාණවත් දත්ත නැත.'
    elif status == 'no_evidence' and tool != 'explain_limits':
        view['kind'] = 'unavailable'
        view['headline'] = 'මෙම තොරතුරු සඳහා ප්‍රමාණවත් ගැළපෙන දත්ත නැත'
        view['summary'] = 'ඔබේ දිස්ත්‍රික්කය හෝ වගා තොරතුරු වෙනත් ස්ථානයක දත්තවලින් ප්‍රතිස්ථාපනය කර නැත.'
        view['note'] = 'සමීක්ෂණ දත්ත නොමැති වීම එම බෝගය වගා කළ නොහැකි බවට සාක්ෂියක් නොවේ.'
        view['next_step'] = 'ප්‍රාදේශීය කෘෂිකර්ම නිලධාරියා සමඟ තොරතුරු තහවුරු කරන්න.'
    elif tool == 'estimate_cost' and fact.get('predicted_cost'):
        pred = fact['predicted_cost']
        if fact.get('engine') == 'cost_estimator':
            view['headline'] = f"වගා වියදම් ඇස්තමේන්තුව {money(pred['economic_cost_lkr'])}"
            view['summary'] = farm_summary({**ctx, **fact})
            view['points'] = [f"මුදලින් ගෙවීමට ඇස්තමේන්තු කළ වියදම: {money(pred['cash_cost_lkr'])}.",
                f"80% ආකෘති පරාසය: {money(fact['interval_low'])} සිට {money(fact['interval_high'])} දක්වා."]
            view['note'] = 'මුළු ආර්ථික වියදමට පවුලේ ශ්‍රමය සහ තමන් සතු සම්පත්වල වටිනාකමද ඇතුළත්ය. ඉඩම් ප්‍රමාණය අනුව කරන ගැළපීම් ගණකයේ උපකල්පන වන අතර ඉතිරියක් සහතික නොකරයි.'
            inputs = fact.get('engine_inputs', {})
            details.append(f"ආකෘති යෙදවුම්: වර්ෂය {inputs.get('year_start', 2025)}, ඇමෙරිකානු ඩොලරයකට රුපියල් {inputs.get('usd_lkr_rate', 310):g}. මේවා වර්තමාන මිල ගණන් බව තහවුරු කර නැත.")
            view['next_step'] = 'මෙම මුදල් අයවැය තුළ වෙනත් බෝග හෝ ඉඩම කොටස්වලට බෙදීම සසඳන්න පුළුවන්.'
    elif tool == 'optimize_land_budget' and fact.get('plans'):
        view['crop_labels'] = {p['crop']: name(p['crop']) for plan in fact['plans'].values() for p in plan['plots']}
        if fact.get('baseline', {}).get('crop'):
            view['crop_labels'][fact['baseline']['crop']] = name(fact['baseline']['crop'])
        view['headline'] = 'ඔබේ ඉඩමට සහ අයවැයට ගැළපෙන වගා සැලසුම් සසඳමු'
        basis = 'මුදල්' if fact['budget_basis'] == 'cash' else 'මුළු ආර්ථික වියදම්'
        view['summary'] = f"අක්කර {fact['area_acres']:g} · මුළු {basis} අයවැය {money(fact['budget_lkr'])}"
        if fact.get('budget_source') == 'original_crop_estimate':
            view['summary'] += ' · මුල් බෝග ඇස්තමේන්තුව අයවැය සීමාව ලෙස යොදා ඇත'
        for plan in fact['plans'].values():
            plots = ' + '.join(f"අක්කර {p['area_acres']:g} {name(p['crop'])}" for p in plan['plots'])
            view['points'].append(f"{plots}: මුදල් වියදම {money(plan['cash_cost_lkr'])}; පසුගිය දත්ත මත ආන්තික යොමුව {money(plan['historical_margin_reference_lkr'])}.")
            details.append(f"{plots}: මුළු ආර්ථික වියදම {money(plan['economic_cost_lkr'])}; ඉතිරි අයවැය {money(plan['budget_remaining_lkr'])}; වගා නොකරන ඉඩම අක්කර {plan['unplanted_area_acres']:g}.")
        view['note'] = f"ඉඩම {fact['grid_share_percent']:g}% පියවරවලින් වෙන වෙනම කොටස් ලෙස සසඳා ඇත. බෝගයකට වාර්ෂික සමීක්ෂණ වාර්තා දෙකක් පමණක් භාවිත කර ඇත. මෙම ආන්තික යොමු අනාගත ලාභය නොවේ. ජලය, ශ්‍රමය සහ පසෙහි සුදුසුකම තහවුරු කළ යුතුය. සැබෑ වියදම අයවැය ඉක්මවිය හැක."
        details.append('යොමු වර්ෂ: ' + ', '.join(map(str, fact.get('reference_window_years', []))) + '. මෙම මිශ්‍ර සැලසුම් ක්ෂේත්‍රයේ වලංගු කර නැත.')
        view['next_step'] = 'ප්‍රදේශයට ගැළපෙන බෝග, ගැනුම්කරුගේ මිල, ජලය සහ ලබාගත හැකි ශ්‍රමය තහවුරු කරන්න.'
    elif tool == 'seed_requirements' and fact.get('options'):
        options = fact['options']
        crop = name(ctx.get('crop'))
        view['headline'] = f"{crop} සඳහා අවශ්‍ය බීජ ප්‍රමාණය"
        view['summary'] = f"ඔබේ අක්කර {ctx.get('area_acres', 0):g} සඳහා පසුගිය දිනදර්ශන යොමුව"
        view['points'] = [f"{method(o['method'])}: {quantity(o['total_low_kg'], o['total_high_kg'])}" for o in options]
        if len(options) == 1:
            item = options[0]
            view['headline'] = f"{crop} බීජ {quantity(item['total_low_kg'], item['total_high_kg'])}"
            details.append(f"අක්කරයකට බීජ අනුපාතය: {quantity(item['rate_low_kg_ac'], item['rate_high_kg_ac'])}.")
        else:
            view['next_step'] = 'ඔබ භාවිත කරන ප්‍රභේදය සහ වගා ක්‍රමය කුමක්ද? මේවා විකල්ප බැවින් ප්‍රමාණ එකතු නොකරන්න.'
        view['note'] = 'බීජ මිලදී ගැනීමට පෙර ප්‍රභේදය, පැළවීම සහ බීජ අනුපාතය ප්‍රාදේශීයව තහවුරු කරන්න.'
    elif tool == 'fertilizer_purchase_budget' and 'total_lkr' in fact:
        view['headline'] = f"ඔබ සඳහන් කළ පොහොර සඳහා {money(fact['total_lkr'])}"
        view['summary'] = 'ඔබ ලබා දුන් ප්‍රමාණ සහ මිල ගණන් අනුව ගණනය කර ඇත.'
        products = {'UREA': 'යූරියා', 'TSP': 'ටී.එස්.පී.', 'MOP': 'එම්.ඕ.පී.'}
        view['points'] = [f"{products.get(i['product'].upper(), i['product'])}: කි.ග්‍රෑ. {i['quantity_kg']:g} × {money(i['price_lkr_kg'])} = {money(i['subtotal_lkr'])}" for i in fact.get('items', [])]
        view['note'] = 'ප්‍රවාහන වියදම්, යෙදවීමේ ශ්‍රමය සහ වෙනත් යෙදවුම් ඇතුළත් නැත. මෙය පොහොර මාත්‍රාවක් නිර්දේශ කිරීමක් නොවේ.'
    elif tool == 'fertilizer_cost_reference' and fact.get('recorded_subtotal_lkr') is not None:
        view['headline'] = f"පොහොර සඳහා වාර්තා වූ උප එකතුව {money(fact['recorded_subtotal_lkr'])}"
        view['summary'] = farm_summary(ctx)
        view['points'] = [f"{i['product']}: {money(i['cost_per_acre_lkr'] * fact['area_acres'])}" for i in fact.get('components', [])]
        view['note'] = HISTORICAL + ' වර්තමාන මිලක් හෝ නිර්දේශිත පොහොර මාත්‍රාවක් නොවේ.'
        if fact.get('missing'):
            view['note'] = 'අසම්පූර්ණ බිලකි; සමහර පොහොර වියදම් දත්ත නැත. ' + view['note']
        view['next_step'] = 'මිලදී ගැනීමේ අයවැය සඳහා තහවුරු කළ මුළු කිලෝග්‍රෑම් ප්‍රමාණ සහ වර්තමාන මිල ලබා දෙන්න.'
    elif tool == 'district_crop_evidence':
        view['headline'] = f"{name(ctx.get('district'), DISTRICT_CATALOG)} ප්‍රදේශයට ගැළපෙන බෝග සොයා බලමු"
        view['summary'] = 'බෝගයක් තෝරාගැනීමට පෙර කලාපය සහ ජල සැපයුම දැනගත යුතුය.'
        if fact.get('survey_crops'):
            view['points'].append('වියදම් සමීක්ෂණවල සඳහන් බෝග: ' + ', '.join(name(c) for c in fact['survey_crops']) + '.')
        view['note'] = 'මේවා සොයා බැලිය හැකි විකල්පයි. ක්ෂේත්‍රයට හොඳම හෝ වැඩිම ලාභ ලබන බෝග බව තහවුරු කර නැත.'
        view['next_step'] = 'ඔබේ ගම හෝ කෘෂි දේශගුණික කලාපය කුමක්ද? වාරි ජලය තිබේද?'
    elif tool == 'market_price_evidence':
        if fact.get('history'):
            latest = fact['history'][-1]
            view['headline'] = f"ගබඩා කළ මෑතම සිල්ලර මිල {money(latest['price'])}"
            view['summary'] = f"{name(ctx.get('crop'))} · වාර්තා කළ දිනය {str(latest['date'])[:10]}"
        elif 'point_forecast' in fact:
            archived = 'already in the past' in result.get('answer', '')
            view['headline'] = ('සංරක්ෂිත' if archived else 'දින නියමිත') + f" සිල්ලර මිල පුරෝකථනය {money(fact['point_forecast'])}"
            view['summary'] = f"{name(ctx.get('crop'))} · ඉලක්ක දිනය {str(fact['target_date'])[:10]} · දත්ත දිනය {str(fact['origin_date'])[:10]}"
            interval = fact.get('interval_80')
            if interval:
                view['points'] = [f"80% පරාසය: {money(interval['lo'])} සිට {money(interval['hi'])} දක්වා."]
        view['note'] = 'ඒකකය: ' + str(fact.get('unit', 'kg')).replace('kg', 'කිලෝග්‍රෑමයකට') + '. අද දින සජීවී මිලක් හෝ ගොවියාට ලැබෙන ගැනුම් මිලක් නොවේ. ඉලක්ක දිනය දැනටමත් පසු වී තිබිය හැක; දිනය සහ දේශීය ගැනුම් මිල පරීක්ෂා කරන්න.'
        if 'already in the past' in result.get('answer', ''):
            view['note'] = 'ඉලක්ක දිනය දැනටමත් පසු වී ඇත. ' + view['note'].replace('ඉලක්ක දිනය දැනටමත් පසු වී තිබිය හැක; ', '')
    elif tool == 'benchmark_cost' and fact.get('classification'):
        classification = {'inside': 'සමීක්ෂණ පරාසය තුළ ඇත', 'above': 'සමීක්ෂණ පරාසයට වඩා වැඩිය', 'below': 'සමීක්ෂණ පරාසයට වඩා අඩුය'}.get(str(fact['classification']).lower(), 'සමීක්ෂණ දත්ත සමඟ සසඳා ඇත')
        view['headline'] = 'ඔබේ වියදම ' + classification
        if fact.get('reported_cost_per_acre_lkr') is not None:
            view['summary'] = f"ඔබ සඳහන් කළ අක්කරයක වියදම {money(fact['reported_cost_per_acre_lkr'])}."
        view['note'] = 'පසුගිය දත්ත සමඟ සංසන්දනයක් පමණි. වියදම අවශ්‍ය හෝ කාර්යක්ෂම වූ බව මෙයින් තහවුරු නොවේ.'
    elif tool == 'compare_scenarios':
        view['headline'] = 'පසුගිය බෝග ආන්තික දත්ත සසඳමු'
        view['points'] = [f"{name(r.get('crop'))}: පසුගිය ආන්තික යොමුව {money(r['reference_margin_latest_lkr'])}" for r in (fact.get('ranked') or [])[:3] if r.get('reference_margin_latest_lkr') is not None]
        view['note'] = HISTORICAL + ' මෙම අනුපිළිවෙළ අනාගත නිර්දේශයක් ලෙස වලංගු කර නැත.'
    elif tool == 'list_supported_options' and fact.get('candidate_crops'):
        view['headline'] = 'මෙම දිස්ත්‍රික්කයේ සමීක්ෂණ දත්ත ඇති බෝග'
        view['summary'] = ', '.join(name(c) for c in fact['candidate_crops'])
        view['note'] = 'සමීක්ෂණ ආවරණයෙන් ඔබේ ක්ෂේත්‍රයට හොඳම බෝගය තීරණය කළ නොහැක.'
    elif tool == 'survey_seed_reference' and 'scaled_quantity' in fact:
        unit = 'කි.ග්‍රෑ.' if fact['unit'].lower() in ['kg', 'kgs', 'kilograms'] else fact['unit']
        view['headline'] = f"පසුගිය බීජ භාවිත යොමුව: {fact['scaled_quantity']:g} {unit}"
        view['summary'] = f"ඔබේ අක්කර {fact['area_acres']:g} සඳහා පරිමාණය කර ඇත."
        view['note'] = 'මෙය නිර්දේශිත බීජ අනුපාතයක් නොවේ. බෑග් හෝ පැළ ප්‍රමාණ කිලෝග්‍රෑම් බවට අනුමානයෙන් හරවා නැත.'
    elif tool == 'explain_limits':
        view['headline'] = 'වියදම් සංසන්දනයට සහ අයවැය සැලසුම් කිරීමට උදව් කළ හැක'
        view['summary'] = 'බීජ යොමු, වියදම්, පසුගිය මිල දත්ත සහ බෝග වාර්තා ගැන විමසන්න.'
        view['note'] = 'ලාභය සහතික කිරීම, ක්ෂේත්‍රයට සුදුසුකම තහවුරු කිරීම හෝ පොහොර සහ පළිබෝධනාශක මාත්‍රා නිර්දේශ කිරීම කළ නොහැක.'
    elif tool == 'doa_variety_reference':
        view['headline'] = 'කෘෂිකර්ම දෙපාර්තමේන්තුවේ ප්‍රභේද තොරතුරු'
        if fact['variety']:
            view['headline'] += ' · ' + fact['variety']
        view['points'] = fact['points']
        view['note'] = 'ප්‍රභේදය සහ සිටුවීමේ ක්‍රමය ඔබේ ක්ෂේත්‍රයට ගැළපේදැයි තහවුරු කරන්න.'
        if fact['stale']:
            view['note'] += ' පෙන්වන්නේ කලින් ලබාගත් දත්තයි.'
    elif tool == 'search_crop_knowledge' and fact.get('excerpts'):
        view['headline'] = f"{name(ctx.get('crop'))} සඳහා වගා දිනදර්ශන තොරතුරු"
        view['summary'] = 'මූලාශ්‍රයේ මුල් කොටස් ඉංග්‍රීසියෙන් විස්තර යටතේ තබා ඇත.'
        details.extend(fact['excerpts'])
        view['note'] = 'මූලාශ්‍ර උපුටා දැක්වීම් සඳහා සමාලෝචිත සිංහල පරිවර්තනයක් තවම නැත. වගා කාලය සහ ක්‍රම ප්‍රාදේශීයව තහවුරු කරන්න.'
    else:
        view['headline'] = 'මෙම පිළිතුර සඳහා සමාලෝචිත සිංහල ආකෘතියක් තවම නැත'
        view['summary'] = 'ඉංග්‍රීසි පිළිතුර භාෂා බොත්තමෙන් බලන්න. ගණන් හෝ උපදෙස් අනුමානයෙන් පරිවර්තනය කර නැත.'
        view['kind'] = 'unavailable'
    if len(calls) > 1 and len(calls) == len(facts):
        parts = [render_sinhala({**result, 'tool_calls': [call], 'facts': [data]}) for call, data in zip(calls, facts)]
        view['headline'] = 'ඔබේ ගොවිපළ යෙදවුම් ගණන්'
        view['points'] = [p['presentation']['headline'] for p in parts]
        view['note'] = 'බීජ ප්‍රමාණ පසුගිය යොමු වන අතර මිලදී ගැනීමේ ගණන් ඔබේ මිල ගණන් මත පදනම් වේ. අවශ්‍යතා ප්‍රාදේශීයව තහවුරු කරන්න.'
        details = [p['answer'] for p in parts]
    body = [view['headline'], view['summary'], *('• ' + p for p in view['points']), view['note'], view['next_step'], *details]
    answer = '\n'.join(p for p in body if p)
    # Speak the concise answer and its qualification; detailed figures are opt-in.
    view['speech_text'] = ' '.join(p for p in [view['headline'], view['summary'], view['note'], view['next_step']] if p)
    return {'answer': answer, 'presentation': view, 'review_notice': REVIEW}


def bilingual_result(result, language):
    from agent.answer_presentation import present_answer
    from agent.llm_agent.number_guard import extract_numbers_from_text, number_matches
    english = {'answer': result['answer'], 'presentation': present_answer(result, 'en')}
    sinhala = render_sinhala(result)
    # Translations may omit detail, but cannot introduce numeric claims absent
    # from the already-validated English answer or its displayed presentation.
    english_text = ' '.join([english['answer'], *[str(v) for v in english['presentation'].values()]])
    allowed = [value for _, value in extract_numbers_from_text(english_text)]
    translated_text = ' '.join([sinhala['answer'], sinhala['presentation']['speech_text']])
    unexpected = [token for token, value in extract_numbers_from_text(translated_text)
                  if not number_matches(value, allowed, rtol=1e-9, atol=1e-8)]
    valid = not unexpected
    translations = {'en': english}
    if valid:
        translations['si'] = sinhala
    selected = translations.get(language, english)
    return {**result, **selected, 'translations': translations,
            'translation_validation': {'is_valid': valid, 'method': 'validated_source_number_preservation', 'unexpected_numbers': unexpected}}
