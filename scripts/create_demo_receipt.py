"""Generate a legible synthetic PNG receipt for local OCR demonstrations."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
output = root / 'demo-assets'
output.mkdir(exist_ok=True)
image = Image.new('RGB', (1120, 1450), 'white')
draw = ImageDraw.Draw(image)
regular = lambda size: ImageFont.truetype('C:/Windows/Fonts/arial.ttf', size)
bold = lambda size: ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', size)
draw.rectangle((25, 25, 1095, 1425), outline='#1c342c', width=3)
draw.text((70, 70), 'PH-DEMO FARM SHOP', font=bold(55), fill='black')
draw.text((70, 155), 'SAMPLE RECEIPT - DEMONSTRATION ONLY', font=bold(31), fill='black')
draw.text((70, 210), 'Not a real purchase or tax invoice', font=regular(30), fill='black')
draw.line((70, 275, 1050, 275), fill='black', width=3)
draw.text((70, 315), 'Receipt No: PH-DEMO-001', font=regular(34), fill='black')
draw.text((70, 375), 'Date: 29/10/2026', font=regular(36), fill='black')
draw.text((70, 435), 'Currency: LKR', font=regular(34), fill='black')
draw.line((70, 505, 1050, 505), fill='black', width=2)
draw.text((70, 535), 'ITEM                     QTY x PRICE       AMOUNT', font=bold(30), fill='black')
draw.text((70, 615), 'Urea fertilizer   2 x 4000    8000.00', font=regular(39), fill='black')
draw.text((70, 695), 'MOP fertilizer    1 x 4800    4800.00', font=regular(39), fill='black')
draw.line((70, 790, 1050, 790), fill='black', width=3)
draw.text((70, 835), 'Grand Total: LKR 12800.00', font=bold(48), fill='black')
draw.text((70, 935), 'Cash: LKR 15000.00', font=regular(36), fill='black')
draw.text((70, 1000), 'Change: LKR 2200.00', font=regular(36), fill='black')
draw.line((70, 1090, 1050, 1090), fill='black', width=2)
draw.text((70, 1140), 'PH-xx codes and prices are sample placeholders.', font=regular(29), fill='black')
draw.text((70, 1200), 'For testing the Aswanna receipt review form.', font=regular(29), fill='black')
draw.text((70, 1260), 'Check every scanned value before saving.', font=regular(29), fill='black')
file = output / 'Aswanna-Sample-Receipt-12800.png'
image.save(file, optimize=True)
print(file)
