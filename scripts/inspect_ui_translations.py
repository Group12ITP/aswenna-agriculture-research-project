"""Print a bounded translation sample for terminology review."""
import json
import sys
from pathlib import Path
folder = Path(__file__).resolve().parents[1] / 'profit_engine/frontend/src/i18n'
keys = [
    'Harvest Yield Calibration', 'DOA Benchmark:', 'Yield Intensity (kg/acre)',
    'Step 5: Yield Projections & Harvest Output', 'Economic Insight:',
    'Select your crop', 'Select District', 'Rainfed', 'Seed rate',
    'Total Economic Cost', 'Forecast', 'Basal Dressing',
    'Higher harvest yields dilute fixed machinery and land prep costs, lowering your break-even cost per kilogram.',
    '1000 kg/ac (2500 kg/ha). Seed tuber size: 28-55 mm. Having more than 5-6 active suckers of 2-3 cm in height.',
]
for language in ['si', 'ta']:
    print(language)
    catalog = json.loads((folder / (language + '.json')).read_text(encoding='utf-8'))
    selected = [key for key in catalog if sys.argv[1].lower() in key.lower()] if len(sys.argv) > 1 else keys
    for key in selected[:45]:
        print(json.dumps([key, catalog.get(key)], ensure_ascii=False))
