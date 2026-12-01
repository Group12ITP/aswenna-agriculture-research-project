/**
 * mern/frontend/src/utils/scenarios.js
 * Pure helper functions for scenario snapshots, ranking, and storage (no React dependencies).
 */

export const MAX_SCENARIOS = 4;
export const STORAGE_KEY = 'so2_scenarios';

/**
 * Builds a clean scenario snapshot dictionary without images or personal data.
 */
export function buildSnapshot(name, notes, params = {}, quantities = {}, simulationData = {}) {
  const trimmedName = (name || '').trim().slice(0, 40);
  const trimmedNotes = (notes || '').trim().slice(0, 200);

  const applied = simulationData?.applied_quantities || {};
  const pricing = simulationData?.pricing || {};

  // Extract quantities (explicit overrides take precedence over applied defaults)
  const seed = quantities?.seed !== undefined ? quantities.seed : (applied?.seed_kg?.value ?? null);
  const urea = quantities?.urea !== undefined ? quantities.urea : (applied?.urea_kg?.value ?? null);
  const tsp = quantities?.tsp !== undefined ? quantities.tsp : (applied?.tsp_kg?.value ?? null);
  const mop = quantities?.mop !== undefined ? quantities.mop : (applied?.mop_kg?.value ?? null);
  const labour = quantities?.labour !== undefined ? quantities.labour : (applied?.labour_days?.value ?? null);
  const wage = quantities?.wage !== undefined ? quantities.wage : (applied?.wage_rate?.value ?? null);

  // Range extraction with graceful fallback for missing ranges
  let range = null;
  const rawRange = pricing?.expenditure_range_rs || simulationData?.range || null;
  if (rawRange && (rawRange.low != null || rawRange.high != null)) {
    range = {
      low: rawRange.low != null ? Number(rawRange.low) : null,
      high: rawRange.high != null ? Number(rawRange.high) : null,
    };
  }

  const isPlaceholder = Boolean(
    simulationData?.is_placeholder_prices ??
    pricing?.illustrative ??
    simulationData?.supplier?.illustrative ??
    false
  );

  return {
    id: `scn_${Date.now()}_${Math.random().toString(36).substr(2, 6)}`,
    name: trimmedName,
    notes: trimmedNotes,
    crop: params.crop || 'Paddy',
    district: params.district || 'Anuradhapura',
    season: params.season || 'Maha',
    year: params.year != null ? Number(params.year) : 2026,
    irrigation: params.irrigation || 'Irrigated',
    area_acres: params.area_acres != null ? Number(params.area_acres) : 1.0,
    seed: seed != null ? Number(seed) : null,
    urea: urea != null ? Number(urea) : null,
    tsp: tsp != null ? Number(tsp) : null,
    mop: mop != null ? Number(mop) : null,
    labour: labour != null ? Number(labour) : null,
    working_days: params.working_days != null ? Number(params.working_days) : null,
    workers_needed: pricing?.labour?.workers_needed ?? (labour != null && params.working_days > 0 ? Math.ceil(labour / params.working_days) : null),
    model: params.model || 'tree',
    supplier: params.supplier || 'default',
    wage: wage != null ? Number(wage) : null,
    seed_cost_rs: pricing?.items?.seed?.cost_rs != null ? Number(pricing.items.seed.cost_rs) : null,
    labour_cost_rs: pricing?.labour?.cost_rs != null ? Number(pricing.labour.cost_rs) : null,
    total_rs: pricing?.inputs_expenditure_total_rs != null ? Number(pricing.inputs_expenditure_total_rs) : 0,
    range,
    bulk_discount_saving_rs: pricing?.bulk_discount_saving_rs != null ? Number(pricing.bulk_discount_saving_rs) : 0,
    is_placeholder_prices: isPlaceholder,
    saved_at: new Date().toISOString(),
  };
}

/** Labour-days are work volume; workers are the integer crew size. */
export function scenarioWorkers(scenario) {
  if (scenario?.workers_needed != null) return Number(scenario.workers_needed);
  if (scenario?.labour != null && scenario.working_days > 0) return Math.ceil(scenario.labour / scenario.working_days);
  return null;
}

/**
 * Returns comparable composite key: crop|district|season|year|irrigation|area_acres
 */
export function comparableKey(s) {
  if (!s) return '';
  return `${s.crop}|${s.district}|${s.season}|${s.year}|${s.irrigation}|${s.area_acres}`;
}

/**
 * Computes difference in rupees and percent between a scenario and a baseline.
 */
export function differenceVsBaseline(s, baseline) {
  if (!s || !baseline) {
    return { rs: 0, pct: 0 };
  }
  const sTot = Number(s.total_rs || 0);
  const baseTot = Number(baseline.total_rs || 0);
  const rs = sTot - baseTot;
  const pct = baseTot > 0 ? (rs / baseTot) * 100 : 0;
  return {
    rs: Math.round(rs),
    pct: Number(pct.toFixed(1)),
  };
}

/**
 * Identifies reasons why a scenario is not comparable to the baseline.
 */
export function getNonComparableReason(s, baseline) {
  if (!s || !baseline) return 'different profile';
  const diffs = [];
  if (s.crop !== baseline.crop) diffs.push('crop');
  if (s.district !== baseline.district) diffs.push('district');
  if (s.season !== baseline.season) diffs.push('season');
  if (Number(s.year) !== Number(baseline.year)) diffs.push('year');
  if (s.irrigation !== baseline.irrigation) diffs.push('irrigation');
  if (Number(s.area_acres) !== Number(baseline.area_acres)) diffs.push('area');

  return diffs.length > 0 ? `different ${diffs.join('/')}` : 'different profile';
}

/**
 * Groups scenarios by the comparableKey of the first saved scenario (baseline).
 * Those with matching keys are "comparable" and sorted by total_rs ascending.
 * Non-matching scenarios are returned in nonComparable with their reason string.
 */
export function rankScenarios(list) {
  if (!Array.isArray(list) || list.length === 0) {
    return {
      baseline: null,
      comparable: [],
      nonComparable: [],
      cheapestComparable: null,
      maxSavingVsBaseline: 0,
    };
  }

  const baseline = list[0];
  const baseKey = comparableKey(baseline);

  const comparableRaw = [];
  const nonComparable = [];

  for (const s of list) {
    if (comparableKey(s) === baseKey) {
      comparableRaw.push(s);
    } else {
      nonComparable.push({
        ...s,
        reason: getNonComparableReason(s, baseline),
      });
    }
  }

  // Sort comparable scenarios by total_rs ascending
  const comparable = comparableRaw
    .map((s) => ({
      ...s,
      diffVsBaseline: differenceVsBaseline(s, baseline),
    }))
    .sort((a, b) => a.total_rs - b.total_rs);

  const cheapestComparable = comparable.length > 0 ? comparable[0] : null;
  const maxSavingVsBaseline = cheapestComparable && baseline
    ? Math.max(0, baseline.total_rs - cheapestComparable.total_rs)
    : 0;

  return {
    baseline,
    comparable,
    nonComparable,
    cheapestComparable,
    maxSavingVsBaseline,
  };
}

/**
 * Appends a scenario respecting the maximum cap of 4.
 */
export function addScenarioWithCap(list, newScenario, cap = MAX_SCENARIOS) {
  const current = Array.isArray(list) ? list : [];
  if (current.length >= cap) {
    throw new Error(`Scenario limit reached (max ${cap}). Please delete an existing scenario first.`);
  }
  return [...current, newScenario];
}

/**
 * LocalStorage wrapper with try/catch.
 * Returns { list, isStorageAvailable }
 */
export function loadStoredScenarios() {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) {
          return { list: parsed.slice(0, MAX_SCENARIOS), isStorageAvailable: true };
        }
      }
      return { list: [], isStorageAvailable: true };
    }
  } catch (err) {
    console.warn('LocalStorage unavailable for scenarios load:', err);
  }
  return { list: [], isStorageAvailable: false };
}

export function saveStoredScenarios(list) {
  try {
    if (typeof window !== 'undefined' && window.localStorage) {
      const trimmed = Array.isArray(list) ? list.slice(0, MAX_SCENARIOS) : [];
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(trimmed));
      return true;
    }
  } catch (err) {
    console.warn('LocalStorage unavailable for scenarios save:', err);
  }
  return false;
}

/**
 * Builds exportable JSON payload with illustrative disclaimer when applicable.
 */
export function buildExportPayload(scenarios = []) {
  const hasPlaceholders = scenarios.some((s) => s.is_placeholder_prices);
  const payload = {
    exported_at: new Date().toISOString(),
    count: scenarios.length,
    scenarios,
  };

  if (hasPlaceholders) {
    payload.disclaimer =
      'Prices are 2024-25 survey medians. No volume discounts are modelled.';
  }

  return payload;
}
