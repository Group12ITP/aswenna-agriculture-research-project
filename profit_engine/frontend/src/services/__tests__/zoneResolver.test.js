import { describe, it, expect, beforeAll } from 'vitest';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { resolveZone, parseRegionString, getAezPlainDescription } from '../zoneResolver.js';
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

describe('zoneResolver Service', () => {
  const customCalendarsMap = new Map();

  beforeAll(() => {
    const files = getCalendarFiles(baseDir);
    for (const f of files) {
      const rel = path.relative(baseDir, f).replace(/\\/g, '/').replace(/\.json$/, '');
      const raw = JSON.parse(fs.readFileSync(f, 'utf8'));
      customCalendarsMap.set(rel, sanitizeCalendar(raw));
    }
  });

  it('resolves Red Onion in Jaffna to Dry Zone calendar with DL-3, DL-4 AEZ codes', () => {
    const result = resolveZone('Red Onion', 'Jaffna', null, customCalendarsMap);

    expect(result.status).toBe('ok');
    expect(result.candidate).toBeDefined();
    expect(result.candidate.fileKey).toBe('red-onion/dry');
    expect(result.candidate.primaryZone).toBe('dry');
    expect(result.candidate.aezCodes).toContain('DL-3');
    expect(result.candidate.aezCodes).toContain('DL-4');
  });

  it('detects ambiguity for Red Onion in Badulla (appears in both Dry and Intermediate files)', () => {
    const result = resolveZone('Red Onion', 'Badulla', null, customCalendarsMap);

    expect(result.status).toBe('ambiguous');
    expect(result.candidates.length).toBe(2);

    const dryCandidate = result.candidates.find(c => c.primaryZone === 'dry');
    const intermediateCandidate = result.candidates.find(c => c.primaryZone === 'intermediate');

    expect(dryCandidate).toBeDefined();
    expect(intermediateCandidate).toBeDefined();
    expect(dryCandidate.aezCodes).toContain('DL-1');
    expect(intermediateCandidate.aezCodes).toEqual(expect.arrayContaining(['IU-2', 'IU-3', 'IM-1', 'IL-2']));
    expect(result.promptMessage).toContain('Badulla');
  });

  it('detects ambiguity for Red Onion in Kurunegala (appears in Dry DL-1 and Intermediate IL-1, IL-3)', () => {
    const result = resolveZone('Red Onion', 'Kurunegala', null, customCalendarsMap);

    expect(result.status).toBe('ambiguous');
    expect(result.candidates.length).toBe(2);

    const zones = result.candidates.map(c => c.primaryZone);
    expect(zones).toContain('dry');
    expect(zones).toContain('intermediate');
  });

  it('resolves Paddy Dry-Intermediate Irrigated vs Rainfed correctly', () => {
    const irrigated = resolveZone('Paddy', 'Anuradhapura', 'irrigated', customCalendarsMap);
    expect(irrigated.status).toBe('ok');
    expect(irrigated.candidate.fileKey).toBe('paddy/dry-intermediate-irrigated');
    expect(irrigated.candidate.irrigation).toContain('irrigated');

    const rainfed = resolveZone('Paddy', 'Anuradhapura', 'rainfed', customCalendarsMap);
    expect(rainfed.status).toBe('ok');
    expect(rainfed.candidate.fileKey).toBe('paddy/dry-intermediate-rainfed');
    expect(rainfed.candidate.irrigation).toContain('rainfed');
  });

  it('resolves Paddy in Wet Zone (Colombo, Galle) to wet calendar', () => {
    const colombo = resolveZone('Paddy', 'Colombo', null, customCalendarsMap);
    expect(colombo.status).toBe('ok');
    expect(colombo.candidate.fileKey).toBe('paddy/wet');
    expect(colombo.candidate.primaryZone).toBe('wet');

    const galle = resolveZone('Paddy', 'Galle', null, customCalendarsMap);
    expect(galle.status).toBe('ok');
    expect(galle.candidate.fileKey).toBe('paddy/wet');
  });

  it('returns no_calendar_for_crop for crop with no calendar files (e.g. Tomato)', () => {
    const result = resolveZone('Tomato', 'Jaffna', null, customCalendarsMap);
    expect(result.status).toBe('no_calendar_for_crop');
    expect(result.candidates).toEqual([]);
  });

  it('returns no_calendar_for_district when district is not cultivated for that crop in posters', () => {
    // Potato wet calendar is strictly Nuwara Eliya; dry is Jaffna/Kalpitiya; intermediate is Badulla
    // Colombo does not cultivate Potato according to the calendar posters
    const result = resolveZone('Potato', 'Colombo', null, customCalendarsMap);
    expect(result.status).toBe('no_calendar_for_district');
    expect(result.candidates).toEqual([]);
  });

  it('translates AEZ codes to farmer-friendly plain-language descriptions', () => {
    const dl1 = getAezPlainDescription('DL-1');
    expect(dl1).toContain('Dry Zone Lowland');

    const iu3 = getAezPlainDescription('IU-3');
    expect(iu3).toContain('Intermediate Up-Country');
    expect(iu3).toContain('Welimada');

    const wl1 = getAezPlainDescription('WL-1');
    expect(wl1).toContain('Wet Lowland');
  });
});
