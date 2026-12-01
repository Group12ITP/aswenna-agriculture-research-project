import { parseTimingText } from './timingParser.js';

/**
 * Utility: Adds N days to a date string or Date object.
 * Returns ISO Date string YYYY-MM-DD.
 */
export function addDays(dateInput, days) {
  const d = new Date(dateInput);
  if (isNaN(d.getTime())) return null;
  d.setDate(d.getDate() + Number(days));
  return d.toISOString().split('T')[0];
}

/**
 * Utility: Converts { month, week } to an approximate Date in a given year.
 * week 1: 4th, week 2: 11th, week 3: 18th, week 4: 25th
 */
export function weekToDate(year, month, week) {
  const day = Math.min(28, (week - 1) * 7 + 4);
  const mStr = String(month).padStart(2, '0');
  const dStr = String(day).padStart(2, '0');
  return `${year}-${mStr}-${dStr}`;
}

/**
 * Builds a comprehensive farmer JourneyPlan.
 *
 * @param {object} params
 * @param {object} params.calendarData Sanitized calendar object
 * @param {string} params.scenarioKey 'main' | 'true_seed' | 'third_season' | 'off_season'
 * @param {string} params.season 'maha' | 'yala' | 'third_season'
 * @param {string|Date} params.plantingDate ISO string YYYY-MM-DD or Date
 * @param {number} params.acreage Farm size in acres (default 1.0)
 * @param {string|null} params.varietyId ID of selected variety
 * @param {string} params.fertilizerType 'urea' | 'ammonium_sulphate'
 * @returns {object} JourneyPlan
 */
export function buildJourneyPlan({
  calendarData,
  scenarioKey = 'main',
  season = 'maha',
  plantingDate = new Date().toISOString().split('T')[0],
  acreage = 1.0,
  varietyId = null,
  fertilizerType = 'urea'
}) {
  if (!calendarData || !calendarData.scenarios) {
    return {
      isValid: false,
      error: 'Missing calendar or scenario data'
    };
  }

  const normSeason = season.toLowerCase();
  const plantDateObj = new Date(plantingDate);
  const plantingYear = isNaN(plantDateObj.getTime()) ? new Date().getFullYear() : plantDateObj.getFullYear();

  // 1. Resolve Scenario
  const scenarios = calendarData.scenarios || [];
  const scenario = scenarios.find(s => s.scenario === scenarioKey) || scenarios[0] || {};

  // 2. Resolve Variety
  const varieties = scenario.varieties || [];
  let variety = null;
  if (varietyId) {
    variety = varieties.find(v => v.id === varietyId);
  }
  if (!variety && varieties.length > 0) {
    variety = varieties[0];
  }

  // 3. Harvest Calculation
  let harvestPlan = null;
  let durationDaysMin = null;
  let durationDaysMax = null;

  if (variety && variety.duration_days) {
    if (typeof variety.duration_days === 'number') {
      durationDaysMin = variety.duration_days;
      durationDaysMax = variety.duration_days;
    } else if (typeof variety.duration_days === 'object') {
      durationDaysMin = variety.duration_days.min || variety.duration_days.max || null;
      durationDaysMax = variety.duration_days.max || variety.duration_days.min || null;
    }
  }

  if (durationDaysMin !== null) {
    harvestPlan = {
      isTypicalWindow: false,
      approximate: false,
      durationDays: durationDaysMin === durationDaysMax ? durationDaysMin : `${durationDaysMin}-${durationDaysMax}`,
      expectedStartDate: addDays(plantingDate, durationDaysMin),
      expectedEndDate: addDays(plantingDate, durationDaysMax),
      label: `Harvest at ${durationDaysMin === durationDaysMax ? durationDaysMin : `${durationDaysMin}-${durationDaysMax}`} days`
    };
  } else {
    // Variety has no duration (e.g. Red Onion). Find typical harvest window from operations
    const harvestOp = (scenario.operations || []).find(op => op.key === 'harvesting' || /harvest/i.test(op.label));
    let typicalStart = null;
    let typicalEnd = null;

    if (harvestOp && harvestOp.details) {
      const parsed = parseTimingText(harvestOp.details);
      if (Array.isArray(parsed) && parsed.length > 0) {
        const matchSeason = parsed.find(p => p.season === normSeason) || parsed[0];
        if (matchSeason) {
          let hYear = plantingYear;
          if (normSeason === 'maha' && matchSeason.from.month < 6 && new Date(plantingDate).getMonth() >= 8) {
            hYear = plantingYear + 1;
          }
          typicalStart = weekToDate(hYear, matchSeason.from.month, matchSeason.from.week);
          typicalEnd = weekToDate(hYear, matchSeason.to.month, matchSeason.to.week);
        }
      }
    }

    harvestPlan = {
      isTypicalWindow: true,
      approximate: true,
      durationDays: typicalStart ? 'Typical calendar window' : 'Not recorded',
      expectedStartDate: typicalStart,
      expectedEndDate: typicalEnd,
      label: typicalStart ? 'Typical harvest window (DOA calendar)' : 'Harvest timing unavailable in selected calendar'
    };
  }

  // 4. Fertilizer Schedule
  const fertilizerRows = scenario.fertilizer_schedule || [];
  const datedFertilizer = fertilizerRows.map((row, index) => {
    let dayOffset = 0;
    let exact = false;

    if (row.timing_schemes) {
      if (row.timing_schemes.weeks_after_planting !== null && row.timing_schemes.weeks_after_planting !== undefined) {
        dayOffset = row.timing_schemes.weeks_after_planting * 7;
        exact = true;
      } else if (row.timing_schemes.days_after_broadcasting !== null && row.timing_schemes.days_after_broadcasting !== undefined) {
        dayOffset = row.timing_schemes.days_after_broadcasting;
        exact = true;
      } else if (row.timing_schemes.weeks_after_broadcasting !== null && row.timing_schemes.weeks_after_broadcasting !== undefined) {
        dayOffset = row.timing_schemes.weeks_after_broadcasting * 7;
        exact = true;
      }
    } else if (/basal/i.test(row.timing_label || '')) {
      dayOffset = 0;
      exact = true;
    }

    const applicationDate = exact ? addDays(plantingDate, dayOffset) : null;
    const ureaPerAc = row.urea_kg_ac || 0;
    const tspPerAc = row.tsp_kg_ac || 0;
    const mopPerAc = row.mop_kg_ac || 0;

    return {
      id: `fert_${index + 1}`,
      label: row.timing_label || `Application ${index + 1}`,
      dayOffset,
      exact,
      applicationDate,
      ratesPerAcre: {
        urea: ureaPerAc,
        tsp: tspPerAc,
        mop: mopPerAc
      },
      scaledTotal: {
        urea: Math.round(ureaPerAc * acreage * 10) / 10,
        tsp: Math.round(tspPerAc * acreage * 10) / 10,
        mop: Math.round(mopPerAc * acreage * 10) / 10
      },
      notes: row.notes || null,
      confidence: row.confidence || 'medium'
    };
  });

  // Fertilizer Shopping List (quantities only, strictly NO prices)
  const shoppingList = {
    urea_kg: Math.round(datedFertilizer.reduce((sum, item) => sum + item.scaledTotal.urea, 0) * 10) / 10,
    tsp_kg: Math.round(datedFertilizer.reduce((sum, item) => sum + item.scaledTotal.tsp, 0) * 10) / 10,
    mop_kg: Math.round(datedFertilizer.reduce((sum, item) => sum + item.scaledTotal.mop, 0) * 10) / 10
  };

  // 5. Operations Plan
  const operations = (scenario.operations || []).map((op, index) => {
    let approximate = true;
    let targetStartDate = null;
    let targetEndDate = null;
    let parsedWindows = null;

    if (op.details) {
      const parsed = parseTimingText(op.details);
      if (Array.isArray(parsed) && parsed.length > 0) {
        parsedWindows = parsed;
        const matchingWin = parsed.find(w => w.season === normSeason) || parsed[0];
        if (matchingWin) {
          let year = plantingYear;
          if (normSeason === 'maha' && matchingWin.from.month < 6 && new Date(plantingDate).getMonth() >= 8) {
            year = plantingYear + 1;
          }
          targetStartDate = weekToDate(year, matchingWin.from.month, matchingWin.from.week);
          targetEndDate = weekToDate(year, matchingWin.to.month, matchingWin.to.week);
        }
      }
    }

    return {
      key: op.key || `op_${index + 1}`,
      label: op.label,
      details: op.details,
      approximate,
      targetStartDate,
      targetEndDate,
      parsedWindows,
      notes: op.notes || null
    };
  });

  // 6. Weather and Pests Calendar
  const weatherByMonth = calendarData.weather_by_month || [];
  const weatherByWeek = calendarData.weather_by_week || [];
  const pestsDiseases = calendarData.pests_diseases || [];

  // 7. DOA Reference Yield (Labeled strictly as reference)
  let doaReferenceYield = null;
  if (variety && variety.yield_range_kg_ac) {
    doaReferenceYield = {
      type: 'variety_range',
      min: variety.yield_range_kg_ac[0],
      max: variety.yield_range_kg_ac[1],
      label: `${variety.yield_range_kg_ac[0].toLocaleString()} - ${variety.yield_range_kg_ac[1].toLocaleString()} kg/ac (DOA reference yield)`
    };
  } else if (scenario.derived && (scenario.derived.yield_kg_ac || scenario.derived.average_yield_kg_ac)) {
    doaReferenceYield = {
      type: 'poster_reference',
      value: scenario.derived.yield_kg_ac || scenario.derived.average_yield_kg_ac,
      label: `${(scenario.derived.yield_kg_ac || scenario.derived.average_yield_kg_ac).toLocaleString()} kg/ac (DOA reference yield)`
    };
  }

  // 8. Seed Requirement
  const seedReqs = (calendarData.seed_requirement || []).map(sr => {
    const rate = sr.kg_ac ?? sr.rate_kg_ac ?? sr.rate_kg_per_ac;
    return {
      type: sr.type || sr.method || 'seed',
      ratePerAcre: rate ?? null,
      scaledRequirementKg: typeof rate === 'number' ? Math.round(rate * acreage * 10) / 10 : null,
      notes: sr.notes || null
    };
  });

  return {
    isValid: true,
    crop: calendarData.crop,
    appCrop: calendarData.app_crop,
    scenarioKey,
    scenarioLabel: scenario.label,
    cultivationSystem: scenario.cultivation_system,
    season: normSeason,
    plantingDate,
    acreage,
    variety: variety ? { id: variety.id, name: variety.name, ageGroup: variety.age_group || null } : null,
    sourceYear: calendarData.source_year || null,
    sourceFile: calendarData.source_file,
    harvest: harvestPlan,
    fertilizer: {
      schedule: datedFertilizer,
      shoppingList,
      fertilizerType
    },
    operations,
    weather: {
      byMonth: weatherByMonth,
      byWeek: weatherByWeek
    },
    pests: pestsDiseases,
    riskAdvice: calendarData.risk_advice || {},
    doaReferenceYield,
    seedRequirement: seedReqs
  };
}
