import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkBudget, computeCoverageTier, getCoverageTier } from '../mern/frontend/src/utils/budget.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

console.log('Running budget test suite...');

// Load real Paddy Anuradhapura Maha Irrigated 2 acres 2025 fixture
const fixturePath = path.join(__dirname, 'fixtures', 'simulate_paddy_anuradhapura_2025.json');
const realFixture = JSON.parse(fs.readFileSync(fixturePath, 'utf-8'));

const pointTotal = realFixture.pricing.inputs_expenditure_total_rs; // 176769
const low = realFixture.pricing.expenditure_range_rs.low;           // 129744
const high = realFixture.pricing.expenditure_range_rs.high;         // 223794

assert.equal(pointTotal, 176769, 'Fixture point total should equal 176769');
assert.equal(low, 129744, 'Fixture low should equal 129744');
assert.equal(high, 223794, 'Fixture high should equal 223794');

// 1. Boundaries at exactly low, point, high, and one LKR either side
assert.equal(checkBudget(realFixture, low - 1).total.state, 'does_not_fit', 'low - 1 should be does_not_fit');
assert.equal(checkBudget(realFixture, low).total.state, 'tight', 'low should be tight');
assert.equal(checkBudget(realFixture, low + 1).total.state, 'tight', 'low + 1 should be tight');

assert.equal(checkBudget(realFixture, pointTotal - 1).total.state, 'tight', 'point - 1 should be tight');
assert.equal(checkBudget(realFixture, pointTotal).total.state, 'likely_fits', 'point should be likely_fits');
assert.equal(checkBudget(realFixture, pointTotal + 1).total.state, 'likely_fits', 'point + 1 should be likely_fits');

assert.equal(checkBudget(realFixture, high - 1).total.state, 'likely_fits', 'high - 1 should be likely_fits');
assert.equal(checkBudget(realFixture, high).total.state, 'fits', 'high should be fits');
assert.equal(checkBudget(realFixture, high + 1).total.state, 'fits', 'high + 1 should be fits');
console.log('✓ Assert passed: boundary conditions at low, point, high and +/- 1 LKR');

// 2. Budget 50000: does_not_fit, shortfall 79744 vs low, 126769 vs point, 173794 vs high
const res50k = checkBudget(realFixture, 50000);
assert.equal(res50k.total.state, 'does_not_fit');
assert.equal(res50k.total.shortfall.vs_low, 79744, 'Shortfall vs low at 50000 should be 79744');
assert.equal(res50k.total.shortfall.vs_point, 126769, 'Shortfall vs point at 50000 should be 126769');
assert.equal(res50k.total.shortfall.vs_high, 173794, 'Shortfall vs high at 50000 should be 173794');
console.log('✓ Assert passed: budget 50000 shortfalls match exactly (79744 vs low, 126769 vs point, 173794 vs high)');

// 3. Budget 200000: likely_fits; Budget 230000: fits
assert.equal(checkBudget(realFixture, 200000).total.state, 'likely_fits');
assert.equal(checkBudget(realFixture, 230000).total.state, 'fits');
console.log('✓ Assert passed: budget 200000 is likely_fits and 230000 is fits');

// 4. Category shortfalls sum to point shortfall
const cats50k = res50k.total.category_shortfalls;
const sumCats50k = cats50k.seed + cats50k.urea + cats50k.tsp + cats50k.mop + cats50k.labour;
assert.equal(sumCats50k, 126769, 'Sum of category shortfalls at 50000 must exactly equal total point shortfall');

const res100k = checkBudget(realFixture, 100000);
const cats100k = res100k.total.category_shortfalls;
const sumCats100k = cats100k.seed + cats100k.urea + cats100k.tsp + cats100k.mop + cats100k.labour;
assert.equal(sumCats100k, res100k.total.shortfall.vs_point, 'Category shortfalls must sum to point shortfall at 100000');
console.log('✓ Assert passed: category shortfalls sum exactly to total point shortfall');

// 5. Non-Paddy crop gives supported: false (legacy invocation without metadata)
const maizeFixture = {
  ...realFixture,
  prediction: {
    ...realFixture.prediction,
    request: { crop: 'Maize' },
    model_scope: 'pooled',
  },
};
const resMaize = checkBudget(maizeFixture, 50000);
assert.equal(resMaize.supported, false);
assert.match(resMaize.reason, /paddy only/i);
console.log('✓ Assert passed: non-Paddy crop returns supported: false with clear reason');

// 6. Zero, negative, NaN, undefined, and string budget give clear message
assert.equal(checkBudget(realFixture, 0).supported, false);
assert.equal(checkBudget(realFixture, -500).supported, false);
assert.equal(checkBudget(realFixture, NaN).supported, false);
assert.equal(checkBudget(realFixture, undefined).supported, false);
assert.equal(checkBudget(realFixture, '50000').supported, false);
console.log('✓ Assert passed: invalid budget inputs return supported: false');

// 7. Quantities and costs in output deep-equal input (nothing reduced)
assert.deepEqual(res50k.applied_quantities, realFixture.applied_quantities);
assert.deepEqual(res50k.pricing, realFixture.pricing);
console.log('✓ Assert passed: input quantities and pricing pass through strictly unchanged');

// 8. Discount line appears only when total_would_be_lower is true
assert.equal(res50k.total.discounts.has_lower_cost_tier, false);
assert.equal(res50k.total.discounts.opportunities.length, 0);

const discountFixture = JSON.parse(JSON.stringify(realFixture));
discountFixture.pricing.items.seed.next_tier.total_would_be_lower = true;
const resWithDiscount = checkBudget(discountFixture, 50000);
assert.equal(resWithDiscount.total.discounts.has_lower_cost_tier, true);
assert.equal(resWithDiscount.total.discounts.opportunities.length, 1);
assert.equal(resWithDiscount.total.discounts.opportunities[0].input, 'seed');
console.log('✓ Assert passed: bulk discount opportunity reported only when total_would_be_lower is true');

// 9. Cash view tests (Paddy)
const materials =
  realFixture.pricing.items.seed.cost_rs +
  realFixture.pricing.items.urea.cost_rs +
  realFixture.pricing.items.tsp.cost_rs +
  realFixture.pricing.items.mop.cost_rs;
const labourCost = realFixture.pricing.labour.cost_rs;
const shareVal = realFixture.labour_share.value;

// Cash point equals materials + labour_cost * share.value
assert.equal(res50k.cash.cash_point, materials + labourCost * shareVal);

// Cash view is null when labour_share is missing
const fixtureNoShare = { ...realFixture, labour_share: undefined };
assert.equal(checkBudget(fixtureNoShare, 50000).cash, null);

// cash_low <= cash_point <= cash_high
assert(res50k.cash.cash_low <= res50k.cash.cash_point, 'cash_low <= cash_point');
assert(res50k.cash.cash_point <= res50k.cash.cash_high, 'cash_point <= cash_high');

// Share of 1.0 makes cash_point equal total
const fixtureShare1 = { ...realFixture, labour_share: { value: 1.0, low: 1.0, high: 1.0 } };
const resShare1 = checkBudget(fixtureShare1, 50000);
assert.equal(resShare1.cash.cash_point, pointTotal);

// Share of 0 makes cash_point equal materials
const fixtureShare0 = { ...realFixture, labour_share: { value: 0, low: 0, high: 0 } };
const resShare0 = checkBudget(fixtureShare0, 50000);
assert.equal(resShare0.cash.cash_point, materials);

// Budget 120000 gives total does_not_fit and cash likely_fits, both returned
const res120k = checkBudget(realFixture, 120000);
assert.equal(res120k.total.state, 'does_not_fit');
assert.equal(res120k.cash.state, 'likely_fits');
assert(res120k.total && res120k.cash, 'Both total and cash views returned');

// Budget between cash_low and cash_point gives below_estimate with low_end_only: true
const resBetween = checkBudget(realFixture, 80000);
assert.equal(resBetween.cash.state, 'below_estimate');
assert.equal(resBetween.cash.low_end_only, true);

console.log('✓ Assert passed: all cash view calculations, bounds, and states verified');

// ============================================================================
// Multi-Crop & Tier Tests
// ============================================================================
console.log('\nRunning multi-crop & tier test suite...');

// Load real pooled_meta to construct real metadata response
const pooledMetaPath = path.join(__dirname, '..', 'outputs', 'models', 'pooled_meta.json');
const pooledMeta = JSON.parse(fs.readFileSync(pooledMetaPath, 'utf-8'));
const realMetadata = {
  pooled: {
    targets: pooledMeta.targets,
  },
};

// 10. Coverage Tier classification tests
assert.equal(getCoverageTier('Paddy', realMetadata).tier, 1, 'Paddy must be Tier 1');
assert.equal(getCoverageTier('Maize', realMetadata).tier, 2, 'Maize must be Tier 2');
assert.equal(getCoverageTier('Brinjal', realMetadata).tier, 2, 'Brinjal must be Tier 2');

// Tomato: missing TSP (0 rows) and MOP (0 rows)
const tomatoTier = getCoverageTier('Tomato', realMetadata);
assert.equal(tomatoTier.tier, 3, 'Tomato must be Tier 3');
assert.deepEqual(tomatoTier.missingComponents, ['TSP', 'MOP'], 'Tomato missing components must equal [TSP, MOP]');
assert.deepEqual(tomatoTier.missingDetails, ['TSP (0 rows)', 'MOP (0 rows)']);

// Red Onion: missing MOP (7 rows)
const redOnionTier = getCoverageTier('Red Onion', realMetadata);
assert.equal(redOnionTier.tier, 3, 'Red Onion must be Tier 3');
assert.deepEqual(redOnionTier.missingComponents, ['MOP'], 'Red Onion missing components must equal [MOP]');
assert.deepEqual(redOnionTier.missingDetails, ['MOP (7 rows)']);

// Manioc: missing includes Urea, TSP, MOP
const maniocTier = getCoverageTier('Manioc', realMetadata);
assert.equal(maniocTier.tier, 3, 'Manioc must be Tier 3');
assert(maniocTier.missingComponents.includes('Urea'), 'Manioc missing must include Urea');
assert(maniocTier.missingComponents.includes('TSP'), 'Manioc missing must include TSP');
assert(maniocTier.missingComponents.includes('MOP'), 'Manioc missing must include MOP');
assert.deepEqual(maniocTier.missingDetails, ['Urea (2 rows)', 'TSP (1 row)', 'MOP (1 row)']);

// Verify that if metadata is null or not loaded yet, counts are NOT guessed and missingComponents is empty
const unloadedTier = getCoverageTier('Tomato', null);
assert.equal(unloadedTier.countsLoaded, false, 'countsLoaded must be false when metadata is null');
assert.deepEqual(unloadedTier.missingComponents, [], 'missingComponents must be empty when counts not loaded');
assert.deepEqual(unloadedTier.missingDetails, [], 'missingDetails must be empty when counts not loaded');

const emptyMetaTier = getCoverageTier('Tomato', {});
assert.equal(emptyMetaTier.countsLoaded, false);
assert.deepEqual(emptyMetaTier.missingComponents, []);
assert.deepEqual(emptyMetaTier.missingDetails, []);

// Explicit tests for computeCoverageTier (Tomato missing = [TSP, MOP], Red Onion missing = [MOP], Manioc missing includes urea, TSP, MOP)
const cTomato = computeCoverageTier('Tomato', realMetadata);
assert.deepEqual(cTomato.missingComponents, ['TSP', 'MOP'], 'computeCoverageTier: Tomato missing = [TSP, MOP]');
const cRedOnion = computeCoverageTier('Red Onion', realMetadata);
assert.deepEqual(cRedOnion.missingComponents, ['MOP'], 'computeCoverageTier: Red Onion missing = [MOP]');
const cManioc = computeCoverageTier('Manioc', realMetadata);
assert(cManioc.missingComponents.includes('Urea'), 'computeCoverageTier: Manioc missing must include Urea');
assert(cManioc.missingComponents.includes('TSP'), 'computeCoverageTier: Manioc missing must include TSP');
assert(cManioc.missingComponents.includes('MOP'), 'computeCoverageTier: Manioc missing must include MOP');

console.log('✓ Assert passed: Paddy Tier 1, Maize and Brinjal Tier 2, Tomato missing = [TSP, MOP], Red Onion missing = [MOP], Manioc missing includes urea, TSP, MOP, and unloaded metadata never guesses 0');

// 11. Tier 2 (Maize) with seed_kg_total=0 fixture and known planting material
const maizeSimData = {
  prediction: {
    request: { crop: 'Maize', district: 'Anuradhapura', season: 'Maha', irrigation: 'Irrigated', area_acres: 1.0 },
    model_scope: 'pooled',
  },
  applied_quantities: {
    seed_kg: { value: 0.0, source: 'user_override' },
    urea_kg: { value: 142.0, source: 'ml_default' },
    tsp_kg: { value: 49.3, source: 'ml_default' },
    mop_kg: { value: 32.9, source: 'ml_default' },
    labour_days: { value: 35.6, source: 'ml_default' },
    wage_rate: { value: 2928, source: 'ml_default' },
  },
  pricing: {
    items: {
      seed: { quantity: 0.0, cost_rs: 0, unit_price: 210, discount_saving_rs: 0 },
      urea: { quantity: 142.0, cost_rs: 24850, unit_price: 175, discount_saving_rs: 710 },
      tsp: { quantity: 49.3, cost_rs: 10649, unit_price: 216, discount_saving_rs: 0 },
      mop: { quantity: 32.9, cost_rs: 6909, unit_price: 210, discount_saving_rs: 0 },
    },
    labour: {
      labour_days: 35.6,
      wage_rate_rs_per_day: 2928,
      cost_rs: 104237,
    },
    inputs_expenditure_total_rs: 146645,
    bulk_discount_saving_rs: 710,
    range_method: 'sum_of_bounds',
    expenditure_range_rs: {
      low: 81625,
      high: 232637,
      basis: 'ML 90% ranges for quantities/wage not overridden',
    },
  },
};

const plantingCost = 10000;
const mSubtotal = maizeSimData.pricing.inputs_expenditure_total_rs; // 146645
const mLow = maizeSimData.pricing.expenditure_range_rs.low + plantingCost;   // 81625 + 10000 = 91625
const mPoint = mSubtotal + plantingCost;                                      // 146645 + 10000 = 156645
const mHigh = maizeSimData.pricing.expenditure_range_rs.high + plantingCost; // 232637 + 10000 = 242637

// 12. Tier 2 Boundary checks: low - 1, low, point - 1, point, high - 1, high, high + 1
const evalOpt = {
  metadata: realMetadata,
  plantingMaterial: { costRs: plantingCost, useSaved: false, label: 'Seed' },
};

const resM_low_minus = checkBudget(maizeSimData, mLow - 1, evalOpt);
assert.equal(resM_low_minus.total.state, 'does_not_fit', 'Tier 2 low - 1 must be does_not_fit');

const resM_low = checkBudget(maizeSimData, mLow, evalOpt);
assert.equal(resM_low.total.state, 'tight', 'Tier 2 low must be tight');

const resM_low_plus = checkBudget(maizeSimData, mLow + 1, evalOpt);
assert.equal(resM_low_plus.total.state, 'tight', 'Tier 2 low + 1 must be tight');

const resM_point_minus = checkBudget(maizeSimData, mPoint - 1, evalOpt);
assert.equal(resM_point_minus.total.state, 'tight', 'Tier 2 point - 1 must be tight');

const resM_point = checkBudget(maizeSimData, mPoint, evalOpt);
assert.equal(resM_point.total.state, 'likely_fits', 'Tier 2 point must be likely_fits');

const resM_point_plus = checkBudget(maizeSimData, mPoint + 1, evalOpt);
assert.equal(resM_point_plus.total.state, 'likely_fits', 'Tier 2 point + 1 must be likely_fits');

const resM_high_minus = checkBudget(maizeSimData, mHigh - 1, evalOpt);
assert.equal(resM_high_minus.total.state, 'likely_fits', 'Tier 2 high - 1 must be likely_fits');

const resM_high = checkBudget(maizeSimData, mHigh, evalOpt);
assert.equal(resM_high.total.state, 'fits', 'Tier 2 high must be fits');

const resM_high_plus = checkBudget(maizeSimData, mHigh + 1, evalOpt);
assert.equal(resM_high_plus.total.state, 'fits', 'Tier 2 high + 1 must be fits');
console.log('✓ Assert passed: Tier 2 boundaries (low-1, low, point, high, high+1 including planting cost)');

// 13. Total equals subtotal + planting cost and no cash view for non-paddy
assert.equal(resM_point.total.point_total, mSubtotal + plantingCost);
assert.equal(resM_point.total.modelled_subtotal, mSubtotal);
assert.equal(resM_point.total.planting_cost, plantingCost);
assert.equal(resM_point.cash, null, 'Cash view must be null for non-paddy');
console.log('✓ Assert passed: total equals subtotal + planting cost, and cash view is null');

// 14. Declared-zero path (saved material)
const resSaved = checkBudget(maizeSimData, 100000, {
  metadata: realMetadata,
  plantingMaterial: { useSaved: true },
});
assert.equal(resSaved.planting_material.use_saved, true);
assert.equal(resSaved.planting_material.cost_rs, 0);
assert.equal(resSaved.total.planting_cost, 0);
assert.equal(resSaved.total.point_total, mSubtotal);
assert.equal(resSaved.total.low, maizeSimData.pricing.expenditure_range_rs.low);
console.log('✓ Assert passed: declared-zero path (saved material Rs. 0)');

// 15. Unknown planting material gives cannot_confirm
const resUnknownPm = checkBudget(maizeSimData, 100000, {
  metadata: realMetadata,
  plantingMaterial: null,
});
assert.equal(resUnknownPm.state, 'cannot_confirm');
assert.equal(resUnknownPm.cannot_confirm, true);
assert.equal(resUnknownPm.modelled_subtotal, mSubtotal);
assert(resUnknownPm.missing_components.some((c) => c.includes('Planting material')));
console.log('✓ Assert passed: unknown planting material returns cannot_confirm with modelled subtotal');

// 16. Tier 3 crop (Tomato) gives cannot_confirm and lists missing components
const tomatoSimData = {
  prediction: {
    request: { crop: 'Tomato', district: 'Badulla', season: 'Maha', irrigation: 'Rainfed', area_acres: 1.0 },
    model_scope: 'pooled',
  },
  applied_quantities: {
    seed_kg: { value: null, source: 'unavailable' },
    urea_kg: { value: 46.6, source: 'ml_default' },
    tsp_kg: { value: null, source: 'unavailable' },
    mop_kg: { value: null, source: 'unavailable' },
    labour_days: { value: 101.2, source: 'ml_default' },
    wage_rate: { value: 2500, source: 'ml_default' },
  },
  pricing: {
    items: {
      urea: { quantity: 46.6, cost_rs: 8388, unit_price: 180, discount_saving_rs: 0 },
    },
    labour: {
      labour_days: 101.2,
      wage_rate_rs_per_day: 2500,
      cost_rs: 253000,
    },
    inputs_expenditure_total_rs: 261388,
    bulk_discount_saving_rs: 0,
    range_method: 'sum_of_bounds',
    expenditure_range_rs: {
      low: 185000,
      high: 340000,
      basis: 'ML 90% ranges for quantities/wage not overridden',
    },
  },
};

const resTomato = checkBudget(tomatoSimData, 200000, {
  metadata: realMetadata,
  plantingMaterial: { costRs: 5000, useSaved: false },
});
assert.equal(resTomato.tier, 3);
assert.equal(resTomato.state, 'cannot_confirm');
assert.equal(resTomato.cannot_confirm, true);
assert.equal(resTomato.modelled_subtotal, 261388);
assert.deepEqual(resTomato.missing_components, ['TSP', 'MOP'], 'Tomato missing components must only be [TSP, MOP]');
assert.deepEqual(resTomato.missing_details, ['TSP (0 rows)', 'MOP (0 rows)']);
console.log('✓ Assert passed: Tier 3 Tomato missing components exactly equal [TSP, MOP] with row counts');

// 17. Below lower bound detection
const resTomatoLow = checkBudget(tomatoSimData, 50000, {
  metadata: realMetadata,
  plantingMaterial: { costRs: 5000, useSaved: false },
});
assert.equal(resTomatoLow.is_below_lower_bound, true);
assert.match(resTomatoLow.reason, /below the lower bound/i);
console.log('✓ Assert passed: plain statement when budget is below lower bound');

// 18. Discount never raises total
const resDiscountCheck = checkBudget(maizeSimData, 100000, evalOpt);
const listPriceTotal =
  (maizeSimData.pricing.items.urea.quantity * 180) +
  (maizeSimData.pricing.items.tsp.quantity * 216) +
  (maizeSimData.pricing.items.mop.quantity * 210) +
  maizeSimData.pricing.labour.cost_rs +
  plantingCost;
assert(resDiscountCheck.total.point_total <= listPriceTotal, 'Discount must never raise total above list price');
console.log('✓ Assert passed: discount never raises total');

console.log('\nAll multi-crop and tier budget tests passed successfully!');
