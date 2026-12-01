"""Backfill dl_{scope}_meta.json from existing coverage CSVs."""
import json, pandas as pd
from pathlib import Path

for scope in ['paddy', 'pooled']:
    cov = pd.read_csv(f'outputs/coverage_dl_{scope}.csv')
    dl_meta = {'scope': scope, 'model': 'MultiTaskMLP', 'targets': {}}
    for _, row in cov.iterrows():
        hw = row['mean_width'] / 2
        dl_meta['targets'][row['target']] = {
            'interval_halfwidth_90': hw,
            'n_cal': int(row['n_cal']),
            'coverage_90_pooled': row['coverage_90_pooled'],
            'coverage_90_nested': row['coverage_90_nested'],
        }
    p = Path(f'outputs/models/dl_{scope}_meta.json')
    p.write_text(json.dumps(dl_meta, indent=2))
    print(f'Wrote {p}')
    for t, v in dl_meta['targets'].items():
        hw = v['interval_halfwidth_90']
        print(f'  {t}: DL_halfwidth={hw:.4f}  n_cal={v["n_cal"]}')
