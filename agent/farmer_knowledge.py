"""Source-bound farmer questions and arithmetic. No generated agronomic numbers.

Only registered calendar fields and cleaned survey rows are read. Historical
references are not treated as current prices or field-specific prescriptions.
"""
from functools import lru_cache
from pathlib import Path
import csv
import hashlib
import json
import math
import re

from agent.tools.normalizer import CROP_CATALOG, DISTRICT_CATALOG
from datetime import date, datetime, timedelta, timezone
from agent.conversation_fields import RESET, area_mentioned, positive_details

ROOT = Path(__file__).resolve().parents[1]
CALENDARS = ROOT / 'src/data/calendars'
SURVEY = ROOT / 'COC folder/data/processed/coc_model_ready.csv'
PRICE_SOURCE = {'id': 'cb51000000000001', 'title': 'CBSL retail price series and frozen forecast pipeline',
                'path': 'Price folder/veg_price_forecasting/backend/inference.py',
                'year': None, 'evidence_status': 'dated_retail_series_and_model_output'}


def has(text, phrase):
    return re.search(r'(?<!\w)' + re.escape(phrase.lower()) + r'(?!\w)', text.lower()) is not None


def mention(text, catalog):
    matches = []
    for name, meta in catalog.items():
        aliases = [name, meta.get('sinhala', ''), *meta.get('variants', [])]
        matched = [a for a in aliases if a and has(text, a)]
        if matched:
            matches.append((max(map(len, matched)), name))
    return max(matches, default=(0, None))[1]


def number(value):
    try:
        result = float(str(value).replace(',', ''))
        return result if math.isfinite(result) and result >= 0 else None
    except (ValueError, TypeError):
        return None


def context_from(messages):
    context = {}
    for text in messages:
        original = text
        if RESET.search(text): context.clear()
        text = positive_details(text, [CROP_CATALOG, DISTRICT_CATALOG])
        for field, catalog in [('crop', CROP_CATALOG), ('district', DISTRICT_CATALOG)]:
            old = context.get(field)
            if old:
                meta = catalog.get(old, {})
                aliases = [old, meta.get('sinhala', ''), *meta.get('variants', [])]
                if any(re.search(r'\bnot\s+(?:an?\s+)?' + re.escape(a.lower()) + r'(?!\w)', original.lower()) for a in aliases if a):
                    context.pop(field, None)
                    if field == 'district':
                        context.pop('zone', None); context.pop('irrigation', None)
                    else: context.pop('method', None)
            value = mention(text, catalog)
            if value:
                if field == 'district' and context.get('district') and value != context['district']:
                    context.pop('zone', None)
                    context.pop('irrigation', None)
                context[field] = value
        for value, aliases in [('Maha', ['maha', 'මහ']), ('Yala', ['yala', 'යල'])]:
            if any(has(text, a) for a in aliases): context['season'] = value
        for value, aliases in [('dry', ['dry zone', 'dry', 'වියළි']), ('wet', ['wet zone', 'wet', 'තෙත්']), ('intermediate', ['intermediate', 'අතරමැදි'])]:
            if context.get('zone') == value and re.search(r'\bnot\s+' + value + r'\b', original.lower()): context.pop('zone', None)
            if any(has(text, a) for a in aliases): context['zone'] = value
        if re.search(r'\bnot\s+(irrigated|rain[ -]?fed)\b', original.lower()): context.pop('irrigation', None)
        if re.search(r'\b(no|without|not using|do not have|don.t have)\s+(?:any\s+)?irrigation\b', original.lower()) or re.search(r'\brain[ -]?fed\b', text):
            context['irrigation'] = 'Rainfed'
        elif re.search(r'\birrigated\b|\b(?:have|using|with)\s+irrigation\b', text):
            context['irrigation'] = 'Irrigated'
        if re.search(r'\b(unspecified|not specified|not recorded)\b', original.lower()):
            context['irrigation'] = 'Unspecified'
        if any(word in original for word in ['වැසි ජලය', 'වර්ෂාපෝෂිත', 'වාරි ජලය නැහැ', 'වාරි ජලය නැත']):
            context['irrigation'] = 'Rainfed'
        elif any(word in original for word in ['වාරි ජලය', 'වාරිමාර්ග', 'ජල සම්පාදනය']):
            context['irrigation'] = 'Irrigated'
        area = area_mentioned(original)
        if area is not None: context['area_acres'] = area
        # A zone or irrigation change invalidates method selection from an earlier crop.
        if mention(text, CROP_CATALOG) and mention(text, CROP_CATALOG) != context.get('_last_crop'):
            context.pop('method', None)
            context['_last_crop'] = context['crop']
        selectors = ['broadcasting', 'broadcast', 'transplanting', 'parachute', 'nadu', 'samba',
                     'hybrid', 'open pollinated', 'ruwan', 'bhadra', 'aruna', 'rows', 'nursery',
                     'වැපිරීම', 'පැළ සිටුවීම', 'නාඩු', 'සම්බා']
        found = [x for x in selectors if has(text.replace('-', ' '), x)]
        if re.search(r'\bnot\s+(?:a\s+)?(?:hybrid|broadcasting|transplanting)', original.lower()): context.pop('method', None)
        if found: context['method'] = ' '.join(found)
        horizon = re.search(r'\b(\d+)\s*weeks?\b', text.lower())
        if horizon: context['horizon_weeks'] = int(horizon.group(1))
        elif 'next week' in text.lower(): context['horizon_weeks'] = 1
        elif any(has(text, w) for w in ['latest', 'today', 'current']): context.pop('horizon_weeks', None)
        year = re.search(r'\b(20\d{2})\b', text)
        if year: context['reference_year'] = int(year.group(1))
        exchange = re.search(r'(?:usd\s*/\s*lkr|exchange rate)\s*(?:is|=|:)?\s*(\d+(?:\.\d+)?)', text)
        if exchange: context['usd_lkr_rate'] = float(exchange.group(1))
    context.pop('_last_crop', None)
    return context


@lru_cache(maxsize=1)
def calendars():
    result = []
    for path in sorted(CALENDARS.rglob('*.json')):
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        if data.get('zones') and data.get('app_crop'):
            result.append((path, data))
    return result


@lru_cache(maxsize=1)
def surveys():
    with SURVEY.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def source(path, data=None, row=None):
    relative = path.relative_to(ROOT).as_posix()
    locator = f"{relative}:{row.get('Source_File')}:{row.get('Source_Sheet')}:{row.get('Year_Range')}:{row.get('Season')}" if row else relative
    result = {'id': hashlib.sha256(locator.encode()).hexdigest()[:16], 'path': relative,
              'title': f"DOA crop calendar — {data.get('app_crop')} ({', '.join(data.get('zones', []))})" if data else 'DOA cultivation survey',
              'year': data.get('source_year') if data else row.get('Year_Range'),
              'evidence_status': 'historical_transcription; expert_review_pending' if data else 'historical_survey'}
    if data:
        result['original'] = data.get('source_file')
        result['tiles'] = data.get('tile_sources', {})
    else:
        result.update(original=row.get('Source_File'), sheet=row.get('Source_Sheet'), season=row.get('Season'))
    return result


def selected_calendars(context):
    crop = context.get('crop')
    target = CROP_CATALOG.get(crop, {}).get('calendar_name') or crop
    results = [(p, d) for p, d in calendars() if d.get('app_crop') in {crop, target} or d.get('crop') in {crop, target}]
    if context.get('zone'): results = [(p, d) for p, d in results if context['zone'] in d['zones']]
    if context.get('irrigation'):
        results = [(p, d) for p, d in results if context['irrigation'].lower() in [x.lower() for x in d.get('irrigation', [])]]
    return results


def matching_rows(context):
    # Never substitute another district, season, crop or irrigation regime.
    return [row for row in surveys() if all(not context.get(key) or str(row.get(column, '')).lower() == str(context[key]).lower()
            for key, column in [('crop', 'Crop'), ('district', 'District'), ('season', 'Season'), ('irrigation', 'Irrigation_Type')])]


def result(answer, tool, facts=None, sources=None, context=None, language='en', status='answered'):
    sources = list({item['id']: item for item in sources or []}.values())
    if language == 'si':
        answer = 'මෙම මූලාශ්‍රවල විස්තර දැනට ඉංග්‍රීසියෙන් පෙන්වයි. සිංහල පරිවර්තනය තවම සමාලෝචනය කර නැත.\n\n' + answer
    return {'answer': answer, 'tool_calls': [{'name': tool, 'arguments': context or {}}],
            'facts': [facts or {}], 'sources': sources, 'farm_context': context or {},
            'answer_status': status, 'validation': {'is_valid': True, 'method': 'source_bound_calculation',
            'note': 'Literal registered evidence and deterministic arithmetic; not agronomic certification.'}}


def clarify(text, tool, context, language):
    return result(text, tool, context=context, language=language, status='needs_details')


def survey_seed_reference(context, language):
    required = [k for k in ['district', 'season', 'irrigation', 'area_acres'] if not context.get(k)]
    if required:
        return clarify('No matching seed-rate calendar is registered for that crop and zone. To look up historical survey seed use instead, provide: ' + ', '.join(required).replace('_', ' ') + '. Observed use is not a planting recommendation.', 'survey_seed_reference', context, language)
    if not 0 < context['area_acres'] <= 10000:
        return clarify('Please provide a positive land area in acres or hectares.', 'survey_seed_reference', context, language)
    rows = matching_rows(context)
    if not rows:
        return result('No matching seed survey exists for the supplied crop, district, season and irrigation. I will not substitute another location.', 'survey_seed_reference', context=context, language=language, status='no_evidence')
    row = max(rows, key=lambda r: (number(r.get('Year_Start')) or 0, number(r.get('Year_End')) or 0))
    qty, unit = number(row.get('Seed_Quantity')), row.get('Seed_Unit', '').strip()
    refs = [source(SURVEY, row=row)]
    if qty is None or not unit:
        return result(f"Seed quantity or unit is missing in the latest matched survey ({row['Year_Range']}). No kg value is assumed.", 'survey_seed_reference', sources=refs, context=context, language=language, status='no_evidence')
    total = round(qty * context['area_acres'], 3)
    facts = {'quantity_per_acre': qty, 'unit': unit, 'scaled_quantity': total, 'area_acres': context['area_acres']}
    answer = f"Historical seed-use observation: {context['crop']}, {context['district']}, {context['season']}, {context['irrigation']}, survey {row['Year_Range']}.\nRecorded use: {qty:g} {unit}/acre × {context['area_acres']:g} acres = {total:g} {unit}."
    if unit.lower() not in ['kg', 'kgs', 'kilogram', 'kilograms']:
        answer += '\nThis unit is not kg. I do not convert bags, plants or other units into kg without an explicit conversion.'
    answer += '\nThis scales observed survey use for comparison; it does not establish how much seed your variety, method or germination rate requires. Confirm a current planting rate locally. No current seed price is assumed.'
    return result(answer, 'survey_seed_reference', facts, refs, context, language)


def seed_requirements(context, language):
    if not context.get('crop'):
        return clarify('Which crop are you planting, how much land, and in which agro-ecological zone? Seed needs also depend on variety and planting method.', 'seed_requirements', context, language)
    entries = selected_calendars(context)
    if not entries:
        # A calendar exists for this crop but not the requested zone: do not
        # switch to another zone or disguise survey use as a recommendation.
        if context.get('zone') and selected_calendars({k:v for k,v in context.items() if k not in ['zone', 'irrigation']}):
            return result('No seed-rate calendar matches the supplied zone and irrigation. I will not substitute another zone or regime.', 'seed_requirements', context=context, language=language, status='no_evidence')
        return survey_seed_reference(context, language)
    if not context.get('zone'):
        return clarify('Please specify the agro-ecological zone (dry, intermediate, or wet). I do not infer the zone from a district, which can contain several zones.', 'seed_requirements', context, language)
    area = context.get('area_acres')
    if area is None or not 0 < area <= 10000:
        return clarify('What is your planting area in acres or hectares? Please use a positive area. Also tell me the variety or planting method if known.', 'seed_requirements', context, language)
    options, refs, seen = [], [], set()
    selector = context.get('method', '')
    for path, data in entries:
        refs.append(source(path, data))
        for item in data.get('seed_requirement', []):
            label = f"{item.get('method', '')} — {item.get('type') or 'seed'}"
            # Maize's relay gingelly entry belongs to a different crop.
            if 'alternative_crop' in label or 'economics' in label.lower(): continue
            notes = item.get('notes') or ''
            low = high = number(item.get('kg_ac'))
            # Preserve printed kg/ac ranges instead of trusting stored midpoints.
            interval = re.search(r'(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*kg\s*/\s*ac', notes, re.I)
            hectare_interval = re.search(r'(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)\s*kg\s*/\s*ha', notes, re.I)
            if '2 1/2 - 3 kg' in notes: low, high = 2.5, 3.0
            elif interval: low, high = map(float, interval.groups())
            elif hectare_interval: low, high = [float(v) / 2.4710538147 for v in hectare_interval.groups()]
            if low is None: continue
            # Explicit optional selectors narrow choices, not fabricate a default.
            haystack = (label + ' ' + notes).lower().replace('_', ' ').replace('-', ' ')
            filters = [('nadu', 'nadu'), ('samba', 'samba'), ('නාඩු', 'nadu'), ('සම්බා', 'samba'),
                       ('hybrid', 'hybrid'), ('open pollinated', 'open pollinated'), ('broadcast', 'broadcast'),
                       ('parachute', 'parachute'), ('rows', 'rows'), ('transplanting', 'planting')]
            if any(a in selector and b not in haystack for a, b in filters): continue
            if 'broadcast' in selector and 'parachute' not in selector and 'parachute' in haystack: continue
            if 'planting' in selector and 'transplanting' not in selector and 'planting' not in haystack: continue
            key = (label, low, high)
            if key in seen: continue
            seen.add(key)
            options.append({'method': label, 'rate_low_kg_ac': low, 'rate_high_kg_ac': high,
                            'total_low_kg': round(low * area, 3), 'total_high_kg': round(high * area, 3),
                            'source_id': refs[-1]['id']})
    if not options:
        return result('No unambiguous registered seed rate matches that method. Please check the variety/method or consult the source calendar; I will not invent a rate.', 'seed_requirements', sources=refs, context=context, language=language, status='no_evidence')
    lines = [f"Historical calendar seed reference for {context['crop']}, {context['zone']} zone, {area:g} acres:"]
    for entry in options:
        rate = f"{entry['rate_low_kg_ac']:g}–{entry['rate_high_kg_ac']:g}" if entry['rate_low_kg_ac'] != entry['rate_high_kg_ac'] else f"{entry['rate_low_kg_ac']:g}"
        total = f"{entry['total_low_kg']:g}–{entry['total_high_kg']:g}" if entry['total_low_kg'] != entry['total_high_kg'] else f"{entry['total_low_kg']:g}"
        lines.append(f"• {entry['method']}: {rate} kg/acre × {area:g} acres = {total} kg.")
    if len(options) > 1: lines.append('These are alternatives, not quantities to add together. Which variety and planting method will you use?')
    lines.append('These are historical transcribed calendar values, pending expert review. Confirm the rate, germination and local field conditions before purchasing; no current seed price is assumed.')
    return result('\n'.join(lines), 'seed_requirements', {'options': options}, refs, context, language)


def fertilizer_cost(context, messages, language):
    # Prices and quantities must be together explicitly supplied by the farmer.
    items = {}
    pattern = r'\b(urea|tsp|mop)\s+(\d[\d,]*(?:\.\d+)?)\s*kg\s*(?:at|@)\s*(?:rs\.?|lkr)?\s*(\d[\d,]*(?:\.\d+)?)\s*(?:/|per)\s*kg'
    for message in messages[-1:]:
        for product, quantity, price in re.findall(pattern, message.lower()):
            qty, unit_price = number(quantity), number(price)
            if qty is not None and unit_price is not None:
                items[product] = {'product': product.upper(), 'quantity_kg': qty, 'price_lkr_kg': unit_price, 'subtotal_lkr': round(qty * unit_price, 2)}
    if items:
        total = round(sum(item['subtotal_lkr'] for item in items.values()), 2)
        lines = ['Fertilizer purchase budget using only the total quantities and prices you supplied:']
        lines.extend(f"• {v['product']}: {v['quantity_kg']:g} kg × LKR {v['price_lkr_kg']:g}/kg = LKR {v['subtotal_lkr']:,.2f}" for v in items.values())
        lines.append(f"Subtotal for these listed products: LKR {total:,.2f}. This excludes other inputs, transport and application labour. Quantities are not multiplied by acreage again. This is a purchase calculation, not a dose recommendation.")
        return result('\n'.join(lines), 'fertilizer_purchase_budget', {'items': list(items.values()), 'total_lkr': total, 'basis': 'user_supplied_total_quantities_and_prices'}, context=context, language=language)
    required = [key for key in ['crop', 'district', 'season', 'irrigation', 'area_acres'] if not context.get(key)]
    if required:
        return clarify('For a historical fertilizer spending reference, please provide: ' + ', '.join(required).replace('_', ' ') + '. For a purchase budget instead, give each product’s total quantity and current price, for example “urea 100 kg at LKR 150/kg”. I cannot determine a field-specific dose from a cost survey.', 'fertilizer_cost_reference', context, language)
    if not 0 < context['area_acres'] <= 10000:
        return clarify('Please provide a positive planting area in acres or hectares.', 'fertilizer_cost_reference', context, language)
    rows = matching_rows(context)
    if not rows:
        return result('No matching survey record exists for that crop, district, season and irrigation combination. No other district has been substituted.', 'fertilizer_cost_reference', context=context, language=language, status='no_evidence')
    # Select the latest matched row, even if incomplete; never silently use an older complete one.
    row = max(rows, key=lambda r: (number(r.get('Year_Start')) or 0, number(r.get('Year_End')) or 0))
    components, missing = [], []
    for product in ['Urea', 'TSP', 'MOP']:
        total_qty = number(row.get(f'Fertilizer_{product}_Qty'))
        total_price = number(row.get(f'Fertilizer_{product}_Price'))
        if total_qty is not None and total_price is not None:
            components.append({'product': product, 'quantity_kg_ac': total_qty, 'unit_price_lkr': total_price,
                               'cost_per_acre_lkr': round(total_qty * total_price, 2)})
        else:
            # Use basal/top only if both stages have quantities, with prices for nonzero stages.
            stages = [(number(row.get(f'Fertilizer_{stage}_{product}_Qty')), number(row.get(f'Fertilizer_{stage}_{product}_Price'))) for stage in ['Basal', 'Top']]
            if all(q is not None and (q == 0 or p is not None) for q, p in stages):
                components.append({'product': product, 'cost_per_acre_lkr': round(sum(q * (p or 0) for q, p in stages), 2), 'stages': stages})
            else: missing.append(product)
    area = context['area_acres']
    subtotal = round(sum(v['cost_per_acre_lkr'] for v in components) * area, 2)
    lines = [f"Historical fertilizer spending reference: {context['crop']}, {context['district']}, {context['season']}, {context['irrigation']}, survey {row['Year_Range']}."]
    lines.extend(f"• {v['product']}: LKR {v['cost_per_acre_lkr']:,.2f}/acre × {area:g} acres = LKR {v['cost_per_acre_lkr'] * area:,.2f}." for v in components)
    if components: lines.append(f"Recorded-component subtotal for {area:g} acres: LKR {subtotal:,.2f}.")
    if missing: lines.append('Missing/incomplete quantity–price data for: ' + ', '.join(missing) + '. Missing values are unknown, not zero; this is not a complete fertilizer bill.')
    lines.append('Survey quantities describe historical farmer use, not recommended doses. Prices are historical, not today’s supplier quotes. Send confirmed total kg and current LKR/kg for a purchase budget. Material cost includes more than fertilizer and is not used as a fertilizer estimate.')
    return result('\n'.join(lines), 'fertilizer_cost_reference', {'components': components, 'missing': missing, 'recorded_subtotal_lkr': subtotal if components else None, 'area_acres': area}, [source(SURVEY, row=row)], context, language, 'answered' if components else 'no_evidence')


def district_options(context, language):
    district = context.get('district')
    if not district:
        return clarify('Which district and local area are you in? Also tell me your agro-ecological zone, season, water access, area and budget so we can narrow the options.', 'district_crop_evidence', context, language)
    rows = matching_rows({k: v for k, v in context.items() if k in ['district', 'season', 'irrigation']})
    crops = sorted({r['Crop'] for r in rows})
    matches, refs = [], []
    for path, data in calendars():
        regions = [r for r in data.get('regions', []) if has(r, district)]
        if regions and (not context.get('zone') or context['zone'] in data['zones']):
            matches.append({'crop': data['app_crop'], 'regions': regions, 'zones': data['zones']})
            refs.append(source(path, data))
    lines = [f"For {district}, I can help build a shortlist, but district alone does not establish the best crop for your field."]
    if crops:
        lines.append('Crops observed in the matching DOA cost surveys: ' + ', '.join(crops) + '. This describes survey coverage, not suitability or a profit ranking.')
        refs.extend(source(SURVEY, row=r) for r in rows if r == max([x for x in rows if x['Crop'] == r['Crop']], key=lambda x: number(x.get('Year_Start')) or 0))
    else: lines.append('No matching cost-survey crop records were found for the supplied filters.')
    if matches:
        lines.append('Calendar entries that explicitly mention this district:')
        lines.extend(f"• {v['crop']}: {'; '.join(v['regions'])} ({', '.join(v['zones'])} zone)." for v in matches)
    else: lines.append('No registered calendar explicitly matches this district and supplied zone. I will not infer suitability from a neighbouring area.')
    lines.append('What is your village/local agro-ecological zone, intended season, irrigation access, land area, soil/drainage condition and budget? After those are confirmed, we can compare supported costs and historical margins. Market prices and field suitability still need local confirmation.')
    return result('\n'.join(lines), 'district_crop_evidence', {'survey_crops': crops, 'calendar_matches': matches, 'suitability_validated': False}, refs, context, language)


def search_calendar(context, message, language):
    if not context.get('crop'):
        return clarify('Which crop and zone should I look up? I can search the registered calendar’s planting windows, varieties, operations and historical seasonal context.', 'search_crop_knowledge', context, language)
    if not context.get('zone'):
        return clarify('Which agro-ecological zone is your field in: dry, intermediate or wet? Calendar records differ by zone.', 'search_crop_knowledge', context, language)
    entries = selected_calendars(context)
    query = message.lower()
    topic = ('varieties' if any(w in query for w in ['variet', 'වර්ග', 'ප්‍රභේද']) else
             'weather' if any(w in query for w in ['weather', 'rainfall', 'වැසි', 'කාලගුණ']) else
             'spacing' if 'spacing' in query else
             'windows' if any(w in query for w in ['when to plant', 'planting window', 'calendar', 'සිටුවන කාල', 'වපුරන කාල']) else 'operations')
    excerpts, refs = [], []
    for path, data in entries:
        refs.append(source(path, data))
        if topic == 'weather':
            excerpts.append('Historical seasonal weather symbols (not a live forecast): ' + json.dumps(data.get('weather_by_month') or 'Unavailable', ensure_ascii=False))
        for sc in data.get('scenarios', []):
            if topic == 'varieties':
                text = ', '.join(v.get('name', '') for v in sc.get('varieties', []))
                if text: excerpts.append(f"{sc.get('label', sc.get('scenario'))}: {text}")
            elif topic == 'spacing':
                spacings = sc.get('derived', {}).get('spacings')
                if spacings: excerpts.append(f"{sc.get('label')}: {json.dumps(spacings, ensure_ascii=False)}")
            elif topic == 'windows':
                for w in sc.get('season_windows', []):
                    if context.get('season') and context['season'].lower() not in str(w.get('season', '')).lower(): continue
                    excerpts.append(f"{sc.get('label')}, {w.get('season')}: planting window {json.dumps(w.get('plant_from'))} to {json.dumps(w.get('plant_to'))}; transcription verified={w.get('verified', False)}.")
            elif topic == 'operations':
                tokens = set(re.findall(r'\w{3,}', query)) - {'what', 'about', 'tell', 'does', 'with', 'this', 'that', 'grow', 'crop', 'zone'}
                for op in sc.get('operations', []):
                    text = op.get('details') or op.get('label') or ''
                    if any(w in text.lower() for w in ['fertiliz', 'urea', 'pesticid', 'spray', 'chemical']): continue
                    score = sum(re.search(r'(?<!\w)' + re.escape(token) + r'\w*', text.lower()) is not None for token in tokens)
                    if score: excerpts.append((score, f"{sc.get('label')}: {text}"))
    if topic == 'operations': excerpts = [text for _, text in sorted(excerpts, key=lambda v: v[0], reverse=True)]
    excerpts = list(dict.fromkeys(excerpts))[:6]
    if not excerpts:
        return result('I could not find a matching passage in the registered crop calendars for this question. I can answer source-backed seed, cost, survey, planting and variety questions, but I cannot reliably answer every agricultural question from the current collection.', 'search_crop_knowledge', sources=refs, context=context, language=language, status='no_evidence')
    answer = f"Historical calendar reference for {context['crop']}, {context['zone']} zone:\n" + '\n'.join('• ' + text for text in excerpts)
    answer += '\nThese are source transcriptions, not a current weather forecast or field-specific prescription. Unverified timings require confirmation against the original calendar and local conditions.'
    return result(answer, 'search_crop_knowledge', {'excerpts': excerpts}, refs, context, language)


def get_price_service():
    # Reuse the initialized application service; no chdir, second pipeline or
    # fabricated interval fallback from the legacy standalone price wrapper.
    from profit_engine.api import forecaster_service
    return forecaster_service


def market_price(context, message, language):
    crop = context.get('crop')
    if not crop:
        return clarify('Which crop do you want a price reference for? For a forecast, specify 1, 4, 8 or 12 weeks from the model origin.', 'market_price_evidence', context, language)
    commodity = CROP_CATALOG.get(crop, {}).get('price_name')
    if not commodity:
        return result('No registered retail price model exists for this crop. Historical farm-gate survey prices, when available in the cost tools, are a different price basis.', 'market_price_evidence', context=context, language=language, status='no_evidence')
    forecast = any(w in message.lower() for w in ['forecast', 'predict', 'next', 'weeks', 'අනාවැකි']) or context.get('horizon_weeks') is not None
    horizon = context.get('horizon_weeks')
    if forecast and horizon not in [1, 4, 8, 12]:
        return clarify('Choose a supported forecast horizon: 1, 4, 8 or 12 weeks from the stored model origin. These are dated retail benchmarks, not guaranteed future farm-gate prices.', 'market_price_evidence', context, language)
    service = get_price_service()
    if service is None:
        return result('The market price service is unavailable. No estimate has been substituted.', 'market_price_evidence', context=context, language=language, status='no_evidence')
    try:
        if forecast:
            data = service.get_forecast(vegetable=commodity, horizon=horizon, model='selected')
            point = number(data.get('point_forecast'))
            if point is None: raise ValueError('Invalid point forecast')
            lines = [f"{crop}: stored retail forecast LKR {point:,.2f}/{data['unit']}. Origin: {data['origin_date']}; target: {data['target_date']}; horizon: {horizon} weeks. Model: {data['model_used']}."]
            interval = data.get('interval_80')
            if interval is not None and number(interval.get('lo')) is not None and number(interval.get('hi')) is not None:
                lines.append(f"Model-supplied 80% interval: LKR {interval['lo']:,.2f}–{interval['hi']:,.2f}/{data['unit']}.")
            else: lines.append('A calibrated interval is unavailable; none is invented.')
            today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
            if date.fromisoformat(str(data['target_date'])[:10]) < today:
                lines.append('The target date is already in the past. Treat this as an archived forecast, not a forecast for today or next week.')
        else:
            data = service.get_history(vegetable=commodity, weeks=0)
            if not data.get('history'): raise ValueError('Missing history')
            data = {**data, 'history': data['history'][-1:]}
            latest = data['history'][-1]
            lines = [f"{crop}: latest stored retail observation LKR {latest['price']:,.2f}/{data['unit']} dated {latest['date']}. This is the latest record in this dataset, not a verified live price today."]
    except (ValueError, RuntimeError, KeyError, TypeError):
        return result('No usable price observation or forecast was returned for these inputs. No fallback price or uncertainty range has been invented.', 'market_price_evidence', context=context, language=language, status='no_evidence')
    lines.append('These are national retail benchmarks, not district-specific buying offers or the farm-gate price you will receive. Confirm a local buyer quote before a profit calculation.')
    return result('\n'.join(lines), 'market_price_evidence', data, [PRICE_SOURCE], context, language)


def identify_intent(message):
    text = message.lower()
    if 'retail' in text and any(word in text for word in ['price', 'forecast']): return 'price'
    if any(w in text for w in ['pesticid', 'insecticid', 'fungicid', 'spray', 'reduce fertilizer', 'cut fertilizer', 'less urea', 'reduce urea', 'කෘමිනාශක', 'පොහොර මාත්‍රාව අඩු', 'යූරියා අඩු']): return 'restricted'
    if any(w in text for w in ['fertiliz', 'fertilis', 'urea', 'tsp', 'mop', 'පොහොර', 'යූරියා']): return 'fertilizer'
    if any(w in text for w in ['seed', 'seeds', 'බීජ', 'බිජ']): return 'seed'
    if any(w in text for w in ['suited', 'suitable', 'best for me', 'best crop', 'can i grow', 'what should i grow', 'which crop', 'සුදුසු', 'වගා කළ හැකි']): return 'district'
    if any(w in text for w in ['price', 'මිල']) and not any(w in text for w in ['seasonality', 'peak', 'lowest', 'highest', 'break-even', 'break even', 'compare', 'profit']): return 'price'
    if any(w in text for w in ['calendar', 'variet', 'planting method', 'land preparation', 'how to plant', 'when to plant', 'spacing', 'irrigat', 'harvest', 'weather', 'rainfall', 'ප්‍රභේද', 'අස්වනු', 'කාලගුණ']):
        if not any(w in text for w in ['cost', 'spent', 'benchmark', 'optimi', 'compare', 'වියදම']): return 'calendar'
    return None


def answer_farmer_question(message, history=None, language='en'):
    """Return None to retain the existing cost/optimization agent path."""
    messages = [*(history or [])[-6:], message]
    for index, text in enumerate(messages):
        if RESET.search(text): messages = messages[index:]
    history = messages[:-1]
    context = context_from(messages)
    intent = identify_intent(message)
    # General crop questions search registered passages, while numerical cost,
    # price and optimizer queries stay with their existing deterministic tools.
    if not intent and context.get('crop') and re.search(r'\b(how|what|when|tell|explain)\b', message.lower()) and not any(w in message.lower() for w in ['cost', 'price', 'profit', 'spent', 'benchmark', 'optimiz', 'optimis', 'compar', 'supported']):
        intent = 'calendar'
    detail_reply = (intent == 'calendar' and context_from([message]).get('area_acres') is not None
                    and not re.search(r'\b(how|what|when|which|why|tell|explain)\b', message.lower())
                    and '?' not in message)
    if (not intent or detail_reply) and history and context_from([message]):
        # Carry a pending knowledge topic across explicit farm-detail replies.
        for previous in reversed(history[-6:]):
            previous_intent = identify_intent(previous)
            if previous_intent == 'calendar' and context_from([previous]).get('area_acres') is not None and not re.search(r'\b(how|what|when|which|why)\b', previous.lower()):
                continue
            if previous_intent:
                intent = previous_intent
                break
    if intent in (None, 'restricted'): return None
    if intent == 'fertilizer' and any(word in message.lower() for word in ['seed', 'බීජ', 'බිජ']):
        parts = [seed_requirements(context, language), fertilizer_cost(context, messages, language)]
        combined = result('\n\n'.join(p['answer'] for p in parts), 'combined_farm_inputs',
                          sources=[s for p in parts for s in p['sources']], context=context)
        combined['tool_calls'] = [call for p in parts for call in p['tool_calls']]
        combined['facts'] = [fact for p in parts for fact in p['facts']]
        combined['answer_status'] = 'needs_details' if any(p['answer_status'] == 'needs_details' for p in parts) else 'answered'
        return combined
    if intent == 'seed': return seed_requirements(context, language)
    if intent == 'fertilizer': return fertilizer_cost(context, messages, language)
    if intent == 'district': return district_options(context, language)
    if intent == 'price': return market_price(context, message, language)
    return search_calendar(context, message, language)


def source_record(source_id):
    """Resolve opaque citations only within the registered, public project corpus."""
    if source_id == PRICE_SOURCE['id']:
        return {'source': PRICE_SOURCE, 'basis': 'National retail; not district-specific farm-gate',
                'note': 'Origin, target, model and interval are returned with each forecast. Missing ranges are never fabricated.'}
    for path, data in calendars():
        ref = source(path, data)
        if ref['id'] == source_id:
            return {'source': ref, 'regions': data.get('regions'), 'seed_requirement': data.get('seed_requirement'),
                    'scenarios': [{k: sc.get(k) for k in ['label', 'season_windows', 'varieties', 'operations']} for sc in data.get('scenarios', [])]}
    for row in surveys():
        ref = source(SURVEY, row=row)
        if ref['id'] == source_id: return {'source': ref, 'record': row}
    return None
