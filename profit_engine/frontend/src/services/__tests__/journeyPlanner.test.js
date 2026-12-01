import { describe, it, expect } from 'vitest';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { buildJourneyPlan, addDays } from '../journeyPlanner.js';
import { sanitizeCalendar } from '../calendarLoader.js';
import { useJourneyStore } from '../../hooks/useJourney.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const redOnionDryPath = path.resolve(__dirname, '../../data/calendars/red-onion/dry.json');
const maizeDryPath = path.resolve(__dirname, '../../data/calendars/maize/dry.json');

describe('journeyPlanner Service & useJourney Hook', () => {
  it('keeps missing harvest dates and unresolved fertilizer dates unavailable', () => {
    const plan = buildJourneyPlan({
      calendarData: { crop: 'Example', scenarios: [{ scenario: 'main', varieties: [],
        operations: [], fertilizer_schedule: [{ timing_label: 'Timing not transcribed', urea_kg_ac: 12 }] }] },
      scenarioKey: 'main', season: 'maha', plantingDate: '2026-10-15', acreage: 1,
    });
    expect(plan.harvest.expectedStartDate).toBeNull();
    expect(plan.harvest.expectedEndDate).toBeNull();
    expect(plan.fertilizer.schedule[0].applicationDate).toBeNull();
    expect(plan.sourceYear).toBeNull();
  });

  const redOnionData = sanitizeCalendar(JSON.parse(fs.readFileSync(redOnionDryPath, 'utf8')));
  const maizeData = sanitizeCalendar(JSON.parse(fs.readFileSync(maizeDryPath, 'utf8')));

  it('builds a journey plan for Red Onion using typical harvest window when variety has no duration_days', () => {
    const plan = buildJourneyPlan({
      calendarData: redOnionData,
      scenarioKey: 'main',
      season: 'maha',
      plantingDate: '2026-10-15',
      acreage: 1.0
    });

    expect(plan.isValid).toBe(true);
    expect(plan.crop).toBe('Red Onion');
    expect(plan.harvest.isTypicalWindow).toBe(true);
    expect(plan.harvest.approximate).toBe(true);
    expect(plan.harvest.label).toContain('Typical harvest window');

    // Fertilizer dated schedule
    expect(plan.fertilizer.schedule.length).toBeGreaterThan(0);
    const firstFert = plan.fertilizer.schedule[0];
    expect(firstFert).toHaveProperty('applicationDate');
    expect(firstFert).toHaveProperty('scaledTotal');
    expect(firstFert.scaledTotal).toHaveProperty('urea');

    // Fertilizer Shopping list has quantities only, strictly NO price keys
    expect(plan.fertilizer.shoppingList).toHaveProperty('urea_kg');
    expect(plan.fertilizer.shoppingList).toHaveProperty('tsp_kg');
    expect(plan.fertilizer.shoppingList).toHaveProperty('mop_kg');
    expect(plan.fertilizer.shoppingList.price).toBeUndefined();
    expect(plan.fertilizer.shoppingList.cost).toBeUndefined();
  });

  const blackGramDryPath = path.resolve(__dirname, '../../data/calendars/black-gram/dry.json');
  const blackGramData = sanitizeCalendar(JSON.parse(fs.readFileSync(blackGramDryPath, 'utf8')));

  it('builds a journey plan using exact duration_days when variety has duration_days', () => {
    // Single number duration (MI-1: 90 days)
    const plan90 = buildJourneyPlan({
      calendarData: blackGramData,
      scenarioKey: 'main',
      season: 'maha',
      plantingDate: '2026-10-15',
      acreage: 2.0,
      varietyId: 'mi_1'
    });

    expect(plan90.isValid).toBe(true);
    expect(plan90.harvest.isTypicalWindow).toBe(false);
    expect(plan90.harvest.approximate).toBe(false);
    expect(plan90.harvest.durationDays).toBe(90);
    expect(plan90.harvest.expectedStartDate).toBe(addDays('2026-10-15', 90));
    expect(plan90.harvest.expectedEndDate).toBe(addDays('2026-10-15', 90));

    // Range duration (Anuradha: 65-70 days)
    const planRange = buildJourneyPlan({
      calendarData: blackGramData,
      scenarioKey: 'main',
      season: 'maha',
      plantingDate: '2026-10-15',
      acreage: 2.0,
      varietyId: 'anuradha'
    });
    expect(planRange.harvest.durationDays).toBe('65-70');
    expect(planRange.harvest.expectedStartDate).toBe(addDays('2026-10-15', 65));
    expect(planRange.harvest.expectedEndDate).toBe(addDays('2026-10-15', 70));

    // Scaled for 2.0 acres
    expect(plan90.acreage).toBe(2.0);
    const basal = plan90.fertilizer.schedule.find(f => /basal/i.test(f.label));
    if (basal) {
      expect(basal.scaledTotal.tsp).toBe(basal.ratesPerAcre.tsp * 2);
    }
  });

  it('labels poster reference yield strictly as "DOA reference yield" and isolates it from financials', () => {
    const plan = buildJourneyPlan({
      calendarData: redOnionData,
      scenarioKey: 'main',
      season: 'maha',
      plantingDate: '2026-10-15',
      acreage: 1.0
    });

    expect(plan.doaReferenceYield).toBeDefined();
    expect(plan.doaReferenceYield.label).toContain('DOA reference yield');
    // Ensure no monetary or profit keys exist in the plan
    expect(plan.cost).toBeUndefined();
    expect(plan.profit).toBeUndefined();
    expect(plan.income).toBeUndefined();
  });

  it('calculates "Where am I today?" stage dynamically based on elapsed days', () => {
    const store = useJourneyStore.getState();

    // Planting date 20 days ago -> Vegetative / Feed Stage (Stage 6)
    const twentyDaysAgo = new Date(Date.now() - 20 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
    const res1 = store.whereAmIToday(new Date(), twentyDaysAgo);
    expect(res1.stage).toBe(6);
    expect(res1.daysSincePlanting).toBe(20);

    // Planting date in the future (10 days from now) -> Prepare Stage (Stage 4)
    const tenDaysFuture = new Date(Date.now() + 10 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
    const res2 = store.whereAmIToday(new Date(), tenDaysFuture);
    expect(res2.stage).toBe(4);

    // Planting date 100 days ago -> Harvest Stage (Stage 9)
    const hundredDaysAgo = new Date(Date.now() - 100 * 24 * 60 * 60 * 1000).toISOString().split('T')[0];
    const res3 = store.whereAmIToday(new Date(), hundredDaysAgo);
    expect(res3.stage).toBe(9);
  });

  it('projects fertilizer dates accurately for a given planting date across Maha and Yala seasons', () => {
    // Maha planting on Oct 20
    const mahaPlan = buildJourneyPlan({
      calendarData: redOnionData,
      season: 'maha',
      plantingDate: '2026-10-20',
      acreage: 1.0
    });
    expect(mahaPlan.fertilizer.schedule[0].applicationDate).toBe('2026-10-20');
    // Top dressing 1 is 3 weeks after planting (21 days)
    const td1 = mahaPlan.fertilizer.schedule.find(f => /top dressing 1/i.test(f.label));
    if (td1) {
      expect(td1.applicationDate).toBe('2026-11-10');
    }

    // Yala planting on May 05
    const yalaPlan = buildJourneyPlan({
      calendarData: redOnionData,
      season: 'yala',
      plantingDate: '2026-05-05',
      acreage: 1.0
    });
    expect(yalaPlan.fertilizer.schedule[0].applicationDate).toBe('2026-05-05');
    const yalaTd1 = yalaPlan.fertilizer.schedule.find(f => /top dressing 1/i.test(f.label));
    if (yalaTd1) {
      expect(yalaTd1.applicationDate).toBe('2026-05-26');
    }
  });

  it('accurately scales fertilizer quantities when acreage changes from 1.0 to 2.5 acres', () => {
    const plan1Ac = buildJourneyPlan({
      calendarData: redOnionData,
      acreage: 1.0,
      plantingDate: '2026-10-15'
    });
    const plan2_5Ac = buildJourneyPlan({
      calendarData: redOnionData,
      acreage: 2.5,
      plantingDate: '2026-10-15'
    });

    const urea1 = plan1Ac.fertilizer.shoppingList.urea_kg;
    const urea2_5 = plan2_5Ac.fertilizer.shoppingList.urea_kg;
    expect(urea2_5).toBeCloseTo(urea1 * 2.5, 0);

    const tsp1 = plan1Ac.fertilizer.shoppingList.tsp_kg;
    const tsp2_5 = plan2_5Ac.fertilizer.shoppingList.tsp_kg;
    expect(tsp2_5).toBeCloseTo(tsp1 * 2.5, 0);
  });

  it('accurately calculates seed requirements scaled by acreage for true seed vs seed bulbs', () => {
    const plan1Ac = buildJourneyPlan({
      calendarData: redOnionData,
      acreage: 1.0,
      plantingDate: '2026-10-15'
    });
    const plan3Ac = buildJourneyPlan({
      calendarData: redOnionData,
      acreage: 3.0,
      plantingDate: '2026-10-15'
    });

    expect(plan1Ac.seedRequirement.length).toBeGreaterThan(0);
    const bulb1 = plan1Ac.seedRequirement.find(sr => /bulb/i.test(sr.type));
    const bulb3 = plan3Ac.seedRequirement.find(sr => /bulb/i.test(sr.type));
    if (bulb1 && bulb3) {
      expect(bulb3.scaledRequirementKg).toBeCloseTo(bulb1.scaledRequirementKg * 3, 1);
    }
  });
});
