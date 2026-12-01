"""Small live integration smoke check, not agricultural/language accuracy."""
from pathlib import Path
import json
import time
import requests

BASE = 'http://127.0.0.1:8000'
cases = [
    ('kandy_shortlist', {'message': 'I am from Kandy. What is best suited for me?'}, 'district_crop_evidence'),
    ('hybrid_seed_range', {'message': 'How many seed kg for 2 acres hybrid maize dry zone?'}, 'seed_requirements'),
    ('seed_followup', {'message': '2 acres, dry zone, hybrid variety', 'history': ['How much seed for maize?']}, 'seed_requirements'),
    ('fertilizer_budget', {'message': 'Fertilizer: urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg'}, 'fertilizer_purchase_budget'),
    ('survey_fertilizer', {'message': 'Fertilizer cost for 2 acres irrigated tomato Kandy Yala?'}, 'fertilizer_cost_reference'),
    ('unknown_survey', {'message': 'Fertilizer cost for 2 acres irrigated maize Colombo Maha?'}, 'fertilizer_cost_reference'),
    ('planting_reference', {'message': 'When to plant maize dry zone Maha?'}, 'search_crop_knowledge'),
    ('dated_price', {'message': 'What is the latest tomato price?'}, 'market_price_evidence'),
    ('dated_forecast', {'message': 'Predict tomato price in 4 weeks'}, 'market_price_evidence'),
    ('existing_cost', {'message': 'What is the cost of cultivating 1 acre of irrigated paddy in Anuradhapura for Maha?', 'mode': 'templates'}, 'estimate_cost'),
]
results = []
for name, payload, tool in cases:
    start = time.perf_counter()
    response = requests.post(BASE + '/api/agent/chat', json=payload, timeout=120)
    response.raise_for_status()
    body = response.json()
    assert tool in [call['name'] for call in body['tool_calls']], (name, body)
    assert body['validation']['is_valid'] is True
    if name in ['hybrid_seed_range', 'seed_followup']:
        assert body['facts'][0]['options'][0]['total_low_kg'] == 10
        assert body['facts'][0]['options'][0]['total_high_kg'] == 14
    if name == 'fertilizer_budget': assert body['facts'][0]['total_lkr'] == 25000
    if name == 'unknown_survey': assert body['answer_status'] == 'no_evidence'
    if name == 'dated_forecast': assert 'already in the past' in body['answer']
    for source in body['sources']:
        cited = requests.get(BASE + '/api/agent/sources/' + source['id'], timeout=10)
        assert cited.status_code == 200
    results.append({'case': name, 'latency_seconds': round(time.perf_counter() - start, 3), 'response': body})
    print(name, 'PASS', flush=True)
output = Path(__file__).resolve().parents[1] / '.runtime/knowledge-acceptance.json'
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps({'scope': 'Live integration smoke only; source expert review pending', 'results': results}, ensure_ascii=False, indent=2), encoding='utf-8')
print('Saved', output)
