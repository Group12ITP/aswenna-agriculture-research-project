"""Inspect only this task's local catalog-generation workers."""
import json
import sys
from pathlib import Path
import psutil

root = Path(__file__).resolve().parents[1]
for process in psutil.process_iter(['pid', 'cmdline']):
    command = process.info['cmdline'] or []
    if any('translate_frontend_catalog.py' in item or 'translate_frontend_nllb.py' in item or 'convert_ui_translation_model.py' in item for item in command):
        print(json.dumps({'pid': process.info['pid'], 'command': command, 'cpu_seconds': sum(process.cpu_times()[:2]), 'rss_mb': round(process.memory_info().rss / 1048576)}))
        if '--stop-sample' in sys.argv and '--limit' in command and '12' in command:
            process.terminate()
            print('Stopped development-only CPU sample worker', process.info['pid'])
for language in ['si', 'ta']:
    path = root / f'profit_engine/frontend/src/i18n/{language}.json'
    print(language, len(json.loads(path.read_text(encoding='utf-8'))))
