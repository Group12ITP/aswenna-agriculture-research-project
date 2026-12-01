import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { parseTimingText } from '../timingParser.js';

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

describe('timingParser Service', () => {
  it('parses standard multi-season window: "Maha Jan W3-W4; Yala May W2-W3"', () => {
    const result = parseTimingText('Maha Jan W3-W4; Yala May W2-W3');
    expect(result).toEqual([
      {
        season: 'maha',
        from: { month: 1, week: 3 },
        to: { month: 1, week: 4 }
      },
      {
        season: 'yala',
        from: { month: 5, week: 2 },
        to: { month: 5, week: 3 }
      }
    ]);
  });

  it('parses cross-month range: "Maha Feb W4-Mar W1"', () => {
    const result = parseTimingText('Maha Feb W4-Mar W1');
    expect(result).toEqual([
      {
        season: 'maha',
        from: { month: 2, week: 4 },
        to: { month: 3, week: 1 }
      }
    ]);
  });

  it('parses multiple segments in a single season: "Yala Jun W1-W2, Jun W3-W4, Jul W1-W2"', () => {
    const result = parseTimingText('Yala Jun W1-W2, Jun W3-W4, Jul W1-W2');
    expect(result).toEqual([
      {
        season: 'yala',
        from: { month: 6, week: 1 },
        to: { month: 6, week: 2 }
      },
      {
        season: 'yala',
        from: { month: 6, week: 3 },
        to: { month: 6, week: 4 }
      },
      {
        season: 'yala',
        from: { month: 7, week: 1 },
        to: { month: 7, week: 2 }
      }
    ]);
  });

  it('parses prefixed operation string: "Direct seeding with basal fertilizer: Maha Nov W1-W2; Yala Apr W1-W2"', () => {
    const result = parseTimingText('Direct seeding with basal fertilizer: Maha Nov W1-W2; Yala Apr W1-W2');
    expect(result).toEqual([
      {
        season: 'maha',
        from: { month: 11, week: 1 },
        to: { month: 11, week: 2 }
      },
      {
        season: 'yala',
        from: { month: 4, week: 1 },
        to: { month: 4, week: 2 }
      }
    ]);
  });

  it('parses single weeks: "First weed control: Maha Nov W3; Yala Apr W3"', () => {
    const result = parseTimingText('First weed control: Maha Nov W3; Yala Apr W3');
    expect(result).toEqual([
      {
        season: 'maha',
        from: { month: 11, week: 3 },
        to: { month: 11, week: 3 }
      },
      {
        season: 'yala',
        from: { month: 4, week: 3 },
        to: { month: 4, week: 3 }
      }
    ]);
  });

  it('safely returns parseFailed: true for non-calendar agronomic advice strings rather than guessing', () => {
    const testCases = [
      'Selection of medium, well-matured mother bulbs with sealed neck. 500 bulbs required per acre.',
      'Spacing: 22.5 cm x 22.5 cm or 22.5 cm x 15 cm',
      'Polythene cover used to protect from direct sun light; height 3 ft',
      'Best time to Pollinate - From 10.00am to 2.00 pm',
      'First top dressing applied 2 weeks after planting',
      'Store under 10 °C - 15 °C for two weeks',
      '',
      null,
      undefined
    ];

    testCases.forEach(tc => {
      const res = parseTimingText(tc);
      expect(res.parseFailed).toBe(true);
    });
  });

  it('processes all 212 distinct details strings found in the 26 calendar files without throwing exceptions', () => {
    const files = getCalendarFiles(baseDir);
    const allDetails = new Set();
    for (const f of files) {
      const d = JSON.parse(fs.readFileSync(f, 'utf8'));
      for (const sc of d.scenarios || []) {
        for (const op of sc.operations || []) {
          if (op.details && typeof op.details === 'string') {
            allDetails.add(op.details.trim());
          }
        }
      }
    }

    expect(allDetails.size).toBe(212);

    let parsedCount = 0;
    let failedCount = 0;

    for (const detailsString of allDetails) {
      const result = parseTimingText(detailsString);
      if (Array.isArray(result)) {
        parsedCount++;
        expect(result.length).toBeGreaterThan(0);
        result.forEach(w => {
          expect(w).toHaveProperty('season');
          expect(w).toHaveProperty('from');
          expect(w).toHaveProperty('to');
          expect(w.from.month).toBeGreaterThanOrEqual(1);
          expect(w.from.month).toBeLessThanOrEqual(12);
          expect(w.from.week).toBeGreaterThanOrEqual(1);
          expect(w.from.week).toBeLessThanOrEqual(4);
          expect(w.to.month).toBeGreaterThanOrEqual(1);
          expect(w.to.month).toBeLessThanOrEqual(12);
          expect(w.to.week).toBeGreaterThanOrEqual(1);
          expect(w.to.week).toBeLessThanOrEqual(4);
        });
      } else {
        failedCount++;
        expect(result.parseFailed).toBe(true);
      }
    }

    expect(parsedCount).toBe(157);
    expect(failedCount).toBe(55);
  });
});
