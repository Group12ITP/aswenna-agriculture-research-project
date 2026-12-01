import assert from 'node:assert/strict';
import {
  buildSnapshot,
  comparableKey,
  differenceVsBaseline,
  rankScenarios,
  addScenarioWithCap,
  MAX_SCENARIOS,
} from '../mern/frontend/src/utils/scenarios.js';

console.log('Running scenarios test suite...');

// Common profile base
const baseParams = {
  crop: 'Paddy',
  district: 'Anuradhapura',
  season: 'Maha',
  year: 2025,
  irrigation: 'Irrigated',
  area_acres: 2.0,
};

// 1. Missing range handled gracefully
const snapMissingRange = buildSnapshot(
  'Plan Missing Range',
  'Testing missing range object',
  baseParams,
  { seed: 100, urea: 150 },
  {
    pricing: {
      inputs_expenditure_total_rs: 180000,
      bulk_discount_saving_rs: 2500,
      // expenditure_range_rs intentionally omitted/null
    },
    applied_quantities: {
      seed_kg: { value: 100 },
      urea_kg: { value: 150 },
    },
  }
);
assert.equal(snapMissingRange.range, null, 'missing range should be null');
assert.equal(snapMissingRange.total_rs, 180000, 'total_rs should be set even without range');
console.log('✓ Assert passed: missing range handled');

// Create scenario 1 (baseline)
const simData1 = {
  pricing: {
    inputs_expenditure_total_rs: 200000,
    bulk_discount_saving_rs: 3000,
    expenditure_range_rs: { low: 150000, high: 250000 },
    items: { seed: { cost_rs: 20000 } },
    labour: { cost_rs: 110000 },
  },
  applied_quantities: {
    seed_kg: { value: 100 },
    urea_kg: { value: 160 },
    tsp_kg: { value: 50 },
    mop_kg: { value: 35 },
    labour_days: { value: 33 },
    wage_rate: { value: 3300 },
  },
};
const s1 = buildSnapshot('Plan 1 (Baseline)', 'Standard application', baseParams, {}, simData1);

// Create scenario 2 (comparable, lower cost)
const simData2 = {
  pricing: {
    inputs_expenditure_total_rs: 185000,
    bulk_discount_saving_rs: 4000,
    expenditure_range_rs: { low: 140000, high: 230000 },
    items: { seed: { cost_rs: 19000 } },
    labour: { cost_rs: 100000 },
  },
  applied_quantities: {
    seed_kg: { value: 95 },
    urea_kg: { value: 140 },
    tsp_kg: { value: 45 },
    mop_kg: { value: 30 },
    labour_days: { value: 30 },
    wage_rate: { value: 3300 },
  },
};
const s2 = buildSnapshot('Plan 2 (Efficient)', 'Optimized fertilizer', baseParams, { seed: 95, urea: 140 }, simData2);

// Create scenario 3 (different area -> non-comparable)
const diffAreaParams = { ...baseParams, area_acres: 5.0 };
const simData3 = {
  pricing: {
    inputs_expenditure_total_rs: 480000,
    bulk_discount_saving_rs: 9000,
    expenditure_range_rs: { low: 390000, high: 570000 },
    items: { seed: { cost_rs: 50000 } },
    labour: { cost_rs: 275000 },
  },
  applied_quantities: {
    seed_kg: { value: 250 },
    urea_kg: { value: 400 },
  },
};
const s3 = buildSnapshot('Plan 3 (Large Field)', '5 acres', diffAreaParams, {}, simData3);

// 2. Baseline difference is 0 for the first scenario
const diff1 = differenceVsBaseline(s1, s1);
assert.equal(diff1.rs, 0, 'baseline difference in rs must be 0 for the first scenario');
assert.equal(diff1.pct, 0, 'baseline difference in pct must be 0 for the first scenario');
console.log('✓ Assert passed: baseline difference is 0 for the first scenario');

// 3. Second scenario difference equals the total difference
const diff2 = differenceVsBaseline(s2, s1);
const expectedDiffRs = s2.total_rs - s1.total_rs; // 185000 - 200000 = -15000
assert.equal(diff2.rs, expectedDiffRs, 'second scenario difference must equal total_rs difference');
assert.equal(diff2.rs, -15000, 'difference should be exactly -15000 Rs');
console.log('✓ Assert passed: second scenario difference equals the total difference (-15000 Rs)');

// 4. Scenario with different area is returned as non-comparable and never ranked
const ranked = rankScenarios([s1, s2, s3]);
assert.equal(ranked.comparable.length, 2, 'only s1 and s2 should be comparable');
assert.equal(ranked.nonComparable.length, 1, 's3 should be in nonComparable');
assert.equal(ranked.nonComparable[0].id, s3.id, 's3 must be the non-comparable scenario');
assert.ok(
  ranked.nonComparable[0].reason.includes('area'),
  `reason must mention area (got: "${ranked.nonComparable[0].reason}")`
);
// Ensure s3 is never ranked in comparable
const foundInComparable = ranked.comparable.some((c) => c.id === s3.id);
assert.equal(foundInComparable, false, 's3 with different area must never be ranked in comparable list');
// Comparable list should be sorted by total_rs ascending (s2 @ 185000 before s1 @ 200000)
assert.equal(ranked.comparable[0].id, s2.id, 'cheaper scenario s2 must be ranked first');
assert.equal(ranked.comparable[1].id, s1.id, 'baseline scenario s1 must be ranked second');
console.log('✓ Assert passed: a scenario with a different area is returned as non-comparable and never ranked');

// 5. Cap at 4
let list = [];
list = addScenarioWithCap(list, s1);
list = addScenarioWithCap(list, s2);
list = addScenarioWithCap(list, s3);
const s4 = buildSnapshot('Plan 4', 'Fourth plan', baseParams, {}, simData2);
list = addScenarioWithCap(list, s4);
assert.equal(list.length, MAX_SCENARIOS, `list length should be exactly cap ${MAX_SCENARIOS}`);

const s5 = buildSnapshot('Plan 5', 'Fifth plan exceeding cap', baseParams, {}, simData2);
assert.throws(
  () => {
    addScenarioWithCap(list, s5);
  },
  /limit reached/i,
  'adding beyond cap of 4 must throw an error'
);
console.log('✓ Assert passed: cap at 4 enforced');

console.log('\nAll 5 scenario tests passed successfully!');
