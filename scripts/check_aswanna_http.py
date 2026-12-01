"""Read-only checks against the main project's running integration."""
import json
from pathlib import Path
import re
import httpx
root = Path(__file__).resolve().parents[1]
with httpx.Client(base_url='http://127.0.0.1:8000', timeout=65, trust_env=False) as client:
    response = client.get('/api/aswanna/integration-health')
    assert response.status_code == 200, response.text
    assert response.json()['service'] == 'Aswanna'
    page = client.get('/aswanna/tracker/bill-scan?lang=en')
    assert page.status_code == 200
    assets = re.findall(r'(?:src|href)="(/aswanna/assets/[^"]+)"', page.text)
    assert assets
    for asset in assets:
        assert client.get(asset).status_code == 200
    for endpoint in ['expenses', 'cycles', 'harvests', 'sales', 'cycle-notes', 'alerts']:
        assert client.get('/api/aswanna/' + endpoint).status_code == 401, endpoint
    assert client.post('/api/aswanna/bill-scan', content=b'\x89PNG\r\n\x1a\nTEST', headers={'Content-Type': 'image/png'}).status_code == 401
    workspace = client.post('/api/aswanna/auth/workspace')
    assert workspace.status_code == 200, workspace.text
    session = workspace.json()
    records = client.get('/api/aswanna/expenses', headers={'Authorization': 'Bearer ' + session['token']})
    assert records.status_code == 200, records.text
    again = client.post('/api/aswanna/auth/workspace')
    assert again.json()['user']['_id'] == session['user']['_id']
    print(json.dumps({'automatic_workspace': 'passed', 'records_access_without_login': records.status_code, 'stable_owner_on_reload': True}))
    print(json.dumps({'service': 'Aswanna', 'static_assets': len(assets), 'protected_endpoints': 7, 'status': 'passed'}))

# Probe the imported baseline model separately from the main cost estimator.
ports = re.findall(r'127\.0\.0\.1:(\d+)', (root / '.runtime/aswanna/cost-baseline.log').read_text(errors='replace'))
assert ports, 'Imported baseline worker did not start'
with httpx.Client(base_url='http://127.0.0.1:' + ports[-1], timeout=30, trust_env=False) as model:
    assert model.get('/health').status_code == 200
    prediction = model.post('/predict', json={'crop': 'Tomato', 'district': 'Badulla', 'season': 'Maha', 'irrigation_type': 'Irrigated', 'reference_year': 2025, 'usd_lkr_rate': 300.73, 'allow_extrapolation': False})
    assert prediction.status_code == 200, prediction.text
    data = prediction.json()
    assert data['predicted_cost'] > 0
    assert data['interval_low'] <= data['predicted_cost'] <= data['interval_high']
    print(json.dumps({'imported_cost_baseline': 'passed', 'predicted_cost': data['predicted_cost']}))
