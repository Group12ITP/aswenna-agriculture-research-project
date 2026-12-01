"""Explicit one-time model download; request handlers never download models."""
import argparse
import json
import os
import hashlib
from pathlib import Path
import requests
os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
from huggingface_hub import HfApi, snapshot_download

parser = argparse.ArgumentParser()
parser.add_argument('--model', choices=['turbo', 'large-v3', 'sinhala-small'], default='turbo')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
repo = {'turbo': 'dropbox-dash/faster-whisper-large-v3-turbo', 'large-v3': 'Systran/faster-whisper-large-v3', 'sinhala-small': 'SinhaSpeech/whisper-small-sinhala-run11'}[args.model]
destination = root / '.runtime' / {'turbo': 'whisper-large-v3-turbo', 'large-v3': 'whisper-large-v3', 'sinhala-small': 'sinhala-small-source'}[args.model]
info = HfApi().model_info(repo, files_metadata=True)
revision = info.sha
snapshot_download(repo_id=repo, revision=revision, local_dir=str(destination),
                  allow_patterns=['*.json', 'merges.txt', 'LICENSE*', 'README.md'])
binary_name = 'model.safetensors' if args.model == 'sinhala-small' else 'model.bin'
binary = next(item for item in info.siblings if item.rfilename == binary_name)
expected_hash = binary.lfs.sha256
model_file = destination / binary_name


def file_digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest


if not model_file.exists() or file_digest(model_file).hexdigest() != expected_hash:
    partial = destination / (binary_name + '.part')
    count = partial.stat().st_size if partial.exists() else 0
    digest = file_digest(partial) if count else hashlib.sha256()
    headers = {'Range': f'bytes={count}-'} if count else {}
    with requests.get(f'https://huggingface.co/{repo}/resolve/{revision}/{binary_name}', headers=headers, stream=True, timeout=(30, 120)) as response:
        response.raise_for_status()
        if count and response.status_code != 206:
            count, digest = 0, hashlib.sha256()
        with partial.open('ab' if count else 'wb') as output:
            for chunk in response.iter_content(1024 * 1024):
                output.write(chunk)
                digest.update(chunk)
                count += len(chunk)
                if count // (64 * 1024 * 1024) != (count - len(chunk)) // (64 * 1024 * 1024):
                    print(f'Downloaded {count // (1024 * 1024)} MB', flush=True)
    if digest.hexdigest() != expected_hash:
        raise RuntimeError('Downloaded model does not match the repository SHA-256')
    partial.replace(model_file)
(destination / 'source.json').write_text(json.dumps({'repository': repo, 'revision': revision}, indent=2), encoding='utf-8')
if args.model == 'sinhala-small':
    from transformers import AutoTokenizer
    from ctranslate2.converters import TransformersConverter
    AutoTokenizer.from_pretrained(str(destination), local_files_only=True, trust_remote_code=False).save_pretrained(str(destination))
    converted = root / '.runtime' / 'whisper-small-sinhala'
    TransformersConverter(str(destination), copy_files=['tokenizer.json', 'preprocessor_config.json'], low_cpu_mem_usage=True).convert(str(converted), quantization='int8', force=True)
    (converted / 'source.json').write_text(json.dumps({'repository': repo, 'revision': revision, 'source_sha256': expected_hash, 'conversion': 'CTranslate2 int8'}, indent=2), encoding='utf-8')
    destination = converted
print(f'Local speech model saved to {destination}')
