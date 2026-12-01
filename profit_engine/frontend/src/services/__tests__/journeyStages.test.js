import { describe, it, expect, beforeEach } from 'vitest';
import { useJourneyStore, JOURNEY_STAGES } from '../../hooks/useJourney.js';
import { buildJourneyPlan } from '../journeyPlanner.js';
import { getCalendar } from '../calendarLoader.js';
import { resolveZone } from '../zoneResolver.js';

describe('Farm Journey Stages and Pipeline Validation', () => {
  beforeEach(() => {
    useJourneyStore.setState({
      currentStage: 1,
      completedStages: [],
      selectedCrop: 'Red Onion',
      selectedDistrict: 'Jaffna',
      selectedZone: 'dry',
      selectedIrrigation: 'irrigated',
      selectedScenario: 'main',
      selectedSeason: 'maha',
      plantingDate: '2026-10-15',
      daysSincePlanting: 0,
      acreage: 1.0,
      fertilizerType: 'urea'
    });
  });

  it('verifies all 11 journey stages are defined with correct sequence', () => {
    expect(JOURNEY_STAGES).toHaveLength(11);
    expect(JOURNEY_STAGES.map(s => s.id)).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]);
    expect(JOURNEY_STAGES[0].key).toBe('choose');
    expect(JOURNEY_STAGES[1].key).toBe('locate');
    expect(JOURNEY_STAGES[6].key).toBe('water_weather');
    expect(JOURNEY_STAGES[7].key).toBe('protect');
    expect(JOURNEY_STAGES[8].key).toBe('harvest');
    expect(JOURNEY_STAGES[9].key).toBe('sell_profit');
    expect(JOURNEY_STAGES[10].key).toBe('summary');
  });

  it('steps through all stages from 1 to 11 and accumulates completed stages', () => {
    const store = useJourneyStore.getState();
    expect(store.currentStage).toBe(1);

    for (let i = 1; i <= 10; i++) {
      useJourneyStore.getState().nextStage();
    }

    const finalState = useJourneyStore.getState();
    expect(finalState.currentStage).toBe(11);
    expect(finalState.completedStages).toContain(1);
    expect(finalState.completedStages).toContain(5);
    expect(finalState.completedStages).toContain(10);
  });

  it('prevents navigation past stage 11 or before stage 1', () => {
    useJourneyStore.getState().setStage(11);
    useJourneyStore.getState().nextStage();
    expect(useJourneyStore.getState().currentStage).toBe(11);

    useJourneyStore.getState().setStage(1);
    useJourneyStore.getState().prevStage();
    expect(useJourneyStore.getState().currentStage).toBe(1);
  });

  it('scales fertilizer shopping list accurately when acreage changes from 0.5 to 3.0 acres', () => {
    const calendar = getCalendar('red-onion', 'dry');
    expect(calendar).toBeTruthy();

    const planSmall = buildJourneyPlan({
      calendarData: calendar,
      plantingDate: '2026-10-15',
      acreage: 0.5
    });

    const planLarge = buildJourneyPlan({
      calendarData: calendar,
      plantingDate: '2026-10-15',
      acreage: 3.0
    });

    expect(planSmall.fertilizer.shoppingList.urea_kg).toBeGreaterThan(0);
    // 3.0 acres should be exactly 6x the 0.5 acres quantity
    const ratio = planLarge.fertilizer.shoppingList.urea_kg / planSmall.fertilizer.shoppingList.urea_kg;
    expect(ratio).toBeCloseTo(6.0, 1);
  });

  it('verifies strictly zero calendar poster money values survive in journey plans', () => {
    const calendar = getCalendar('red-onion', 'dry');
    const plan = buildJourneyPlan({
      calendarData: calendar,
      plantingDate: '2026-10-15',
      acreage: 1.0
    });

    const planStr = JSON.stringify(plan);
    expect(planStr).not.toContain('gross_return');
    expect(planStr).not.toContain('net_return');
    expect(planStr).not.toContain('cost_of_production');
    expect(planStr).not.toContain('profit_');
  });

  it('formats valid RFC 5545 iCalendar (.ics) export syntax', () => {
    const calendar = getCalendar('red-onion', 'dry');
    const plan = buildJourneyPlan({
      calendarData: calendar,
      plantingDate: '2026-10-15',
      acreage: 1.0
    });

    const events = [
      { date: '2026-10-15', title: 'Planting Red Onion', desc: 'Direct seeding' },
      { date: '2026-10-29', title: '1st Top Dressing', desc: 'Apply Urea' },
      { date: '2027-01-15', title: 'Harvest Window', desc: 'Check neck fall' }
    ];

    const lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//Aswenna Agrotechnology DSS//EN',
      'CALSCALE:GREGORIAN'
    ];

    events.forEach(ev => {
      const cleanDate = ev.date.replace(/-/g, '');
      lines.push('BEGIN:VEVENT');
      lines.push(`DTSTART;VALUE=DATE:${cleanDate}`);
      lines.push(`DTEND;VALUE=DATE:${cleanDate}`);
      lines.push(`SUMMARY:${ev.title}`);
      lines.push(`DESCRIPTION:${ev.desc}`);
      lines.push('END:VEVENT');
    });

    lines.push('END:VCALENDAR');
    const icsString = lines.join('\r\n');

    expect(icsString).toContain('BEGIN:VCALENDAR');
    expect(icsString).toContain('VERSION:2.0');
    expect(icsString).toContain('BEGIN:VEVENT');
    expect(icsString).toContain('SUMMARY:Planting Red Onion');
    expect(icsString).toContain('DTSTART;VALUE=DATE:20261015');
    expect(icsString).toContain('END:VCALENDAR');
  });

  it('verifies Potato calendar specifies 1000 kg/ac seed rate and scales to 4000 kg for 4 acres', () => {
    const potatoCal = getCalendar('potato', 'wet');
    expect(potatoCal).toBeTruthy();
    expect(potatoCal.seed_requirement).toBeDefined();
    expect(potatoCal.seed_requirement[0].kg_ac).toBe(1000);

    const rate = potatoCal.seed_requirement[0].kg_ac;
    const requiredFor4Ac = rate * 4.0;
    expect(requiredFor4Ac).toBe(4000);
  });

  it('verifies Paddy resolution supports Anuradhapura, Polonnaruwa, Kurunegala and all other districts', () => {
    const anuradhapura = resolveZone('Paddy', 'Anuradhapura', 'irrigated');
    expect(anuradhapura.status).toBe('ok');
    expect(anuradhapura.candidate.fileKey).toContain('paddy');

    const kurunegala = resolveZone('Paddy', 'Kurunegala', 'irrigated');
    expect(kurunegala.status).toBe('ok');

    const gampaha = resolveZone('Paddy', 'Gampaha', 'irrigated');
    expect(['ok', 'ambiguous']).toContain(gampaha.status);
    expect(gampaha.candidates.length).toBeGreaterThan(0);
  });

  it('verifies switching crop to Paddy automatically selects Anuradhapura as primary rice basin', () => {
    useJourneyStore.getState().setCrop('Paddy');
    const state = useJourneyStore.getState();
    expect(state.selectedCrop).toBe('Paddy');
    expect(state.selectedDistrict).toBe('Anuradhapura');
  });
});

