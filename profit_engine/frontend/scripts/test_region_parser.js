import fs from 'fs';

const DISTRICT_SPELLING_MAP = {
  'rathnapura': 'Ratnapura',
  'ratnapura': 'Ratnapura',
  'mullaittivu': 'Mullaitivu',
  'mullaitivu': 'Mullaitivu',
  'nuwara-eliya': 'Nuwara Eliya',
  'nuwara eliya': 'Nuwara Eliya',
  'kegalla': 'Kegalle',
  'kegalle': 'Kegalle'
};

const SRI_LANKA_DISTRICTS = [
  'Ampara', 'Anuradhapura', 'Badulla', 'Batticaloa', 'Colombo',
  'Galle', 'Gampaha', 'Hambantota', 'Jaffna', 'Kalutara',
  'Kandy', 'Kegalle', 'Kilinochchi', 'Kurunegala', 'Mannar',
  'Matale', 'Matara', 'Monaragala', 'Mullaitivu', 'Nuwara Eliya',
  'Polonnaruwa', 'Puttalam', 'Ratnapura', 'Trincomalee', 'Vavuniya'
];

function normalizeDistrictName(rawName) {
  if (!rawName) return null;
  const cleaned = rawName.trim();
  const lower = cleaned.toLowerCase();
  if (DISTRICT_SPELLING_MAP[lower]) return DISTRICT_SPELLING_MAP[lower];
  const found = SRI_LANKA_DISTRICTS.find(d => d.toLowerCase() === lower);
  return found || cleaned;
}

export function parseRegionString(regionStr) {
  if (!regionStr || typeof regionStr !== 'string') return null;
  const s = regionStr.trim();

  // Extract AEZ codes e.g. DL-1, DL-1a, DL-1c, DL-1d, DL-2, DL-2a, DL-2b, DL-3, DL-4, DL-5, IL-1, IL-2, IL-3, IM-1, IM-2, IM-3, IM-4, IU-2, IU-3, WL-1, WL-2, WL-3, WL-4, WM-1, WM-2, WM-3, WU-1, WU-2, WU-3
  const aezMatches = s.match(/\b([DILMWU]{2}\s*-\s*[0-9]+[a-z]?|[DILMWU]{2}\s*-\s*[0-9]+)\b/gi) || [];
  const aezCodes = Array.from(new Set(aezMatches.map(m => m.replace(/\s+/g, '').toUpperCase())));

  // Check which district is mentioned in the string
  let matchedDistrict = null;
  for (const d of SRI_LANKA_DISTRICTS) {
    const reg = new RegExp('\\b' + d + '\\b', 'i');
    if (reg.test(s)) {
      matchedDistrict = d;
      break;
    }
  }

  // Handle special spellings (Rathnapura, Mullaittivu, Nuwara-Eliya, Kegalla)
  if (!matchedDistrict) {
    for (const [variant, canon] of Object.entries(DISTRICT_SPELLING_MAP)) {
      const reg = new RegExp('\\b' + variant + '\\b', 'i');
      if (reg.test(s)) {
        matchedDistrict = canon;
        break;
      }
    }
  }

  if (matchedDistrict) {
    return {
      district: matchedDistrict,
      aezCodes,
      raw: s
    };
  }

  // General or system region e.g. "Mahaweli System B, C & Uda Walawe Project" or "Low country wet zone"
  return {
    district: null,
    systemOrZone: s,
    aezCodes,
    raw: s
  };
}

const files = fs.readdirSync('src/data/calendars', { recursive: true }).filter(f => f.endsWith('.json') && !f.endsWith('.geo.json'));
console.log('Testing parseRegionString on all files...');

let totalRegions = 0;
let districtRegions = 0;
let systemRegions = 0;

for (const f of files) {
  const d = JSON.parse(fs.readFileSync('src/data/calendars/' + f, 'utf8'));
  for (const r of d.regions || []) {
    totalRegions++;
    const res = parseRegionString(r);
    if (res.district) {
      districtRegions++;
    } else {
      systemRegions++;
    }
  }
}

console.log(`Parsed ${totalRegions} regions: ${districtRegions} mapped to districts, ${systemRegions} system/zone broad entries.`);
