"""Run real resource-planner examples; report evidence coverage and constraints."""
import json
import sys
import argparse
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.farmer_knowledge import surveys
from agent.farmer_dialogue import answer_cost_followup


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--coverage', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    coverage = Counter((r['Crop'], r['Irrigation_Type'], r['Year_Start']) for r in surveys()
                       if r['District'] == 'Badulla' and r['Season'] == 'Maha')
    if args.coverage:
        print(json.dumps({'badulla_maha_coverage': [{'crop': c, 'irrigation': i, 'year': y, 'records': n}
                          for (c, i, y), n in sorted(coverage.items())]}, indent=2))
    report = []
    for history, question in [
        (['Cost for potato Badulla Maha irrigated 1 acre'], 'How can I optimize this cost?'),
        ([], 'Split my land for more profit in Anuradhapura Maha irrigated 2 acres, cash budget Rs 500000'),
        ([], 'Optimize my costs in Matale Yala rainfed 1 acre, cash budget Rs 200000'),
    ]:
        started = time.perf_counter()
        out = answer_cost_followup(question, history)
        fact = out['facts'][0]
        plans = fact.get('plans', {})
        constraints_pass = all(
            plan[fact['budget_basis'] + '_cost_lkr'] <= fact['budget_lkr']
            and sum(p['area_acres'] for p in plan['plots']) <= fact['area_acres'] + 1e-8
            for plan in plans.values())
        report.append({'question': question, 'history': history, 'status': out['answer_status'],
            'elapsed_seconds': round(time.perf_counter() - started, 3),
            'constraints_pass': constraints_pass, 'validation': out['validation'],
            'answer': out['answer'], 'excluded': fact.get('excluded'), 'plans': plans})
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps([{'question': r['question'], 'status': r['status'], 'plan_count': len(r['plans']),
        'elapsed_seconds': r['elapsed_seconds'], 'constraints_pass': r['constraints_pass'],
        'numbers_valid': r['validation']['is_valid']} for r in report], indent=2))
    if not all(r['constraints_pass'] and r['validation']['is_valid'] for r in report):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
