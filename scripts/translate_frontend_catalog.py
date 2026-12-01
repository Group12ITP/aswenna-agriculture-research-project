"""Offline draft UI catalog generation. No farmer data or source code is uploaded."""
import argparse
import json
import re
import time
import sys
from pathlib import Path

from transformers import M2M100Tokenizer

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'profit_engine/frontend/src/i18n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--languages', nargs='+', default=['si', 'ta'])
    parser.add_argument('--batch-size', type=int, default=12)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    sources = json.loads((FOLDER / 'source-catalog.json').read_text(encoding='utf-8'))
    tokenizer = M2M100Tokenizer.from_pretrained(ROOT / '.runtime/m2m100-ui', src_lang='en', local_files_only=True)
    sys.path.insert(0, str(ROOT))
    import ctranslate2
    from profit_engine.speech_api import runtime_options
    device, compute = runtime_options()
    model = ctranslate2.Translator(str(ROOT / '.runtime/m2m100-ui-ct2'), device=device,
                                  compute_type='int8_float16' if device == 'cuda' else 'int8', inter_threads=1, intra_threads=4)
    print('translation_device=' + device, flush=True)
    for language in args.languages:
        output = FOLDER / f'{language}.json'
        catalog = json.loads(output.read_text(encoding='utf-8')) if output.exists() else {}
        curated = json.loads((FOLDER / 'curated.json').read_text(encoding='utf-8'))
        for english, si, ta in curated:
            catalog[english] = si if language == 'si' else ta
        pending = [key for key in sources if key not in catalog]
        if args.limit:
            pending = pending[:args.limit]
        started = time.perf_counter()
        for offset in range(0, len(pending), args.batch_size):
            batch = pending[offset:offset + args.batch_size]
            # Preserve runtime placeholders out of translation. Split each string
            # into prose segments; merge the exact placeholders/numbers afterward.
            jobs, layouts = [], []
            for key in batch:
                parts = re.split(r'(\{\d+\}|\b(?:LKR|USD|DOA|CBSL|SHAP|ARIMA|RMSE|MAPE|NPK|TSP|MOP|GPS|API|PDF|CSV|JSON|kg|km)\b|\b\d+(?:[.,]\d+)*(?:%|kg|km|LKR)?\b)', key)
                layout = []
                for part in parts:
                    if re.search(r'[A-Za-z]{2}', part) and not re.fullmatch(r'\{\d+\}|LKR|USD|DOA|CBSL|SHAP|ARIMA|RMSE|MAPE|NPK|TSP|MOP|GPS|API|PDF|CSV|JSON|kg|km', part):
                        layout.append(('job', len(jobs), part[:len(part)-len(part.lstrip())], part[len(part.rstrip()):]))
                        jobs.append(part.strip())
                    else:
                        layout.append(('literal', part))
                layouts.append(layout)
            translated = []
            for begin in range(0, len(jobs), args.batch_size):
                chunk = jobs[begin:begin + args.batch_size]
                encoded = [tokenizer.convert_ids_to_tokens(tokenizer.encode(text)) for text in chunk]
                results = model.translate_batch(encoded, target_prefix=[[f'__{language}__']] * len(chunk),
                    max_input_length=1024, max_decoding_length=512, beam_size=2, no_repeat_ngram_size=4)
                translated.extend(tokenizer.decode(tokenizer.convert_tokens_to_ids(result.hypotheses[0]), skip_special_tokens=True) for result in results)
            for key, layout in zip(batch, layouts):
                value = ''.join(part[1] if part[0] == 'literal' else part[2] + translated[part[1]].strip() + part[3] for part in layout)
                catalog[key] = value
            temporary = output.with_suffix('.tmp')
            temporary.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            temporary.replace(output)
            print(f'{language}: {min(offset + args.batch_size, len(pending))}/{len(pending)} ({time.perf_counter()-started:.1f}s)', flush=True)


if __name__ == '__main__':
    main()
