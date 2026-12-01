import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parents[1]
print(json.dumps({
    'python': sys.executable,
    'packages': {name: importlib.util.find_spec(name) is not None for name in ['fastapi', 'uvicorn', 'PIL', 'pytesseract', 'pytest', 'hypothesis', 'httpx']},
    'node': shutil.which('node'),
    'tesseract': shutil.which('tesseract'),
    'cached_mongo': [str(p) for p in (root/'Aswanna/.mongo-cache').glob('*.exe')],
    'ocr_candidates': {str(p): p.exists() for p in [Path('C:/Program Files/Tesseract-OCR/tesseract.exe'), Path(os.environ.get('LOCALAPPDATA',''))/'Programs/Tesseract-OCR/tesseract.exe']},
}, indent=2))
