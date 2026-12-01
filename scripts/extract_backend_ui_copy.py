"""Append display-copy templates from deterministic API tools, not model data."""
import ast
import json
import re
from pathlib import Path
root = Path(__file__).resolve().parents[1]
destination = root / 'profit_engine/frontend/src/i18n/source-catalog.json'
catalog = json.loads(destination.read_text(encoding='utf-8'))
for relative in ['profit_engine/api.py', 'profit_engine/cost_engine.py', 'agent/answer_presentation.py',
                 'agent/farmer_dialogue.py', 'agent/farmer_knowledge.py', 'agent/resource_planner.py']:
    tree = ast.parse((root / relative).read_text(encoding='utf-8-sig'))
    docstrings = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)}
    for node in ast.walk(tree):
        text = None
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            text = node.value
        elif isinstance(node, ast.JoinedStr):
            chunks, index = [], 0
            for part in node.values:
                if isinstance(part, ast.Constant):
                    chunks.append(str(part.value))
                else:
                    chunks.append('{' + str(index) + '}')
                    index += 1
            text = ''.join(chunks)
        if not text or len(text) > 1400 or not re.search(r'[A-Za-z]{2}', text):
            continue
        text = re.sub(r'\s+', ' ', text).strip()
        if not re.search(r'[A-Za-z]{2}\s+[A-Za-z{]', text) or text.startswith(('http', '/', 'r\\')):
            continue
        catalog.setdefault(text, []).append(f'{relative}:{getattr(node, "lineno", 1)}')
destination.write_text(json.dumps(catalog, indent=2) + '\n', encoding='utf-8')
print('ui_and_backend_templates', len(catalog))
