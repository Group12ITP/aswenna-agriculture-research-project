"""Small explicit-language helpers; no inferred farm values or model arithmetic."""
import re
from fractions import Fraction

RESET = re.compile(r'\b(start over|new farm|different farm|forget (?:my |the )?(?:previous |old )?farm|clear farm details)\b', re.I)
UNITS = r'(?:acres?|ac\b|hectares?|ha\b|අක්කර|හෙක්ටයාර්)'


def area_mentioned(text):
    """Last explicit area wins, including mixed fractions and common words."""
    text = text.lower().replace('½', '1/2').replace('¼', '1/4').replace('¾', '3/4')
    words = {
        'one and a half': '1.5', 'two and a half': '2.5', 'three quarters of an': '.75',
        'three quarters of a': '.75', 'half an': '.5', 'half a': '.5', 'half': '.5',
        'a quarter of an': '.25', 'a quarter of a': '.25', 'quarter': '.25',
        'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6',
        'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
    }
    water_modifier = r'(?:\s+(?:irrigated|rain[ -]?fed))?'
    for word, value in words.items():
        text = re.sub(r'\b' + re.escape(word) + r'\b(?=' + water_modifier + r'\s+' + UNITS + r')', value, text)
    expression = r'-?(?:\d+\s+\d+\s*/\s*\d+|\d+\s*/\s*\d+|\d+(?:\.\d+)?|\.\d+)'
    matches = [(m.start(), m.group(1), m.group(2)) for m in re.finditer(
        r'(?<![\w./])(' + expression + r')' + water_modifier + r'\s*(' + UNITS + r')(?!\w)', text)]
    matches += [(m.start(), m.group(2), m.group(1)) for m in re.finditer(r'(අක්කර|හෙක්ටයාර්)\s*(' + expression + ')', text)]
    if not matches: return None
    positive = [m for m in matches if not re.search(r'\bnot\s*$', text[:m[0]])]
    if not positive: return 0.0
    matches = positive
    _, amount, unit = max(matches)
    try:
        amount = re.sub(r'\s*/\s*', '/', amount)
        parts = amount.split()
        value = sum(float(Fraction(p)) for p in parts)
        if amount.startswith('-') and len(parts) > 1: value = -sum(abs(float(Fraction(p))) for p in parts)
        return value * (2.4710538147 if unit.startswith(('ha', 'hect')) or unit == 'හෙක්ටයාර්' else 1)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 0.0  # Invalid explicit correction must not resurrect an old area.


def positive_details(text, catalogs):
    """Remove explicitly negated names before looking for corrected values."""
    cleaned = text.lower()
    names = ['dry', 'wet', 'intermediate', 'hybrid', 'open pollinated', 'broadcasting', 'transplanting', 'irrigated', 'rainfed', 'rain-fed']
    for catalog in catalogs:
        for name, meta in catalog.items():
            names.extend([name, meta.get('sinhala', ''), *meta.get('variants', [])])
    for name in sorted(set(filter(None, names)), key=len, reverse=True):
        cleaned = re.sub(r'\bnot\s+(?:an?\s+)?' + re.escape(name.lower()) + r'(?!\w)', ' ', cleaned)
    return cleaned
