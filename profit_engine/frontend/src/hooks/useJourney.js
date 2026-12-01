import { attachSavedPlan } from '../services/savedPlans';
import { create } from 'zustand';
import { resolveZone } from '../services/zoneResolver.js';
import { getCalendar, getCalendarByAppCrop } from '../services/calendarLoader.js';
import { buildJourneyPlan } from '../services/journeyPlanner.js';

export const JOURNEY_STAGES = [
  { id: 1, key: 'choose', title: 'Choose Crop', shortTitle: 'Choose' },
  { id: 2, key: 'locate', title: 'Locate & Zone', shortTitle: 'Locate' },
  { id: 3, key: 'plan_season', title: 'Plan Season', shortTitle: 'Season' },
  { id: 4, key: 'prepare_land', title: 'Prepare Land', shortTitle: 'Prepare' },
  { id: 5, key: 'plant', title: 'Planting & Seeds', shortTitle: 'Plant' },
  { id: 6, key: 'feed', title: 'Feed Crop', shortTitle: 'Feed' },
  { id: 7, key: 'water_weather', title: 'Water & Weather', shortTitle: 'Water' },
  { id: 8, key: 'protect', title: 'Protect Crop', shortTitle: 'Protect' },
  { id: 9, key: 'harvest', title: 'Harvest Window', shortTitle: 'Harvest' },
  { id: 10, key: 'sell_profit', title: 'Sell & Profit', shortTitle: 'Sell' },
  { id: 11, key: 'summary', title: 'Season Roadmap', shortTitle: 'Summary' }
];

export const useJourneyStore = create((set, get) => ({
  // Journey inputs and progress are restored locally; derived plans are rebuilt.
  currentStage: 1,
  completedStages: [],
  selectedCrop: 'Red Onion',
  selectedDistrict: 'Jaffna',
  selectedZone: 'dry',
  selectedIrrigation: 'irrigated',
  selectedScenario: 'main',
  selectedSeason: 'maha',
  plantingDate: new Date().toISOString().split('T')[0],
  daysSincePlanting: 0,
  acreage: 1.0,
  selectedVarietyId: null,
  fertilizerType: 'urea',

  // Resolved Calendar & Candidates
  resolutionStatus: 'ok',
  resolutionCandidates: [],
  calendarData: null,
  journeyPlan: null,

  // Setters
  setStage: (stageNum) => {
    const validStage = Math.max(1, Math.min(11, stageNum));
    set(state => ({
      currentStage: validStage,
      completedStages: Array.from(new Set([...state.completedStages, validStage - 1])).filter(s => s >= 1)
    }));
  },

  nextStage: () => {
    const current = get().currentStage;
    if (current < 11) {
      get().setStage(current + 1);
    }
  },

  prevStage: () => {
    const current = get().currentStage;
    if (current > 1) {
      set({ currentStage: current - 1 });
    }
  },

  setCrop: (crop) => {
    const currentDistrict = get().selectedDistrict;
    const testRes = resolveZone(crop, currentDistrict, get().selectedIrrigation);
    let nextDistrict = currentDistrict;
    const defaults = {
      'Paddy': 'Anuradhapura',
      'Potato': 'Nuwara Eliya',
      'Red Onion': 'Jaffna',
      'Big Onion': 'Matale',
      'Green Chilli': 'Puttalam',
      'Maize': 'Anuradhapura',
      'Groundnut': 'Monaragala',
      'Soybean': 'Anuradhapura',
      'Gingelly': 'Hambantota',
      'Cowpea': 'Ampara',
      'Green Gram': 'Hambantota',
      'Black Gram': 'Vavuniya',
      'Kurakkan': 'Anuradhapura'
    };

    if (testRes.status === 'no_calendar_for_district' || testRes.status === 'no_calendar_for_crop' || !currentDistrict) {
      nextDistrict = defaults[crop] || 'Anuradhapura';
    } else if (crop === 'Paddy' && currentDistrict === 'Jaffna') {
      nextDistrict = 'Anuradhapura';
    }

    set({ selectedCrop: crop, selectedDistrict: nextDistrict });
    get().recalculateZoneAndPlan();
  },

  setDistrict: (district) => {
    set({ selectedDistrict: district });
    get().recalculateZoneAndPlan();
  },

  setZone: (zone) => {
    set({ selectedZone: zone });
    get().recalculateZoneAndPlan();
  },

  setIrrigation: (irrigation) => {
    set({ selectedIrrigation: irrigation });
    get().recalculateZoneAndPlan();
  },

  setScenario: (scenario) => {
    set({ selectedScenario: scenario });
    get().recalculatePlan();
  },

  setSeason: (season) => {
    set({ selectedSeason: season });
    get().recalculatePlan();
  },

  setPlantingDate: (dateStr) => {
    set({ plantingDate: dateStr });
    get().recalculatePlan();
  },

  setDaysSincePlanting: (days) => {
    set({ daysSincePlanting: Math.max(0, Math.round(days)) });
  },

  setAcreage: (acreage) => {
    const validAc = Math.max(0.1, Number(acreage) || 1.0);
    set({ acreage: validAc });
    get().recalculatePlan();
  },

  setVarietyId: (varietyId) => {
    set({ selectedVarietyId: varietyId });
    get().recalculatePlan();
  },

  setFertilizerType: (type) => {
    set({ fertilizerType: type });
    get().recalculatePlan();
  },

  /**
   * "Where am I today?" function:
   * Given today's date and the planting date, calculates days elapsed
   * and maps the farmer to the matching journey stage!
   */
  whereAmIToday: (todayInput = new Date(), customPlantingDate = null) => {
    const state = get();
    const pDateStr = customPlantingDate || state.plantingDate;
    const plantDate = new Date(pDateStr);
    const today = new Date(todayInput);

    if (isNaN(plantDate.getTime()) || isNaN(today.getTime())) {
      return { stage: state.currentStage, daysSincePlanting: state.daysSincePlanting };
    }

    const diffMs = today.getTime() - plantDate.getTime();
    const daysElapsed = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    set({
      plantingDate: pDateStr,
      daysSincePlanting: Math.max(0, daysElapsed)
    });

    let targetStage = 5; // Day 0 = Planting
    if (daysElapsed < 0) {
      // Not yet planted: land prep or planning
      targetStage = daysElapsed < -14 ? 3 : 4;
    } else if (daysElapsed <= 10) {
      targetStage = 5; // Planted / germination
    } else if (daysElapsed <= 45) {
      targetStage = 6; // Vegetative / feeding
    } else if (daysElapsed <= 75) {
      targetStage = 7; // Water / flowering
    } else if (daysElapsed <= 90) {
      targetStage = 8; // Protection / bulbing
    } else if (daysElapsed <= 110) {
      targetStage = 9; // Harvest
    } else {
      targetStage = 10; // Sell & profit
    }

    get().setStage(targetStage);
    return { stage: targetStage, daysSincePlanting: Math.max(0, daysElapsed) };
  },

  /**
   * Re-evaluates district, zone, and resolves candidate calendars
   */
  recalculateZoneAndPlan: () => {
    const state = get();
    const resolution = resolveZone(state.selectedCrop, state.selectedDistrict, state.selectedIrrigation);

    if (resolution.status === 'ok') {
      const candidate = resolution.candidate;
      const calData = candidate.calendarData;
      set({
        resolutionStatus: 'ok',
        resolutionCandidates: resolution.candidates,
        calendarData: calData,
        selectedZone: candidate.primaryZone || state.selectedZone
      });
      get().recalculatePlan(calData);
    } else if (resolution.status === 'ambiguous') {
      // Keep candidates so UI asks the farmer "Which zone is your field in?"
      set({
        resolutionStatus: 'ambiguous',
        resolutionCandidates: resolution.candidates,
        calendarData: resolution.candidates[0]?.calendarData || null
      });
      get().recalculatePlan(resolution.candidates[0]?.calendarData);
    } else {
      set({
        resolutionStatus: resolution.status,
        resolutionCandidates: [],
        calendarData: null,
        journeyPlan: null
      });
    }
  },

  /**
   * Generates or refreshes the JourneyPlan
   */
  recalculatePlan: (providedCalData = null) => {
    const state = get();
    const calData = providedCalData || state.calendarData;
    if (!calData) {
      set({ journeyPlan: null });
      return;
    }

    const plan = buildJourneyPlan({
      calendarData: calData,
      scenarioKey: state.selectedScenario,
      season: state.selectedSeason,
      plantingDate: state.plantingDate,
      acreage: state.acreage,
      varietyId: state.selectedVarietyId,
      fertilizerType: state.fertilizerType
    });

    set({ journeyPlan: plan });
  }
}));

/**
 * React hook wrapper
 */
export function useJourney() {
  const store = useJourneyStore();
  return store;
}

attachSavedPlan(useJourneyStore, 'journey');

if (typeof window !== 'undefined') {
  window.__journeyStore = useJourneyStore;
}

// Immediate initial resolution for default state (Red Onion, Jaffna)
try {
  useJourneyStore.getState().recalculateZoneAndPlan();
} catch (e) {
  // Deferred if modules are still mounting
}

