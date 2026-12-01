// Store only reviewed input fields; predictions, quotes, coordinates and actions
// must never be restored from browser storage.
const PREFIX = 'aswenna.plan.v1.';
const listeners = new Set();
let status = 'ready';
const report = value => {
  status = value;
  listeners.forEach(listener => listener());
};
export const subscribePlanStorage = listener => { listeners.add(listener); return () => listeners.delete(listener); };
export const getPlanStorageStatus = () => status;

const text = value => typeof value === 'string' && value.length > 0 && value.length <= 120;
const number = (min, max) => value => typeof value === 'number' && Number.isFinite(value) && value >= min && value <= max;
const choice = values => value => values.includes(value);
const yieldInput = value => value === '' || (typeof value === 'string' && value.length < 20 && Number.isFinite(Number(value)) && Number(value) > 0);
const shared = {
  selectedCrop: text, selectedDistrict: text,
  selectedSeason: choice(['Maha', 'Yala']),
  selectedIrrigation: choice(['Irrigated', 'Rainfed', 'Unspecified']),
  acreage: number(0.25, 10), customYield: yieldInput,
};
export const PLAN_FIELDS = {
  cost: { ...shared, currentStep: value => Number.isInteger(value) && value >= 1 && value <= 5 },
  calculator: { ...shared,
    currentStep: value => Number.isInteger(value) && value >= 1 && value <= 7,
    profitMode: choice(['cash', 'economic']), channelMode: choice(['buyer', 'market']),
    selectedVehicleId: text, selectedCentreName: text,
    enableLeafy: value => typeof value === 'boolean', selectedLeafyName: text,
    leafyPerches: number(1, 40), postHarvestLossPct: number(0, 100),
  },
  journey: {
    selectedCrop: text, selectedDistrict: text, selectedZone: text,
    selectedSeason: choice(['maha', 'yala']),
    selectedIrrigation: choice(['irrigated', 'rainfed', 'unspecified']),
    acreage: number(0.1, 10000), selectedScenario: text,
    plantingDate: value => typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
      && !Number.isNaN(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value,
    currentStage: value => Number.isInteger(value) && value >= 1 && value <= 11,
    completedStages: value => Array.isArray(value) && value.length <= 11 && value.every(stage => Number.isInteger(stage) && stage >= 1 && stage <= 11),
    daysSincePlanting: number(0, 10000),
    selectedVarietyId: value => value === null || text(value), fertilizerType: text,
  },
};

export function selectPlanInputs(scope, values) {
  const result = {};
  for (const [key, validate] of Object.entries(PLAN_FIELDS[scope] || {})) {
    if (validate(values?.[key])) result[key] = values[key];
  }
  return result;
}

function browserStorage() {
  return typeof window === 'undefined' ? null : window.localStorage;
}

export function attachSavedPlan(store, scope, storageProvider = browserStorage) {
  let storage;
  try {
    storage = storageProvider();
    if (!storage) return () => {};
    const saved = JSON.parse(storage.getItem(PREFIX + scope) || 'null');
    if (saved?.version === 1) store.setState(selectPlanInputs(scope, saved.inputs));
  } catch {
    report('unavailable');
    // Bad JSON should not disable subsequent writes if storage is accessible.
  }
  let previous = JSON.stringify(selectPlanInputs(scope, store.getState()));
  return store.subscribe(state => {
    const inputs = selectPlanInputs(scope, state);
    const serialized = JSON.stringify(inputs);
    if (serialized === previous) return;
    previous = serialized;
    try {
      if (!storage) throw new Error('Storage unavailable');
      storage.setItem(PREFIX + scope, JSON.stringify({ version: 1, inputs }));
      report('saved');
    } catch {
      report('unavailable');
    }
  });
}

export function clearSavedPlans(storageProvider = browserStorage) {
  try {
    const storage = storageProvider();
    if (!storage) throw new Error('Storage unavailable');
    Object.keys(PLAN_FIELDS).forEach(scope => storage.removeItem(PREFIX + scope));
    report('cleared');
  } catch {
    report('unavailable');
  }
}
