"""Download an offline translation tool for generating draft UI catalogs only."""
from pathlib import Path
from huggingface_hub import snapshot_download

root = Path(__file__).resolve().parents[1]
path = snapshot_download('facebook/m2m100_418M', local_dir=root / '.runtime/m2m100-ui',
    allow_patterns=['config.json', 'generation_config.json', 'pytorch_model.bin', 'tokenizer_config.json',
                    'special_tokens_map.json', 'vocab.json', 'sentencepiece.bpe.model', 'README.md'])
print(path)
