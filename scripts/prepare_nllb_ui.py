"""Prepare a research-only offline translation model for UI catalog review."""
from pathlib import Path
from huggingface_hub import snapshot_download
from ctranslate2.converters import TransformersConverter
root = Path(__file__).resolve().parents[1]
target = root / '.runtime/nllb-ui'
snapshot_download('facebook/nllb-200-distilled-600M', local_dir=target,
    allow_patterns=['config.json', 'generation_config.json', 'pytorch_model.bin', 'tokenizer_config.json',
                    'special_tokens_map.json', 'tokenizer.json', 'sentencepiece.bpe.model', 'README.md'])
TransformersConverter(str(target), load_as_float16=True).convert(str(root / '.runtime/nllb-ui-ct2'), quantization='int8_float16')
print('nllb_ready', flush=True)
