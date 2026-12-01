"""Confirm pooled standard example range."""
from app import simulate, SimulateRequest

req = SimulateRequest(
    crop='Big Onion', season='Maha', district='Kandy',
    irrigation='Unspecified', area_acres=1.0
)
res = simulate(req)
rng = res['pricing']['expenditure_range_rs']
total = res['pricing']['inputs_expenditure_total_rs']
scope = res['prediction']['model_scope']
print(f'Pooled baseline - Big Onion, Maha, Kandy, 1 acre:')
print(f'  scope: {scope}')
low = rng['low']
high = rng['high']
print(f'  range: low={low}  high={high}')
print(f'  total: {total}')
print(f'  warnings: {res["prediction"]["warnings"]}')
