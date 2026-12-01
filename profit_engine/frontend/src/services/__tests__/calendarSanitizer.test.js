import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { sanitizeCalendar } from '../calendarLoader.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const baseDir = path.resolve(__dirname, '../../data/calendars');

function getCalendarFiles(dir) {
  let results = [];
  if (!fs.existsSync(dir)) return results;
  for (const item of fs.readdirSync(dir)) {
    const full = path.join(dir, item);
    if (fs.statSync(full).isDirectory()) {
      results = results.concat(getCalendarFiles(full));
    } else if (item.endsWith('.json') && !item.endsWith('.geo.json')) {
      results.push(full);
    }
  }
  return results;
}

describe('calendarSanitizer Service', () => {
  const files = getCalendarFiles(baseDir);

  it('found all 26 calendar files in data directory', () => {
    expect(files.length).toBe(26);
  });

  it('fails if any raw economic key or Rs price string survives sanitizeCalendar() across all 26 calendar files', () => {
    let survivingEconomicKeys = [];
    let survivingPriceStrings = [];

    function searchForEconomicData(obj, currentPath = '', fileName = '') {
      if (!obj || typeof obj !== 'object') return;

      for (const [key, value] of Object.entries(obj)) {
        const fullPath = currentPath ? `${currentPath}.${key}` : key;
        const lowerKey = key.toLowerCase();

        // Check for forbidden economic keys
        if (
          lowerKey.includes('cost_of_production') ||
          lowerKey.includes('cost_of_cultivation') ||
          lowerKey.includes('selling_price') ||
          lowerKey === 'price' ||
          lowerKey.endsWith('_price') ||
          lowerKey.startsWith('price_') ||
          lowerKey.includes('income') ||
          lowerKey.includes('expenditure') ||
          lowerKey.includes('profit')
        ) {
          survivingEconomicKeys.push({
            file: fileName,
            path: fullPath,
            key
          });
        }

        // Check for forbidden "Rs ..." price text in string values
        if (typeof value === 'string' && /(?:Rs\.?|rupees|lkr)\s*[\d,]+/i.test(value)) {
          survivingPriceStrings.push({
            file: fileName,
            path: fullPath,
            value
          });
        }

        if (typeof value === 'object') {
          searchForEconomicData(value, fullPath, fileName);
        }
      }
    }

    for (const filePath of files) {
      const fileName = path.basename(filePath);
      const rawContent = JSON.parse(fs.readFileSync(filePath, 'utf8'));
      const sanitized = sanitizeCalendar(rawContent);

      searchForEconomicData(sanitized, '', fileName);
    }

    expect(survivingEconomicKeys).toEqual([]);
    expect(survivingPriceStrings).toEqual([]);
  });

  it('sanitizes derived.cost_of_production_* and seed prices in artificial economic mock payload', () => {
    const mockDirtyCalendar = {
      crop: 'Test Crop',
      scenarios: [
        {
          scenario: 'main',
          derived: {
            cost_of_production_per_acre: 154000,
            selling_price_rs_per_kg: 250,
            gross_income: 300000,
            net_profit: 146000,
            yield_kg_ac: 1200
          },
          varieties: [
            {
              id: 'v1',
              name: 'Variety A',
              notes: 'Seed price Rs. 120/kg. High vigor.'
            }
          ]
        }
      ],
      seed_requirement: [
        {
          type: 'seed',
          notes: 'Standard rate 12 kg/ac (cost table lists Seed 12 kg x Rs.265/= for 1 acre)'
        }
      ]
    };

    const sanitized = sanitizeCalendar(mockDirtyCalendar);

    expect(sanitized.scenarios[0].derived.cost_of_production_per_acre).toBeUndefined();
    expect(sanitized.scenarios[0].derived.selling_price_rs_per_kg).toBeUndefined();
    expect(sanitized.scenarios[0].derived.gross_income).toBeUndefined();
    expect(sanitized.scenarios[0].derived.net_profit).toBeUndefined();
    expect(sanitized.scenarios[0].derived.yield_kg_ac).toBe(1200);

    expect(sanitized.scenarios[0].varieties[0].notes).not.toContain('Rs. 120/kg');
    expect(sanitized.seed_requirement[0].notes).not.toContain('Rs.265/=');
  });
});
