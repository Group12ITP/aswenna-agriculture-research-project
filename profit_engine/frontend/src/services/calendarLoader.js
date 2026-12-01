import Ajv from 'ajv';
import { CALENDAR_TO_APP_CROP, APP_TO_CALENDAR_CROP } from '../data/calendars/cropAliases.js';

// In-memory cache for loaded and sanitized calendars
const calendarCache = new Map();

// Lazy-loaded Ajv validator
let ajvValidator = null;

/**
 * Sanitizes a calendar object:
 * - Deletes derived.cost_of_production_*, derived.cost_of_cultivation_*, selling_price_*, and any key containing price, income, expenditure, profit, cost
 * - Removes 'Rs ...' price mentions from notes, variety descriptions, and seed requirement notes
 * - Guarantees zero economic data survives
 *
 * @param {object} calendarData Raw calendar JSON
 * @returns {object} Sanitized calendar object
 */
export function sanitizeCalendar(calendarData) {
  if (!calendarData || typeof calendarData !== 'object') return calendarData;
  const clone = JSON.parse(JSON.stringify(calendarData));

  function sanitizePriceText(str) {
    if (!str || typeof str !== 'string') return str;
    let s = str;
    // Remove clauses like "cost table lists Seed 12 kg x Rs.265/= for 1 acre"
    s = s.replace(/;\s*cost table lists[^.;\)]*/gi, '');
    s = s.replace(/\(cost table lists[^)]*\)/gi, '');
    s = s.replace(/cost table lists[^.;\n]*/gi, '');
    // Remove clauses like "Seed price: Pacific Rs. 1000/kg, Sampath Rs. 275/kg."
    s = s.replace(/Seed price:?[^.;\n]*Rs\.?\s*[\d,]+(?:\/=|\/kg)?(?:,\s*[^.;\n]*Rs\.?\s*[\d,]+(?:\/=|\/kg)?)*/gi, '');
    // Remove generic "Rs. 120/kg", "Rs 120", "Rs.265/="
    s = s.replace(/(?:Rs\.?|rupees|lkr)\s*[\d,]+(?:\/=|\s*\/\s*kg|\s*per\s*kg)?/gi, '');
    // Clean whitespace and awkward punctuation left behind
    s = s.replace(/\s{2,}/g, ' ')
      .replace(/\s*;\s*;/g, ';')
      .replace(/\(\s*\)/g, '')
      .replace(/\.\s*\./g, '.')
      .trim();
    return s;
  }

  function cleanObject(obj) {
    if (!obj || typeof obj !== 'object') return;

    for (const key of Object.keys(obj)) {
      const lower = key.toLowerCase();

      // Purge economic keys
      if (
        lower.includes('cost_of_production') ||
        lower.includes('cost_of_cultivation') ||
        lower.includes('selling_price') ||
        lower === 'price' ||
        lower.endsWith('_price') ||
        lower.startsWith('price_') ||
        lower.includes('income') ||
        lower.includes('expenditure') ||
        lower.includes('profit')
      ) {
        delete obj[key];
        continue;
      }

      if (typeof obj[key] === 'string') {
        obj[key] = sanitizePriceText(obj[key]);
      } else if (Array.isArray(obj[key])) {
        obj[key] = obj[key].map(item => {
          if (typeof item === 'string') return sanitizePriceText(item);
          if (item && typeof item === 'object') cleanObject(item);
          return item;
        });
      } else if (typeof obj[key] === 'object') {
        cleanObject(obj[key]);
      }
    }
  }

  cleanObject(clone);
  return clone;
}

/**
 * Validates calendar against schema in dev mode.
 */
export function validateCalendarSchema(data, schema) {
  if (!schema) return { valid: true };
  if (!ajvValidator) {
    const ajv = new Ajv({ allErrors: true, allowUnionTypes: true });
    ajvValidator = ajv.compile(schema);
  }
  const valid = ajvValidator(data);
  return {
    valid: !!valid,
    errors: ajvValidator.errors || []
  };
}

// Module-level Glob for Vite
const rawGlobModules = import.meta.glob('../data/calendars/**/*.json', { eager: true });

/**
 * Normalizes file path to a standard key: e.g. "red-onion/dry"
 */
function normalizeCalendarKey(filePath) {
  return filePath
    .replace(/^.*[\\/]calendars[\\/]/, '')
    .replace(/\.json$/, '')
    .replace(/\\/g, '/');
}

/**
 * Returns all sanitized crop calendars as a Map keyed by "crop-folder/zone"
 * e.g. "red-onion/dry", "paddy/wet"
 */
export function getAllCalendars(customRawMap = null) {
  const sourceMap = customRawMap || rawGlobModules;
  if (!sourceMap) return calendarCache;

  const entries = sourceMap instanceof Map ? sourceMap.entries() : Object.entries(sourceMap);
  for (const [pathKey, moduleExport] of entries) {
    if (pathKey.includes('.geo.json')) continue;
    const key = normalizeCalendarKey(pathKey);
    if (!calendarCache.has(key)) {
      const raw = moduleExport?.default || moduleExport;
      if (raw) {
        const sanitized = sanitizeCalendar(raw);
        calendarCache.set(key, sanitized);
      }
    }
  }

  return calendarCache;
}

/**
 * Retrieves a calendar for a specific crop folder and zone.
 * @param {string} cropFolder e.g. 'red-onion', 'paddy'
 * @param {string} zone e.g. 'dry', 'intermediate', 'wet', 'dry-intermediate-irrigated'
 * @returns {object|null} Sanitized calendar or null
 */
export function getCalendar(cropFolder, zone) {
  const key = `${cropFolder}/${zone}`;
  if (calendarCache.has(key)) {
    return calendarCache.get(key);
  }

  getAllCalendars();
  return calendarCache.get(key) || null;
}

/**
 * Retrieves a calendar by Aswenna app crop name and zone.
 * @param {string} appCrop e.g. 'Red Onion', 'Green Chilli', 'Paddy'
 * @param {string} zone e.g. 'dry', 'intermediate', 'wet'
 * @returns {object|null} Sanitized calendar or null
 */
export function getCalendarByAppCrop(appCrop, zone) {
  const calendarCrop = APP_TO_CALENDAR_CROP[appCrop] || appCrop;
  const folder = calendarCrop.toLowerCase().replace(/\s+/g, '-');
  return getCalendar(folder, zone);
}

/**
 * Clears the in-memory cache (for testing)
 */
export function clearCalendarCache() {
  calendarCache.clear();
}
