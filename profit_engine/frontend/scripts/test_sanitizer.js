import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const baseDir = path.resolve(__dirname, '../src/data/calendars');

function getFiles(dir) {
  let res = [];
  for (const item of fs.readdirSync(dir)) {
    const full = path.join(dir, item);
    if (fs.statSync(full).isDirectory()) res = res.concat(getFiles(full));
    else if (item.endsWith('.json') && !item.endsWith('.geo.json')) res.push(full);
  }
  return res;
}

/**
 * Sanitizes a calendar object:
 * 1. Deep clones object
 * 2. Deletes derived.cost_of_production_*, and any key matching price, income, expenditure, profit, cost
 * 3. Strips 'Rs ...' price mentions from notes and text
 */
export function sanitizeCalendar(calendarData) {
  if (!calendarData || typeof calendarData !== 'object') return calendarData;
  const clone = JSON.parse(JSON.stringify(calendarData));

  function cleanValue(val) {
    if (typeof val === 'string') {
      return sanitizePriceText(val);
    }
    if (Array.isArray(val)) {
      return val.map(item => cleanValue(item));
    }
    if (val && typeof val === 'object') {
      cleanObject(val);
      return val;
    }
    return val;
  }

  function cleanObject(obj) {
    if (!obj || typeof obj !== 'object') return;

    for (const key of Object.keys(obj)) {
      const lower = key.toLowerCase();

      // Delete any economic keys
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
        obj[key] = obj[key].map(item => cleanValue(item));
      } else if (typeof obj[key] === 'object') {
        cleanObject(obj[key]);
      }
    }
  }

  function sanitizePriceText(str) {
    if (!str) return str;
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

  cleanObject(clone);
  return clone;
}

const files = getFiles(baseDir);
console.log('Testing sanitizeCalendar on all', files.length, 'files...');

let totalSurvivingKeys = 0;
let totalSurvivingRs = 0;

for (const f of files) {
  const raw = JSON.parse(fs.readFileSync(f, 'utf8'));
  const sanitized = sanitizeCalendar(raw);

  function audit(obj, path = '') {
    if (!obj || typeof obj !== 'object') return;
    for (const [k, v] of Object.entries(obj)) {
      const curPath = path ? `${path}.${k}` : k;
      const lower = k.toLowerCase();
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
        console.error(`SURVIVED ECONOMIC KEY in ${f}: ${curPath}`);
        totalSurvivingKeys++;
      }
      if (typeof v === 'string' && /(?:Rs\.?|rupees|lkr)\s*[\d,]+/i.test(v)) {
        console.error(`SURVIVED RS TEXT in ${f}: ${curPath} -> "${v}"`);
        totalSurvivingRs++;
      }
      if (typeof v === 'object') audit(v, curPath);
    }
  }

  audit(sanitized);
}

console.log(`Sanitization audit complete:`);
console.log(`Surviving economic keys: ${totalSurvivingKeys}`);
console.log(`Surviving Rs price texts: ${totalSurvivingRs}`);
