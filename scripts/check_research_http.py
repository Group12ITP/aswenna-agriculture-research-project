"""Exercise real imported model artifacts; synthetic image checks wiring, not accuracy."""
import argparse
import io
import json
from pathlib import Path
import httpx
from PIL import Image

parser = argparse.ArgumentParser()
parser.add_argument('--base', default='http://127.0.0.1:8011')
args = parser.parse_args()
results = {}
with httpx.Client(base_url=args.base, timeout=180, trust_env=False) as client:
    for endpoint in ['health', 'metadata', 'models', 'tiers']:
        response = client.get('/' + endpoint)
        assert response.status_code == 200, (endpoint, response.status_code, response.text[:500])
        results[endpoint] = 'ok'
    payload = dict(crop='Paddy', district='Kurunegala', season='Maha',
                   irrigation='Irrigated', area_acres=.5, year=2026, working_days=14,
                   model='tree', supplier='default')
    for model in ['tree', 'dl', 'ensemble']:
        response = client.post('/simulate', json={**payload, 'model': model})
        assert response.status_code == 200, (model, response.status_code, response.text[:700])
        data = response.json()
        total = data['pricing']['inputs_expenditure_total_rs']
        assert total is not None and total > 0
        results[model] = {'total_rs': total, 'model_used': data.get('model_used'),
                          'warnings': data.get('prediction', {}).get('warnings', [])}
    response = client.post('/simulate', json={**payload, 'seed_kg_total': 17})
    assert response.status_code == 200
    assert response.json()['applied_quantities']['seed_kg']['value'] == 17
    results['quantity_override'] = 'ok'
    image = io.BytesIO()
    Image.new('RGB', (256, 256), color=(105, 135, 75)).save(image, format='JPEG')
    fixture = Path(__file__).resolve().parents[1] / '.runtime/research/synthetic-wiring-check.jpg'
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_bytes(image.getvalue())
    for crop in ['Paddy', 'Cassava', 'Tomato']:
        response = client.post('/disease/predict', data={'crop': crop},
                               files={'file': ('synthetic-wiring-check.jpg', image.getvalue(), 'image/jpeg')})
        assert response.status_code == 200, (crop, response.status_code, response.text[:500])
        data = response.json()
        assert data['supported'] and len(data['top3']) == 3
        assert 0 <= data['threshold'] <= 1
        assert data['accepted'] == (data['top3'][0]['probability'] >= data['threshold'])
        results['disease_' + crop] = {'inference': 'ok', 'accepted': data['accepted']}
    response = client.post('/disease/predict', data={'crop': 'Paddy'},
                           files={'file': ('invalid.txt', b'not an image', 'text/plain')})
    assert response.status_code == 415
    results['invalid_image'] = 'rejected'
out = Path(__file__).resolve().parents[1] / '.runtime/research'
out.mkdir(parents=True, exist_ok=True)
(out / 'integration-http.json').write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
