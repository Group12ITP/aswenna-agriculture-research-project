"""Second-pass offline catalog translation with exact literal preservation."""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import ctranslate2
from transformers import AutoTokenizer
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from profit_engine.speech_api import runtime_options
FOLDER = ROOT / 'profit_engine/frontend/src/i18n'
PATTERN = re.compile(r'\{\w+\}|\b(?:LKR|USD|DOA|CBSL|SHAP|ARIMA|RMSE|MAPE|NPK|TSP|MOP|GPS|API|PDF|CSV|JSON)\b|\b[A-Za-z]{1,5}[.-]?\d+[A-Za-z0-9.-]*\b|\d+(?:[.,]\d+)*')

def protect(text):
    # Disambiguate agricultural terms before drafting (dressing is not clothing).
    for pattern, replacement in [
        (r'\bbas[ae]l (?:chemical )?dressing\b', 'basal fertilizer application'),
        (r'\btop dressings?\b', 'fertilizer application after planting'),
        (r'\bbroadcasting\b', 'scattering seeds'),
        (r'\brain[- ]fed\b', 'rainwater cultivation'),
    ]:
        text = re.sub(pattern, replacement, text, flags=re.I)
    mapping = {}
    def replace(match):
        token = str(87123000 + len(mapping))
        mapping[token] = match.group(0)
        return token
    return PATTERN.sub(replace, text), mapping

def restore(text, mapping):
    return re.sub(r'(?<!\d)\d(?:[,.\s]*\d){7}(?!\d)',
                  lambda match: mapping.get(re.sub(r'\D', '', match.group(0)), match.group(0)), text)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int)
    parser.add_argument('--batch-size', type=int, default=24)
    parser.add_argument('--languages', nargs='+', default=['si', 'ta'])
    parser.add_argument('--agronomic-terms', action='store_true', help='Redraft ambiguous agricultural terminology')
    args = parser.parse_args()
    sources = json.loads((FOLDER / 'source-catalog.json').read_text(encoding='utf-8'))
    curated = json.loads((FOLDER / 'curated.json').read_text(encoding='utf-8'))
    tokenizer = AutoTokenizer.from_pretrained(ROOT / '.runtime/nllb-ui', src_lang='eng_Latn', local_files_only=True)
    device, _ = runtime_options()
    model = ctranslate2.Translator(str(ROOT / '.runtime/nllb-ui-ct2'), device=device,
        compute_type='int8_float16' if device == 'cuda' else 'int8', inter_threads=1, intra_threads=4)
    for locale in args.languages:
        path = FOLDER / f'{locale}.json'
        state_path = ROOT / f'.runtime/nllb-ui-{locale}-completed.json'
        completed = set(json.loads(state_path.read_text()) if state_path.exists() else [])
        catalog = json.loads(path.read_text(encoding='utf-8'))
        manual = {row[0]: row[1 if locale == 'si' else 2] for row in curated}
        pending = [key for key in sources if key not in manual and (
            bool(re.search(r'dressing|broadcasting|rain[- ]fed', key, re.I)) if args.agronomic_terms else key not in completed)]
        if args.limit: pending = pending[:args.limit]
        started = time.perf_counter()
        for offset in range(0, len(pending), args.batch_size):
            batch = pending[offset:offset+args.batch_size]
            protected = [protect(key) for key in batch]
            encoded = [tokenizer.convert_ids_to_tokens(tokenizer.encode(text)) for text, _ in protected]
            target = 'sin_Sinh' if locale == 'si' else 'tam_Taml'
            results = model.translate_batch(encoded, target_prefix=[[target]] * len(batch),
                beam_size=2, no_repeat_ngram_size=4, max_input_length=1024, max_decoding_length=768)
            for key, (_, mapping), result in zip(batch, protected, results):
                translated = tokenizer.decode(tokenizer.convert_tokens_to_ids(result.hypotheses[0]), skip_special_tokens=True)
                catalog[key] = restore(translated, mapping)
                completed.add(key)
            catalog.update(manual)
            temporary = path.with_suffix('.tmp')
            temporary.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            temporary.replace(path)
            state_path.write_text(json.dumps(sorted(completed)))
            print(f'{locale}: {min(offset+args.batch_size,len(pending))}/{len(pending)} ({time.perf_counter()-started:.1f}s)', flush=True)

if __name__ == '__main__':
    main()
