"""Run local ASR on a reviewed CSV (audio,language,reference) without hosted APIs."""
import argparse
import csv
import json
from pathlib import Path
import sys
import time
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from profit_engine.speech_api import transcribe_audio


def normalize(text):
    return ' '.join(''.join(character for character in unicodedata.normalize('NFKC', text).lower()
                            if not unicodedata.category(character).startswith('P')).split())


def distance(reference, hypothesis):
    previous = list(range(len(hypothesis) + 1))
    for index, expected in enumerate(reference, 1):
        current = [index]
        for position, actual in enumerate(hypothesis, 1):
            current.append(min(current[-1] + 1, previous[position] + 1,
                               previous[position - 1] + (expected != actual)))
        previous = current
    return previous[-1]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--output', type=Path, default=Path('.runtime/voice-evaluation.json'))
    args = parser.parse_args()
    results = []
    with args.manifest.open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            started = time.perf_counter()
            try:
                if row['language'] not in {'si', 'en'}:
                    raise ValueError('Use si or en in the language column')
                audio = Path(row['audio'])
                if not audio.is_absolute():
                    audio = args.manifest.parent / audio
                result = transcribe_audio(audio.read_bytes(), row['language'])
                reference = normalize(row['reference'])
                hypothesis = normalize(result['text'])
                expected_words, actual_words = reference.split(), hypothesis.split()
                expected_chars = reference.replace(' ', '')
                actual_chars = hypothesis.replace(' ', '')
                results.append({**result, 'audio': row['audio'], 'reference': row['reference'],
                    'latency_seconds': round(time.perf_counter() - started, 2),
                    'wer': distance(expected_words, actual_words) / len(expected_words) if expected_words else None,
                    'cer': distance(expected_chars, actual_chars) / len(expected_chars) if expected_chars else None})
            except Exception as error:
                results.append({'audio': row['audio'], 'error': getattr(error, 'detail', str(error))})
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps({'scope': 'Local recorded samples; not population accuracy', 'results': results}, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(results[-1], ensure_ascii=True), flush=True)
