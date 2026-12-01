"""Exercise local OCR on an explicitly synthetic, non-private receipt."""
import io
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'Aswanna/bill-service'))
from ocr import run_ocr
from parse_bill import parse_bill_text
image = Image.new('RGB', (1000, 650), 'white')
draw = ImageDraw.Draw(image)
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 35)
lines = ['TEST FARM SHOP', 'SYNTHETIC TEST RECEIPT', 'Date: 30/10/2026',
         'Urea 2 x 4000   8000.00', 'MOP 1 x 4800   4800.00',
         'Grand Total: Rs. 12800.00', 'Cash: 15000.00', 'Change: 2200.00']
for index, text in enumerate(lines):
    draw.text((40, 30 + index * 70), text, font=font, fill='black')
output = root / '.runtime/aswanna/synthetic-receipt.png'
output.parent.mkdir(parents=True, exist_ok=True)
image.save(output)
result = run_ocr(output.read_bytes())
parsed = parse_bill_text(result['raw_text'], result['words'])
print(json.dumps({'engine': result.get('engine', 'native'), 'text': result['raw_text'], 'date': parsed['date'], 'total': parsed['total'], 'status': parsed['status']}, ensure_ascii=True, indent=2))
assert parsed['total'] == 12800, parsed
assert parsed['date'] == '2026-10-30', parsed
