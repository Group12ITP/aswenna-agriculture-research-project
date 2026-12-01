"""Bounded follow-up bridge to the existing cost tools and numerical guard."""
import re
from agent.farmer_knowledge import context_from, identify_intent, clarify, result, has, matching_rows
from agent.conversation_fields import RESET
from agent.tools.normalizer import CROP_CATALOG, DISTRICT_CATALOG


def cost_intent(message):
    text = message.lower()
    if identify_intent(text) in ['restricted', 'fertilizer', 'seed', 'price', 'district']:
        return None
    if re.search(r'\b(spent|benchmark|already paid|spending too high|cost normal)\b', text): return 'benchmark_cost'
    if re.search(r'\b(compare|rank|optimise|optimize)\b', text): return 'compare_scenarios'
    if re.search(r'\b(cost|cultivation expense|costs|growing budget)\b', text): return 'estimate_cost'
    if 'set me back' in text or (re.search(r'\b(how much|budget|expenses)\b', text) and re.search(r'\b(plant|grow|cultivate|cultivation|growing)\b', text)):
        return 'estimate_cost'
    if any(word in text for word in ['වියදම', 'වියදම්', 'වගා වියද', 'පිරිවැය', 'වැය', 'cost eka', 'kiyak yanawada']): return 'estimate_cost'
    return None


def ambiguity(message):
    """Ask when explicit alternatives are offered, rather than choosing one."""
    if not re.search(r'\bor\b', message.lower()): return None
    parts = re.split(r'\bor\b', message.lower())
    for key, catalog in [('crop', CROP_CATALOG), ('district', DISTRICT_CATALOG)]:
        from agent.farmer_knowledge import mention
        names = {mention(part, catalog) for part in parts} - {None}
        if len(names) > 1: return f'Which {key} should I use: ' + ' or '.join(sorted(names)) + '?'
    if has(message, 'Maha') and has(message, 'Yala'): return 'Which season should I use: Maha or Yala?'
    return None


def answer_cost_followup(message, history=None, language='en'):
    from agent.resource_planner import answer_resource_question
    resource_answer = answer_resource_question(message, history, language)
    if resource_answer is not None:
        return resource_answer
    history = (history or [])[-6:]
    # Apply reset boundaries to the topic as well as the values.
    messages = [*history, message]
    for index, text in enumerate(messages):
        if RESET.search(text): messages = messages[index:]
    history = messages[:-1]
    context = context_from(messages)
    if identify_intent(message) == 'restricted':
        return result('I can help with recorded costs and purchase budgets, but I cannot prescribe chemicals or recommend changing fertilizer doses. Please confirm treatment decisions with your agriculture officer.', 'explain_limits', context=context, language=language, status='no_evidence')
    ambiguous = ambiguity(message)
    if ambiguous:
        return clarify(ambiguous, 'confirm_farm_details', context, language)
    if RESET.search(message) and not context:
        return clarify('Let’s start fresh. What crop, district and land area would you like to discuss?', 'confirm_farm_details', context, language)
    intent = cost_intent(message)
    if not intent:
        # Only field corrections/details may carry the previous question's topic.
        if not context_from([message]) or identify_intent(message) in ['restricted', 'fertilizer', 'seed', 'price', 'district']:
            return None
        if re.search(r'\b(how|what|when|why|which)\b', message.lower()): return None
        for earlier in reversed(history):
            previous = cost_intent(earlier)
            if previous:
                intent = previous
                break
            if identify_intent(earlier): return None
    if not intent: return None
    if not context.get('irrigation') and all(context.get(k) for k in ['crop', 'district', 'season']):
        options = sorted({row['Irrigation_Type'] for row in matching_rows(context)})
        if options == ['Unspecified']:
            # This is a survey label, not an inference about the farmer's water.
            context['irrigation'] = 'Unspecified'
    required = ['district', 'season'] if intent == 'compare_scenarios' else ['crop', 'district', 'season', 'irrigation', 'area_acres']
    missing = [field for field in required if context.get(field) is None]
    if missing:
        return clarify('Please confirm ' + ', '.join(missing).replace('_', ' ') + ' so I can use the right cost records. I will keep the details you have already given.', 'confirm_farm_details', context, language)
    if intent != 'compare_scenarios' and not 0 < context['area_acres'] <= 10000:
        return clarify('Please give a positive land area in acres or hectares.', 'confirm_farm_details', context, language)
    if intent == 'estimate_cost' and not 2014 <= context.get('reference_year', 2025) <= 2030:
        return clarify('Please use a model reference year between 2014 and 2030.', 'confirm_farm_details', context, language)
    if intent == 'estimate_cost' and not 50 <= context.get('usd_lkr_rate', 310) <= 1000:
        return clarify('Please confirm the USD/LKR model input within its supported range of 50 to 1000.', 'confirm_farm_details', context, language)
    from agent.llm_agent.tools import execute_tool
    from agent.llm_agent.template_engine import render_fallback_from_tool
    from agent.llm_agent.number_guard import NumberGuard
    args = {key: context[key] for key in required}
    if intent == 'estimate_cost':
        args.update({key: context[key] for key in ['reference_year', 'usd_lkr_rate'] if key in context})
    if intent == 'benchmark_cost':
        spending = None
        for text in messages:
            match = re.search(r'\b(?:spent|paid|spending|cost me|reported cost)\s*(?:is\s*)?(?:rs\.?|lkr)?\s*([\d,]+(?:\.\d+)?)', text.lower())
            if match:
                amount = float(match.group(1).replace(',', ''))
                # Match the explicitly stated spending basis, never assume one.
                per_acre = bool(re.search(r'\bper acre\b|/ac(?:re)?\b', text.lower()))
                total = bool(re.search(r'\b(total|in total|altogether|for (?:the )?whole)\b', text.lower()))
                spending = (amount, 'per_acre' if per_acre else 'total' if total else None)
        if spending is None or spending[1] is None:
            return clarify('How much did you spend, and is that the total for your land or a per-acre amount?', 'confirm_farm_details', context, language)
        amount, basis = spending
        args['reported_cost'] = amount if basis == 'per_acre' else amount / context['area_acres']
    data = execute_tool(intent, args)
    answer = render_fallback_from_tool(intent, data, lang=language)
    if intent == 'compare_scenarios':
        answer += '\nThis comparison uses per-acre historical references; it does not scale the ranking to your land area or certify crop suitability.'
    calls = [{'name': intent, 'arguments': args}]
    validation = NumberGuard().validate(answer, [data], calls, message).to_dict()
    return {'answer': answer, 'facts': [data], 'tool_calls': calls, 'validation': validation,
            'farm_context': context, 'sources': [], 'answer_status': 'no_evidence' if data.get('status') in ['not_observed', 'not_supported', 'error'] else 'answered'}
