"""Replay a transparent regression set against the local API and save evidence."""
from pathlib import Path
import argparse
import json
import time
from datetime import datetime, timezone
import requests

ROOT = Path(__file__).resolve().parents[1]


def run(base_url, manifest, output):
    definition = json.loads(manifest.read_text(encoding='utf-8'))
    results = []
    for case in definition['cases']:
        history, turns = [], []
        for expected in case['turns']:
            start = time.perf_counter()
            response = requests.post(base_url + '/api/agent/chat', json={'message': expected['message'], 'history': history[-6:], 'language': case.get('language', 'en'), 'mode': 'templates'}, timeout=120)
            data = response.json()
            errors = []
            if response.status_code != 200: errors.append(f'HTTP {response.status_code}')
            else:
                calls = data.get('tool_calls', [])
                call = next((c for c in calls if c['name'] == expected['tool']), None)
                if not call: errors.append('Wrong tool')
                if not data.get('validation', {}).get('is_valid'): errors.append('Validation failed')
                if 'status' in expected and data.get('answer_status') != expected['status']: errors.append('Wrong answer status')
                ctx = data.get('farm_context', {})
                for key, actual_key in [('area', 'area_acres'), ('district', 'district'), ('irrigation', 'irrigation')]:
                    if key in expected and ctx.get(actual_key) != expected[key]: errors.append(f'Wrong {actual_key}')
                if expected.get('empty_context') and ctx: errors.append('Reset did not clear context')
                for key in expected.get('absent_context', []):
                    if key in ctx: errors.append(f'Unexpected retained {key}')
                if 'reported_cost' in expected and (not call or call['arguments'].get('reported_cost') != expected['reported_cost']): errors.append('Wrong spending basis')
                if 'seed_range' in expected:
                    options = data.get('facts', [{}])[0].get('options', [])
                    if not options or [options[0]['total_low_kg'], options[0]['total_high_kg']] != expected['seed_range']: errors.append('Wrong seed range')
                if 'total' in expected and data.get('facts', [{}])[0].get('total_lkr') != expected['total']: errors.append('Wrong budget total')
                if not data.get('presentation', {}).get('headline'): errors.append('Missing short answer')
            turns.append({'message': expected['message'], 'latency_seconds': round(time.perf_counter() - start, 3), 'errors': errors, 'response': data})
            history.append(expected['message'])
        passed = all(not t['errors'] for t in turns)
        results.append({'id': case['id'], 'category': case['category'], 'passed': passed, 'turns': turns})
        print(case['id'], 'PASS' if passed else 'FAIL: ' + str([t['errors'] for t in turns]), flush=True)
        if not passed:
            for turn in turns:
                if turn['errors']:
                    print(json.dumps({'context': turn['response'].get('farm_context'), 'facts': turn['response'].get('facts')}, ensure_ascii=True), flush=True)
    report = {'scope': definition['scope'], 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
              'cases_passed': sum(r['passed'] for r in results), 'cases_total': len(results),
              'turns_total': sum(len(r['turns']) for r in results), 'results': results}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"{report['cases_passed']}/{report['cases_total']} cases, {report['turns_total']} turns. Saved {output}")
    return report['cases_passed'] == report['cases_total']


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', default='http://127.0.0.1:8000')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'agent/eval/farmer_conversations.json')
    parser.add_argument('--output', type=Path, default=ROOT / '.runtime/farmer-conversations.json')
    args = parser.parse_args()
    raise SystemExit(0 if run(args.base_url, args.manifest, args.output) else 1)
