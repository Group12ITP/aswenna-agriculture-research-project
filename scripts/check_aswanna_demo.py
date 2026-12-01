from pathlib import Path
import json
import httpx
root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / '.runtime/aswanna/demo-manifest.json').read_text())
with httpx.Client(base_url='http://127.0.0.1:8000/api/aswanna', timeout=65, trust_env=False) as client:
    session = client.post('/auth/workspace').json()
    client.headers['Authorization'] = 'Bearer ' + session['token']
    cycle = client.get('/cycles/' + manifest['cycleId']).json()
    if cycle.get('baselineStatus') != 'ready':
        response = client.post('/cycles/' + manifest['cycleId'] + '/retry-baseline')
        print('Baseline retry:', response.status_code, json.dumps(response.json(), ensure_ascii=True))
    else:
        print('Baseline ready:', json.dumps(cycle.get('so1Metadata'), ensure_ascii=True))
    expenses = client.get('/expenses', params={'cycleId': manifest['cycleId'], 'pageSize': 100}).json()
    summary = client.get('/cycles/' + manifest['cycleId'] + '/summary').json()
    print(json.dumps({'expenseCount': expenses['total'], 'summary': summary}, indent=2))
    assert summary['totalIncome'] == 108000
    assert summary['totalHarvest'] == 750
    assert summary['totalSold'] == 700
    assert summary['totalCost'] in (68000, 80800)
    assert summary['profit'] == 108000 - summary['totalCost']
