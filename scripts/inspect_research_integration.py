from pathlib import Path
import importlib.util
root = Path(__file__).resolve().parents[1]
for relative, first, last in [
    ('profit_engine/api.py', 85, 155),
    ('research model/mern/frontend/src/styles/main.css', 0, 85),
    ('research model/mern/frontend/src/components/Layout.jsx', 0, 65),
    ('research model/outputs/disease/app_config.json', 0, 40),
]:
    print('\nFILE', relative)
    print('\n'.join((root / relative).read_text(encoding='utf-8-sig').splitlines()[first:last]))
for module in ['httpx', 'onnxruntime', 'PIL', 'torch', 'sklearn', 'fastapi', 'multipart']:
    found = importlib.util.find_spec(module)
    print(module, found.origin if found else 'MISSING')
