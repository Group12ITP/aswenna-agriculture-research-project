"""
Aswenna Shared Name Normalization Module (agent/tools/normalizer.py)
===================================================================
Provides bidirectional, canonical normalization across:
- Crop names (DOA survey crops, CBSL price commodities, DOA calendar crops)
- Districts & Agrarian Systems (25 administrative districts + Mahaweli/project systems)
- Seasons (Maha, Yala)
- Agro-ecological Zones (dry, intermediate, wet)

Supports English, Sinhala (Unicode), and common phonetical/transliterated variations.
"""

import re
from typing import Optional, Dict, Any, List, Tuple

# =============================================================================
# 1. CANONICAL CROP DICTIONARY & MULTI-MODULE MAPS
# =============================================================================

# Canonical App Crop -> Metadata
CROP_CATALOG: Dict[str, Dict[str, Any]] = {
    "Tomato": {
        "sinhala": "තක්කාලි",
        "variants": ["thakkali", "takkaali", "tomato", "tomatoes", "tomatoe", "tomato no1.", "tomatoe no1."],
        "coc_name": "Tomato",
        "price_name": "Tomato No1.",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Carrot": {
        "sinhala": "කැරට්",
        "variants": ["carrot", "carrots", "karat", "kyarat"],
        "coc_name": "Carrot",
        "price_name": "Carrot",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Cabbage": {
        "sinhala": "ගෝවා",
        "variants": ["cabbage", "gowa", "cabbages", "cabbagge", "cabbagge seed", "cabbage seed"],
        "coc_name": "Cabbage",
        "price_name": "Cabbage Seed",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Brinjal": {
        "sinhala": "වම්බටු",
        "variants": ["brinjal", "wambatu", "vambatu", "eggplant", "aubergine"],
        "coc_name": "Brinjal",
        "price_name": "Brinjal",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Capsicum": {
        "sinhala": "මාළු මිරිස්",
        "variants": ["capsicum", "malu miris", "maalu miris", "bell pepper", "cap chillies", "cap chilli"],
        "coc_name": "Capsicum",
        "price_name": "Cap Chillies",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Bitter Gourd": {
        "sinhala": "කරවිල",
        "variants": ["bitter gourd", "karavila", "karawila", "bitterguard", "bitter guard"],
        "coc_name": "Bitter Gourd",
        "price_name": "Bitter Gourd",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Pumpkin": {
        "sinhala": "වට්ටක්කා",
        "variants": ["pumpkin", "vattakka", "wattakka", "red pumpkin", "yellow pumpkin"],
        "coc_name": "Pumpkin",
        "price_name": "Red Pumpkin",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Beetroot": {
        "sinhala": "බීට්රූට්",
        "variants": ["beetroot", "beet root", "beet", "beets", "beet-root"],
        "coc_name": None,  # excluded from 23-crop model due to low sample
        "price_name": "Beet Root",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Pole Bean": {
        "sinhala": "බෝංචි",
        "variants": ["pole bean", "pole beans", "bonchi", "bodi", "beans green", "green beans", "green bean"],
        "coc_name": "Pole Bean",
        "price_name": "Beans Green",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Potato": {
        "sinhala": "අල",
        "variants": ["potato", "potatoes", "ala", "rate ala", "local potatoes", "potatoes nuwara eliya"],
        "coc_name": "Potato",
        "price_name": None,  # Raw ETL only, no trained ML forecasting model
        "calendar_name": "Potato",
        "category": "tuber",
    },
    "Big Onion": {
        "sinhala": "ලොකු ලූණු",
        "variants": ["big onion", "loku lunu", "loku loonu", "b.onions local", "b.onion", "bombay onion"],
        "coc_name": "Big Onion",
        "price_name": None,  # Raw ETL only, no trained ML forecasting model
        "calendar_name": "Big Onion",
        "category": "field_crop",
    },
    "Red Onion": {
        "sinhala": "රතු ලූණු",
        "variants": ["red onion", "rathu lunu", "rathu loonu", "shallots", "red onions average"],
        "coc_name": "Red Onion",
        "price_name": None,  # Raw ETL only, no trained ML forecasting model
        "calendar_name": "Red Onion",
        "category": "field_crop",
    },
    "Green Chilli": {
        "sinhala": "අමු මිරිස්",
        "variants": ["green chilli", "amu miris", "green chillies", "chilli", "chili", "hot pepper"],
        "coc_name": "Green Chilli",
        "price_name": "Green Chillies",
        "calendar_name": "Chilli",
        "category": "spice",
    },
    "Paddy": {
        "sinhala": "වී",
        "variants": ["paddy", "vee", "rice", "sahal", "raw paddy", "unhusked rice"],
        "coc_name": "Paddy",
        "price_name": None,  # Milled rice tracked in 14 table varieties, not farm-gate paddy
        "calendar_name": "Paddy",
        "category": "grain",
    },
    "Maize": {
        "sinhala": "බඩ ඉරිඟු",
        "variants": ["maize", "bada iringu", "bada iringuu", "corn", "බඩඉරිඟු", "බඩඉරිගු"],
        "coc_name": "Maize",
        "price_name": None,
        "calendar_name": "Maize",
        "category": "grain",
    },
    "Kurakkan": {
        "sinhala": "කුරක්කන්",
        "variants": ["kurakkan", "finger millet", "kurahan"],
        "coc_name": "Kurakkan",
        "price_name": None,
        "calendar_name": "Finger Millet",
        "category": "grain",
    },
    "Black Gram": {
        "sinhala": "උඳු",
        "variants": ["black gram", "undu", "ulundu", "blackgram"],
        "coc_name": "Black Gram",
        "price_name": None,
        "calendar_name": "Black Gram",
        "category": "pulse",
    },
    "Cowpea": {
        "sinhala": "කවුපි",
        "variants": ["cowpea", "kawpi", "mae ata", "cow pea", "cowpea whole average"],
        "coc_name": "Cowpea",
        "price_name": None,  # Raw ETL only, no trained ML forecasting model
        "calendar_name": "Cowpea",
        "category": "pulse",
    },
    "Green Gram": {
        "sinhala": "මුං ඇට",
        "variants": ["green gram", "mun ata", "mung bean", "green gram average"],
        "coc_name": "Green Gram",
        "price_name": None,  # Raw ETL only, no trained ML forecasting model
        "calendar_name": "Green Gram",
        "category": "pulse",
    },
    "Groundnut": {
        "sinhala": "රටකජු",
        "variants": ["groundnut", "rata kaju", "peanut", "ground nut"],
        "coc_name": "Groundnut",
        "price_name": None,
        "calendar_name": "Ground Nut",
        "category": "pulse",
    },
    "Soybean": {
        "sinhala": "සෝයා",
        "variants": ["soybean", "soya", "soya bean", "soy bean"],
        "coc_name": "Soybean",
        "price_name": None,
        "calendar_name": "Soya Bean",
        "category": "pulse",
    },
    "Gingelly": {
        "sinhala": "තල",
        "variants": ["gingelly", "thala", "sesame", "sesame seed"],
        "coc_name": "Gingelly",
        "price_name": None,
        "calendar_name": "Sesame",
        "category": "grain",
    },
    "Manioc": {
        "sinhala": "මඤ්ඤොක්කා",
        "variants": ["manioc", "manyokka", "cassava", "tapioca"],
        "coc_name": "Manioc",
        "price_name": None,  # No ML price model
        "calendar_name": None,
        "category": "tuber",
    },
    "Sweet Potato": {
        "sinhala": "බතල",
        "variants": ["sweet potato", "bathala", "sweetpotato"],
        "coc_name": "Sweet Potato",
        "price_name": None,
        "calendar_name": None,
        "category": "tuber",
    },
    # Additional Commodities tracked in Price Forecaster
    "Bandakka": {
        "sinhala": "බණ්ඩක්කා",
        "variants": ["bandakka", "okra", "lady finger", "ladies finger"],
        "coc_name": None,
        "price_name": "Bandakka",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Beans Butter": {
        "sinhala": "බටර් බෝංචි",
        "variants": ["beans butter", "butter beans", "butter bean"],
        "coc_name": None,
        "price_name": "Beans Butter",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Long Beans": {
        "sinhala": "මෑ කරල්",
        "variants": ["long beans", "mee karal", "yardlong bean"],
        "coc_name": None,
        "price_name": "Long Beans",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Ash Plantain": {
        "sinhala": "අළු කෙසෙල්",
        "variants": ["ash plantain", "alu kesel", "alu kesal"],
        "coc_name": None,
        "price_name": "Ash Plantain",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Ash Pumpkin": {
        "sinhala": "අළු පුහුල්",
        "variants": ["ash pumpkin", "alu puhul", "wax gourd", "white gourd"],
        "coc_name": None,
        "price_name": "Ash Pumpkin",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Cucumber": {
        "sinhala": "පිපිඤ්ඤා",
        "variants": ["cucumber", "pipinna", "pipinnya"],
        "coc_name": None,
        "price_name": "Cucumber",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Drumstick": {
        "sinhala": "මුරුංගා",
        "variants": ["drumstick", "murunga", "moringa"],
        "coc_name": None,
        "price_name": "Drumstick",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Snake Gourd": {
        "sinhala": "පතෝල",
        "variants": ["snake gourd", "pathola"],
        "coc_name": None,
        "price_name": "Snake Gourd",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Vetakolu": {
        "sinhala": "වැටකොළු",
        "variants": ["vetakolu", "wetakolu", "ridge gourd", "luffa"],
        "coc_name": None,
        "price_name": "Vetakolu",
        "calendar_name": None,
        "category": "vegetable",
    },
    "KnolKhol": {
        "sinhala": "නෝකෝල්",
        "variants": ["knolkhol", "nokol", "kohlrabi"],
        "coc_name": None,
        "price_name": "KnolKhol",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Leeks": {
        "sinhala": "ලීක්ස්",
        "variants": ["leeks", "leek"],
        "coc_name": None,
        "price_name": "Leeks",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Raddish": {
        "sinhala": "රාබු",
        "variants": ["raddish", "radish", "rabu"],
        "coc_name": None,
        "price_name": "Raddish",
        "calendar_name": None,
        "category": "vegetable",
    },
    "Limes": {
        "sinhala": "දෙහි",
        "variants": ["limes", "lime", "dehi"],
        "coc_name": None,
        "price_name": "Limes",
        "calendar_name": None,
        "category": "fruit_veg",
    },
    "Kohila Yams": {
        "sinhala": "කොහිල අල",
        "variants": ["kohila yams", "kohila ala", "kohila yam"],
        "coc_name": None,
        "price_name": "Kohila Yams",
        "calendar_name": None,
        "category": "tuber",
    },
    # Leafy Greens (Pala Varga)
    "Gotukola": {
        "sinhala": "ගොටුකොළ",
        "variants": ["gotukola", "gotu kola", "centella"],
        "coc_name": None,
        "price_name": "Gotukola",
        "calendar_name": None,
        "category": "leafy",
    },
    "Kankun": {
        "sinhala": "කංකුං",
        "variants": ["kankun", "kang kung", "water spinach"],
        "coc_name": None,
        "price_name": "Kankun",
        "calendar_name": None,
        "category": "leafy",
    },
    "Kathurumurunga": {
        "sinhala": "කතුරුමුරුංගා",
        "variants": ["kathurumurunga", "katurumurunga", "sesbania"],
        "coc_name": None,
        "price_name": "Kathurumurunga",
        "calendar_name": None,
        "category": "leafy",
    },
    "Kohila Leaves": {
        "sinhala": "කොහිල දළු",
        "variants": ["kohila leaves", "kohila dalu"],
        "coc_name": None,
        "price_name": "Kohila Leaves",
        "calendar_name": None,
        "category": "leafy",
    },
    "Mukunuwenna": {
        "sinhala": "මුකුණුවැන්න",
        "variants": ["mukunuwenna", "sessilis"],
        "coc_name": None,
        "price_name": "Mukunuwenna",
        "calendar_name": None,
        "category": "leafy",
    },
    "Nivithi": {
        "sinhala": "නිවිති",
        "variants": ["nivithi", "spinach", "malabar spinach"],
        "coc_name": None,
        "price_name": "Nivithi",
        "calendar_name": None,
        "category": "leafy",
    },
    "Sarana": {
        "sinhala": "සාරණ",
        "variants": ["sarana", "trianthema"],
        "coc_name": None,
        "price_name": "Sarana",
        "calendar_name": None,
        "category": "leafy",
    },
    "Thampala": {
        "sinhala": "තම්පලා",
        "variants": ["thampala", "tampala", "amaranth"],
        "coc_name": None,
        "price_name": "Thampala",
        "calendar_name": None,
        "category": "leafy",
    },
}

# =============================================================================
# 2. CANONICAL DISTRICT DICTIONARY & SYSTEM MAPS
# =============================================================================

DISTRICT_CATALOG: Dict[str, Dict[str, Any]] = {
    "Ampara": {
        "sinhala": "අම්පාර",
        "variants": ["ampara", "ampare"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Ampara (East)": {
        "sinhala": "නැගෙනහිර අම්පාර",
        "variants": ["ampara east", "ampara (east)", "ampara-east"],
        "zone": "dry",
        "is_administrative": False,
    },
    "Ampara (West)": {
        "sinhala": "බටහිර අම්පාර",
        "variants": ["ampara west", "ampara (west)", "ampara-west"],
        "zone": "dry",
        "is_administrative": False,
    },
    "Anuradhapura": {
        "sinhala": "අනුරාධපුරය",
        "variants": ["anuradhapura", "anuradhapuraya", "anuradapura"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Badulla": {
        "sinhala": "බදුල්ල",
        "variants": ["badulla", "badualla"],
        "zone": "intermediate",
        "is_administrative": True,
    },
    "Batticaloa": {
        "sinhala": "මඩකලපුව",
        "variants": ["batticaloa", "batti", "madakalapuwa"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Colombo": {
        "sinhala": "කොළඹ",
        "variants": ["colombo", "kolamba"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Galle": {
        "sinhala": "ගාල්ල",
        "variants": ["galle", "gaalla"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Gampaha": {
        "sinhala": "ගම්පහ",
        "variants": ["gampaha"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Hambantota": {
        "sinhala": "හම්බන්තොට",
        "variants": ["hambantota", "hambanthota"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Jaffna": {
        "sinhala": "යාපනය",
        "variants": ["jaffna", "yaapanaya", "yapanaya"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Kalutara": {
        "sinhala": "කළුතර",
        "variants": ["kalutara", "kaluthara"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Kandy": {
        "sinhala": "මහනුවර",
        "variants": ["kandy", "mahanuwara", "nuwara"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Kegalle": {
        "sinhala": "කෑගල්ල",
        "variants": ["kegalle", "kegalla", "kaagalla"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Kilinochchi": {
        "sinhala": "කිලිනොච්චිය",
        "variants": ["kilinochchi"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Kurunegala": {
        "sinhala": "කුරුණෑගල",
        "variants": ["kurunegala", "kurunegale"],
        "zone": "intermediate",
        "is_administrative": True,
    },
    "Mannar": {
        "sinhala": "මන්නාරම",
        "variants": ["mannar", "mannarama"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Matale": {
        "sinhala": "මාතලේ",
        "variants": ["matale"],
        "zone": "intermediate",
        "is_administrative": True,
    },
    "Matara": {
        "sinhala": "මාතර",
        "variants": ["matara"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Monaragala": {
        "sinhala": "මොණරාගල",
        "variants": ["monaragala", "moneragala"],
        "zone": "intermediate",
        "is_administrative": True,
    },
    "Mullaitivu": {
        "sinhala": "මුලතිව්",
        "variants": ["mullaitivu", "mullaittivu"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Nuwara Eliya": {
        "sinhala": "නුවරඑළිය",
        "variants": ["nuwara eliya", "nuwaraeliya", "nuwara-eliya", "n'eliya"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Polonnaruwa": {
        "sinhala": "පොළොන්නරුව",
        "variants": ["polonnaruwa", "pollonnaruwa"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Puttalam": {
        "sinhala": "පුත්තලම",
        "variants": ["puttalam", "puttalama"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Ratnapura": {
        "sinhala": "රත්නපුර",
        "variants": ["ratnapura", "rathnapura"],
        "zone": "wet",
        "is_administrative": True,
    },
    "Trincomalee": {
        "sinhala": "ත්‍රිකුණාමලය",
        "variants": ["trincomalee", "trinco", "thrikunamalaya"],
        "zone": "dry",
        "is_administrative": True,
    },
    "Vavuniya": {
        "sinhala": "වවුනියාව",
        "variants": ["vavuniya"],
        "zone": "dry",
        "is_administrative": True,
    },
    # Special Agronomic Project Divisions in COC Dataset
    "Mahaweli System B": {
        "sinhala": "මහවැලි B කලාපය",
        "variants": ["mahaweli system b", "mahaweli b", "system b"],
        "zone": "dry",
        "is_administrative": False,
    },
    "Mahaweli System C": {
        "sinhala": "මහවැලි C කලාපය",
        "variants": ["mahaweli system c", "mahaweli c", "system c"],
        "zone": "dry",
        "is_administrative": False,
    },
    "Mahaweli System H": {
        "sinhala": "මහවැලි H කලාපය",
        "variants": ["mahaweli system h", "mahaweli h", "system h"],
        "zone": "dry",
        "is_administrative": False,
    },
    "Udawalawa": {
        "sinhala": "උඩවලව",
        "variants": ["udawalawa", "uda walawe", "udawalawe"],
        "zone": "dry",
        "is_administrative": False,
    },
    "Whole Island": {
        "sinhala": "මුළු දිවයිනම",
        "variants": ["whole island", "island", "sri lanka"],
        "zone": "dry",
        "is_administrative": False,
    },
}

# =============================================================================
# 3. SEASONS & AGRO-ECOLOGICAL ZONES
# =============================================================================

SEASON_MAP: Dict[str, str] = {
    "maha": "Maha",
    "maha season": "Maha",
    "major season": "Maha",
    "මහ": "Maha",
    "මහ කන්නය": "Maha",
    "yala": "Yala",
    "yala season": "Yala",
    "minor season": "Yala",
    "යල": "Yala",
    "යල කන්නය": "Yala",
}

ZONE_MAP: Dict[str, str] = {
    "dry": "dry",
    "dry zone": "dry",
    "වියළි": "dry",
    "වියළි කලාපය": "dry",
    "intermediate": "intermediate",
    "intermediate zone": "intermediate",
    "අන්තර් මධ්‍ය": "intermediate",
    "අන්තර් මධ්‍ය කලාපය": "intermediate",
    "wet": "wet",
    "wet zone": "wet",
    "තෙත්": "wet",
    "තෙත් කලාපය": "wet",
}

# =============================================================================
# 4. NORMALIZATION FUNCTIONS
# =============================================================================

def _clean_str(text: Any) -> str:
    """Strip whitespace and collapse multiple spaces."""
    if not isinstance(text, str):
        text = str(text) if text is not None else ""
    return re.sub(r"\s+", " ", text).strip()


def normalize_crop(crop_input: str) -> Optional[str]:
    """
    Normalizes a crop name in English, Sinhala, or common transliterated spelling.
    Returns canonical App Crop name or None if not recognized.
    """
    if not crop_input:
        return None
    cleaned = _clean_str(crop_input).lower()

    # Exact key match
    for canonical, meta in CROP_CATALOG.items():
        if cleaned == canonical.lower():
            return canonical
        if crop_input.strip() == meta["sinhala"]:
            return canonical
        for var in meta["variants"]:
            if cleaned == var.lower():
                return canonical
    return None


def to_cost_crop(crop_input: str) -> Optional[str]:
    """
    Maps user input to the exact crop name recognized by the Cost of Cultivation (COC) ML model.
    Returns None if crop is not supported by the cost model.
    """
    canonical = normalize_crop(crop_input)
    if not canonical:
        return None
    return CROP_CATALOG[canonical].get("coc_name")


def to_price_vegetable(crop_input: str) -> Optional[str]:
    """
    Maps user input to the exact commodity name in the weekly price forecasting catalog.
    Returns None if crop has no retail market price series.
    """
    canonical = normalize_crop(crop_input)
    if not canonical:
        return None
    return CROP_CATALOG[canonical].get("price_name")


def to_calendar_crop(crop_input: str) -> Optional[str]:
    """
    Maps user input to the crop folder name in DOA Crop Calendars.
    Returns None if crop has no validated calendar poster.
    """
    canonical = normalize_crop(crop_input)
    if not canonical:
        return None
    return CROP_CATALOG[canonical].get("calendar_name")


def normalize_district(district_input: str) -> Optional[str]:
    """
    Normalizes a district or agrarian system name in English, Sinhala, or variants.
    Returns canonical District name or None if not recognized.
    """
    if not district_input:
        return None
    cleaned = _clean_str(district_input).lower()

    for canonical, meta in DISTRICT_CATALOG.items():
        if cleaned == canonical.lower():
            return canonical
        if district_input.strip() == meta["sinhala"]:
            return canonical
        for var in meta["variants"]:
            if cleaned == var.lower():
                return canonical
    return None


def normalize_season(season_input: str) -> Optional[str]:
    """
    Normalizes season input to 'Maha' or 'Yala'.
    Returns None if invalid.
    """
    if not season_input:
        return None
    cleaned = _clean_str(season_input).lower()
    return SEASON_MAP.get(cleaned)


def normalize_zone(zone_input: str) -> Optional[str]:
    """
    Normalizes agro-climatic zone input to 'dry', 'intermediate', or 'wet'.
    Returns None if invalid.
    """
    if not zone_input:
        return None
    cleaned = _clean_str(zone_input).lower()
    return ZONE_MAP.get(cleaned)


def get_district_default_zone(district: str) -> Optional[str]:
    """Returns the predominant agro-ecological zone for a canonical district."""
    norm = normalize_district(district)
    if not norm or norm not in DISTRICT_CATALOG:
        return None
    return DISTRICT_CATALOG[norm]["zone"]
