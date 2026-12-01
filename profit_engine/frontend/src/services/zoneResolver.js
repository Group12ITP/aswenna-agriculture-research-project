import { DISTRICT_TO_ZONES } from '../data/calendars/districtZones.js';
import { APP_TO_CALENDAR_CROP } from '../data/calendars/cropAliases.js';
import { getAllCalendars, getCalendar } from './calendarLoader.js';

export const SRI_LANKA_DISTRICTS = [
  'Ampara', 'Anuradhapura', 'Badulla', 'Batticaloa', 'Colombo',
  'Galle', 'Gampaha', 'Hambantota', 'Jaffna', 'Kalutara',
  'Kandy', 'Kegalle', 'Kilinochchi', 'Kurunegala', 'Mannar',
  'Matale', 'Matara', 'Monaragala', 'Mullaitivu', 'Nuwara Eliya',
  'Polonnaruwa', 'Puttalam', 'Ratnapura', 'Trincomalee', 'Vavuniya'
];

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

/**
 * Friendly plain-language translations for Sri Lankan Agro-Ecological Zones (AEZ)
 */
export const AEZ_PLAIN_NAMES = {
  'DL-1': 'Dry Zone Lowland - North Central & Eastern Plains',
  'DL-1a': 'Dry Zone Lowland - Vavuniya & Northern Fringe',
  'DL-1c': 'Dry Zone Lowland - Trincomalee Coastal Strip',
  'DL-1d': 'Dry Zone Lowland - Inland Dry Basin',
  'DL-1F': 'Dry Zone Lowland - Mannar Basin',
  'DL-2': 'Dry Zone Lowland - Batticaloa & Ampara Coastal',
  'DL-2a': 'Dry Zone Lowland - Batticaloa / Ampara Plains',
  'DL-2b': 'Dry Zone Lowland - South-Eastern Coastal Plains',
  'DL-3': 'Dry Zone Lowland - Jaffna Peninsula & Kalpitiya Coastal Sands',
  'DL-4': 'Dry Zone Lowland - Kilinochchi & Northern Coast',
  'DL-5': 'Dry Zone Lowland - Hambantota & Ruhuna Arid Lowlands',
  'IL-1': 'Intermediate Lowland - North-Western Plains (Kurunegala/Puttalam)',
  'IL-2': 'Intermediate Lowland - Uva & Sabaragamuwa Lowland Foot-slopes',
  'IL-3': 'Intermediate Lowland - Intermediate Interior Basin',
  'IM-1': 'Intermediate Mid-Country - Central Foothills & Dumbara',
  'IM-2': 'Intermediate Mid-Country - Badulla & Monaragala Valleys',
  'IM-3': 'Intermediate Mid-Country - Matale Slopes',
  'IM-4': 'Intermediate Mid-Country - High Intermediate Escarpment',
  'IU-2': 'Intermediate Up-Country - Uva Highland Slopes',
  'IU-3': 'Intermediate Up-Country - Welimada & Bandarawela Basin',
  'WL-1': 'Wet Lowland - Western Coastal Belt (Gampaha/Kalutara)',
  'WL-2': 'Wet Lowland - Sabaragamuwa Foothills',
  'WL-3': 'Wet Lowland - Mid-Kelani Valley',
  'WL-4': 'Wet Lowland - Galle & Southern Coast',
  'WM-1': 'Wet Mid-Country - Kandy Plateau',
  'WM-2': 'Wet Mid-Country - Nawalapitiya Slopes',
  'WM-3': 'Wet Mid-Country - Rakwana Hills',
  'WU-1': 'Wet Up-Country - Upper Mahaweli & Hatton Plateau',
  'WU-2': 'Wet Up-Country - High Montane Slopes',
  'WU-3': 'Wet Up-Country - Nuwara Eliya Mountain Basin'
};

export function getAezPlainDescription(code) {
  const c = code.replace(/\s+/g, '').toUpperCase();
  return AEZ_PLAIN_NAMES[c] || `Agro-Ecological Region ${c}`;
}

/**
 * Normalizes district name against standard Sri Lanka district list.
 */
export function normalizeDistrict(rawDistrict) {
  if (!rawDistrict) return null;
  const cleaned = rawDistrict.trim();
  const lower = cleaned.toLowerCase();
  if (DISTRICT_SPELLING_MAP[lower]) return DISTRICT_SPELLING_MAP[lower];
  const found = SRI_LANKA_DISTRICTS.find(d => d.toLowerCase() === lower);
  return found || cleaned;
}

/**
 * Parses regions strings like:
 * "Jaffna DL-3, DL-4"
 * "Badulla DL-1, IL-2, IM-1, IM-2"
 * "Nuwara-Eliya District (WU-1: ...)"
 * into { district, aezCodes[], raw }
 */
export function parseRegionString(regionStr) {
  if (!regionStr || typeof regionStr !== 'string') return null;
  const s = regionStr.trim();

  // Extract AEZ codes
  const aezMatches = s.match(/\b([DILMWU]{2}\s*-\s*[0-9]+[a-z]?|[DILMWU]{2}\s*-\s*[0-9]+)\b/gi) || [];
  const aezCodes = Array.from(new Set(aezMatches.map(m => m.replace(/\s+/g, '').toUpperCase())));

  // Detect district name
  let matchedDistrict = null;
  for (const d of SRI_LANKA_DISTRICTS) {
    const reg = new RegExp('\\b' + d + '\\b', 'i');
    if (reg.test(s)) {
      matchedDistrict = d;
      break;
    }
  }

  if (!matchedDistrict) {
    for (const [variant, canon] of Object.entries(DISTRICT_SPELLING_MAP)) {
      const reg = new RegExp('\\b' + variant + '\\b', 'i');
      if (reg.test(s)) {
        matchedDistrict = canon;
        break;
      }
    }
  }

  return {
    district: matchedDistrict,
    aezCodes,
    raw: s
  };
}

/**
 * Resolves calendar file candidates for a given crop, district, and irrigation type.
 *
 * Rules:
 * - If no calendar file exists for appCrop -> status: 'no_calendar_for_crop'
 * - If district isn't covered for this crop -> status: 'no_calendar_for_district'
 * - If exactly 1 calendar matches -> status: 'ok'
 * - If district appears in more than one zone file -> status: 'ambiguous' (returns candidates for UI selection)
 *
 * @param {string} appCrop e.g. "Red Onion", "Green Chilli", "Paddy", "Tomato"
 * @param {string} district e.g. "Jaffna", "Badulla", "Kurunegala"
 * @param {string|null} irrigation "irrigated" | "rainfed" | null
 * @param {Map|object|null} customCalendarsMap optional pre-loaded calendar map
 * @returns {object} { status, candidate, candidates, appCrop, district, cropFolder }
 */
export function resolveZone(appCrop, district, irrigation = null, customCalendarsMap = null) {
  const normDistrict = normalizeDistrict(district);
  const calendarCrop = APP_TO_CALENDAR_CROP[appCrop] || appCrop;
  const cropFolder = calendarCrop ? calendarCrop.toLowerCase().replace(/\s+/g, '-') : null;

  const allCalendars = customCalendarsMap || getAllCalendars();
  const cropCalendarEntries = [];

  // Find all calendar files for this crop folder
  for (const [key, calendarData] of allCalendars.entries()) {
    if (key.startsWith(`${cropFolder}/`) && !key.endsWith('ipm')) {
      cropCalendarEntries.push({ key, data: calendarData });
    }
  }

  if (cropCalendarEntries.length === 0) {
    return {
      status: 'no_calendar_for_crop',
      appCrop,
      district: normDistrict,
      cropFolder,
      candidates: []
    };
  }

  const districtZones = normDistrict ? (DISTRICT_TO_ZONES[normDistrict] || []) : [];
  const matchedCandidates = [];

  for (const entry of cropCalendarEntries) {
    const { key, data } = entry;
    const fileZones = data.zones || [];
    const fileIrrigation = data.irrigation || [];

    // Filter by irrigation if explicitly requested and file defines irrigation
    if (irrigation && fileIrrigation.length > 0 && !fileIrrigation.includes(irrigation)) {
      continue;
    }

    // Check if district is covered in this file
    let districtMatched = false;
    let matchedAezCodes = [];

    // Case 1: Paddy
    if (cropFolder === 'paddy') {
      const isWetFile = fileZones.includes('wet');
      const districtIsWet = districtZones.includes('wet');
      const districtIsDryOrIntermediate = districtZones.includes('dry') || districtZones.includes('intermediate');

      if (isWetFile && districtIsWet) {
        districtMatched = true;
      } else if (!isWetFile && districtIsDryOrIntermediate) {
        districtMatched = true;
      }
    } else {
      // Case 2: General crops: check data.regions
      const parsedRegions = (data.regions || []).map(parseRegionString);
      const districtRegionMatches = parsedRegions.filter(r => r.district === normDistrict);

      if (districtRegionMatches.length > 0) {
        districtMatched = true;
        for (const rm of districtRegionMatches) {
          matchedAezCodes.push(...rm.aezCodes);
        }
        matchedAezCodes = Array.from(new Set(matchedAezCodes));
      } else {
        // Fallback check: if regions list is empty or broad, check zone intersection
        const hasZoneMatch = fileZones.some(z => districtZones.includes(z));
        if (hasZoneMatch && (data.regions || []).length === 0) {
          districtMatched = true;
        }
      }
    }

    if (districtMatched) {
      const plainDescriptions = matchedAezCodes.length > 0
        ? matchedAezCodes.map(code => ({ code, plainText: getAezPlainDescription(code) }))
        : fileZones.map(z => ({
            code: z.toUpperCase(),
            plainText: z === 'dry' ? 'Dry Zone Plains' : z === 'intermediate' ? 'Intermediate Climatic Zone' : 'Wet Zone Lowlands & Hills'
          }));

      matchedCandidates.push({
        fileKey: key,
        crop: data.crop,
        appCrop: data.app_crop,
        zones: data.zones,
        primaryZone: data.zones[0] || 'dry',
        irrigation: data.irrigation,
        sourceFile: data.source_file,
        sourceYear: data.source_year || 2013,
        aezCodes: matchedAezCodes,
        plainDescriptions,
        calendarData: data
      });
    }
  }

  if (matchedCandidates.length === 0) {
    return {
      status: 'no_calendar_for_district',
      appCrop,
      district: normDistrict,
      cropFolder,
      districtZones,
      candidates: []
    };
  }

  if (matchedCandidates.length === 1) {
    return {
      status: 'ok',
      candidate: matchedCandidates[0],
      candidates: matchedCandidates,
      appCrop,
      district: normDistrict,
      cropFolder
    };
  }

  // Multiple candidates (e.g. Badulla has Dry and Intermediate files, Kurunegala has Dry and Intermediate files)
  return {
    status: 'ambiguous',
    candidate: null,
    candidates: matchedCandidates,
    appCrop,
    district: normDistrict,
    cropFolder,
    promptMessage: `Which agro-ecological zone is your field in (${normDistrict})?`
  };
}
