"""Convert the local draft-translation model for the available small GPU."""
from pathlib import Path
from ctranslate2.converters import TransformersConverter
root = Path(__file__).resolve().parents[1]
converter = TransformersConverter(str(root / '.runtime/m2m100-ui'), load_as_float16=True)
converter.convert(str(root / '.runtime/m2m100-ui-ct2'), quantization='int8_float16')
print('converted', flush=True)
