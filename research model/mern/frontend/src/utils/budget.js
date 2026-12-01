/**
 * Pure helper function to check a cultivation budget against /simulate response.
 * Multi-crop support:
 * - Tier 1: Paddy (unchanged verdict, shortfall, and cash view)
 * - Tier 2: Brinjal & Maize (Total view only, subtotal + known planting material, no cash view)
 * - Tier 3 or unknown planting material: 'cannot_confirm' state with modelled subtotal and missing components list.
 *
 * Pure arithmetic - never alters, scales, or reduces any quantities.
 * Never treats a missing component as zero. Never suggests reducing inputs.
 */

import { getCoverageTier, getPlantingMaterialConfig } from '../config/cropConfig.js';
export { getCoverageTier, getCoverageTier as computeCoverageTier };

/**
 * Checks a budget against /simulate response.
 *
 * @param {Object} simulateResponse - Response from POST /simulate
 * @param {number} budgetRs - Farmer's budget in LKR
 * @param {Object} [options] - Optional context: metadata, plantingMaterial, crop, tier
 * @returns {Object} Budget evaluation
 */
export function checkBudget(simulateResponse, budgetRs, options = {}) {
  // 1. Validate response object
  if (!simulateResponse || typeof simulateResponse !== 'object') {
    return {
      supported: false,
      reason: 'Simulation response is required.',
    };
  }

  // 2. Resolve crop
  const crop =
    options.crop ||
    simulateResponse.prediction?.request?.crop ||
    simulateResponse.history?.crop ||
    simulateResponse.applied_quantities?.crop ||
    (simulateResponse.prediction?.model_scope === 'paddy' ? 'Paddy' : null);

  const isPaddy = crop && String(crop).trim().toLowerCase() === 'paddy';

  // Backward compatibility: if no metadata/tier options are provided and crop is not paddy,
  // maintain the legacy response for existing test fixtures.
  if (!isPaddy && !options.metadata && options.tier === undefined && options.plantingMaterial === undefined) {
    return {
      supported: false,
      reason: 'Budget check is available for paddy only. Component estimates for other crops need more survey data.',
    };
  }

  // 3. Validate budget amount
  if (
    typeof budgetRs !== 'number' ||
    !Number.isFinite(budgetRs) ||
    Number.isNaN(budgetRs) ||
    budgetRs <= 0
  ) {
    return {
      supported: false,
      reason: 'Please enter a valid positive budget amount in LKR.',
    };
  }

  // 4. Validate required response fields
  const pricing = simulateResponse.pricing;
  if (
    !pricing ||
    !pricing.items ||
    !pricing.labour ||
    pricing.inputs_expenditure_total_rs == null ||
    !pricing.expenditure_range_rs ||
    pricing.expenditure_range_rs.low == null ||
    pricing.expenditure_range_rs.high == null
  ) {
    return {
      supported: false,
      reason: 'Incomplete simulation response: required cost or range fields missing.',
    };
  }

  // 5. Determine coverage tier
  let coverageInfo = null;
  let tier = 1;

  if (isPaddy) {
    tier = 1;
  } else if (options.tier !== undefined) {
    tier = options.tier;
    coverageInfo = { tier, crop, missingComponents: options.missingComponents || [] };
  } else if (options.metadata) {
    coverageInfo = getCoverageTier(crop, options.metadata);
    tier = coverageInfo.tier;
  } else {
    tier = 3;
    coverageInfo = { tier: 3, crop, missingComponents: ['Survey Data'] };
  }

  // 6. Planting Material resolution (for non-paddy)
  const pmConfig = getPlantingMaterialConfig(crop);
  const rawPm = options.plantingMaterial || null;
  const useSaved = Boolean(rawPm?.useSaved);
  const hasEnteredCost =
    rawPm &&
    rawPm.costRs !== null &&
    rawPm.costRs !== undefined &&
    rawPm.costRs !== '' &&
    !Number.isNaN(Number(rawPm.costRs)) &&
    Number(rawPm.costRs) >= 0;

  const isPmKnown = isPaddy || useSaved || hasEnteredCost;
  const pmCost = isPaddy ? 0 : useSaved ? 0 : hasEnteredCost ? Math.round(Number(rawPm.costRs)) : null;

  const modelledSubtotal = Number(pricing.inputs_expenditure_total_rs);
  const baseLow = Number(pricing.expenditure_range_rs.low);
  const baseHigh = Number(pricing.expenditure_range_rs.high);
  const isBelowLowerBound = budgetRs < baseLow;

  // 7. Tier 3 OR Unknown Planting Material => 'cannot_confirm'
  if (tier === 3 || (!isPaddy && !isPmKnown)) {
    const missing = [];
    const missingDetails = [];

    if (!isPmKnown) {
      missing.push(`Planting material (${pmConfig.label})`);
      missingDetails.push(`Planting material (${pmConfig.label}) cost not specified`);
    }

    if (coverageInfo?.countsLoaded) {
      if (coverageInfo.missingComponents?.length) {
        coverageInfo.missingComponents.forEach((c) => {
          if (!missing.includes(c)) missing.push(c);
        });
      }
      if (coverageInfo.missingDetails?.length) {
        coverageInfo.missingDetails.forEach((d) => {
          if (!missingDetails.includes(d)) missingDetails.push(d);
        });
      }
    }

    let explanation = '';
    if (isBelowLowerBound) {
      explanation = `The budget of Rs. ${Math.round(budgetRs).toLocaleString()} is below the lower bound of the modelled inputs subtotal (Rs. ${Math.round(baseLow).toLocaleString()} – Rs. ${Math.round(baseHigh).toLocaleString()}).`;
    } else if (!isPmKnown) {
      explanation = 'Planting material cost is unknown. Enter an estimated planting material cost or select the saved material checkbox to evaluate budget fit.';
    } else if (missingDetails.length > 0) {
      explanation = `Component estimates for this crop have limited survey data: ${missingDetails.join(', ')}. Modelled subtotal shown for reference without treating missing items as zero.`;
    } else {
      explanation = 'Modelled subtotal shown for reference without treating missing items as zero.';
    }

    return {
      supported: true,
      tier,
      crop,
      budget_rs: budgetRs,
      state: 'cannot_confirm',
      cannot_confirm: true,
      is_below_lower_bound: isBelowLowerBound,
      modelled_subtotal: modelledSubtotal,
      low: baseLow,
      high: baseHigh,
      missing_components: missing,
      missing_details: missingDetails,
      counts_loaded: Boolean(coverageInfo?.countsLoaded),
      reason: explanation,
      planting_material: {
        type: pmConfig.type,
        label: pmConfig.label,
        cost_rs: pmCost,
        is_known: isPmKnown,
        use_saved: useSaved,
        status: pmConfig.status,
      },
      total: {
        modelled_subtotal: modelledSubtotal,
        low: baseLow,
        high: baseHigh,
        state: 'cannot_confirm',
        is_below_lower_bound: isBelowLowerBound,
        missing_components: missing,
        missing_details: missingDetails,
        discounts: {
          applied_saving_rs: Number(pricing.bulk_discount_saving_rs || 0),
          label: 'illustrative supplier prices',
        },
      },
      cash: null,
      applied_quantities: simulateResponse.applied_quantities,
      pricing: simulateResponse.pricing,
    };
  }

  // 8. Evaluated Point & Range:
  // For Paddy (Tier 1): pointTotal is modelled total.
  // For Tier 2 (Maize, Brinjal) with known planting material:
  // pointTotal = modelledSubtotal + pmCost; low = baseLow + pmCost; high = baseHigh + pmCost.
  const pointTotal = isPaddy ? modelledSubtotal : modelledSubtotal + pmCost;
  const low = isPaddy ? baseLow : baseLow + pmCost;
  const high = isPaddy ? baseHigh : baseHigh + pmCost;

  // 9. Total view four-state evaluation
  let totalState;
  if (budgetRs >= high) {
    totalState = 'fits';
  } else if (budgetRs >= pointTotal) {
    totalState = 'likely_fits';
  } else if (budgetRs >= low) {
    totalState = 'tight';
  } else {
    totalState = 'does_not_fit';
  }

  // Shortfalls against low, point total, and high (0 when covered)
  const shortfallLow = Math.max(0, Math.round(low - budgetRs));
  const shortfallPoint = Math.max(0, Math.round(pointTotal - budgetRs));
  const shortfallHigh = Math.max(0, Math.round(high - budgetRs));

  // Materials cost breakdown
  const items = pricing.items || {};
  const seedCost = isPaddy ? Number(items.seed?.cost_rs || 0) : 0;
  const ureaCost = Number(items.urea?.cost_rs || 0);
  const tspCost = Number(items.tsp?.cost_rs || 0);
  const mopCost = Number(items.mop?.cost_rs || 0);
  const labourCost = Number(pricing.labour?.cost_rs || 0);
  const materialsCost = seedCost + ureaCost + tspCost + mopCost;

  // Proportional category shortfall allocation
  const categories = [
    { key: 'urea', cost: ureaCost },
    { key: 'tsp', cost: tspCost },
    { key: 'mop', cost: mopCost },
    { key: 'labour', cost: labourCost },
  ];
  if (isPaddy) {
    categories.unshift({ key: 'seed', cost: seedCost });
  } else if (pmCost > 0) {
    categories.unshift({ key: 'planting_material', cost: pmCost });
  }

  const categoryShortfalls = {};
  if (shortfallPoint === 0 || pointTotal === 0) {
    for (const c of categories) {
      categoryShortfalls[c.key] = 0;
    }
  } else {
    const sumCategories = categories.reduce((s, c) => s + c.cost, 0);
    const denom = sumCategories > 0 ? sumCategories : pointTotal;
    let allocatedSum = 0;
    const remainders = [];

    for (const c of categories) {
      const rawShare = (c.cost / denom) * shortfallPoint;
      const base = Math.floor(rawShare);
      categoryShortfalls[c.key] = base;
      allocatedSum += base;
      remainders.push({ key: c.key, rem: rawShare - base });
    }

    let diff = shortfallPoint - allocatedSum;
    remainders.sort((a, b) => b.rem - a.rem);
    const loopLimit = Math.min(diff, remainders.length);
    for (let i = 0; i < loopLimit; i++) {
      categoryShortfalls[remainders[i].key] += 1;
    }
  }

  // Bulk discount checks (seed discounts paddy-only)
  const discountApplied = Number(pricing.bulk_discount_saving_rs || 0);
  const discountOpportunities = [];

  for (const [key, item] of Object.entries(items)) {
    if (!isPaddy && key === 'seed') continue; // seed discounts paddy-only
    if (item?.next_tier?.total_would_be_lower === true) {
      discountOpportunities.push({
        input: key,
        current_qty: item.quantity,
        unit: item.unit || 'kg',
        needed_qty: item.next_tier.min_qty,
        extra_qty: item.next_tier.extra_qty_needed,
        cost_at_threshold: item.next_tier.cost_at_threshold_rs,
        current_cost: item.cost_rs,
        saving_if_bought_more: item.cost_rs - item.next_tier.cost_at_threshold_rs,
      });
    }
  }

  // 10. Cash view (Tier 1 Paddy only; null for non-paddy)
  let cash = null;
  const labourShare = simulateResponse.labour_share;
  if (
    isPaddy &&
    labourShare &&
    typeof labourShare === 'object' &&
    labourShare.value != null &&
    Number.isFinite(labourShare.value)
  ) {
    const shareVal = Number(labourShare.value);
    const shareLow = labourShare.low != null ? Number(labourShare.low) : shareVal;
    const shareHigh = labourShare.high != null ? Number(labourShare.high) : shareVal;

    const cashPoint = materialsCost + labourCost * shareVal;
    const familyImputed = labourCost * (1 - shareVal);

    let cashLow = Math.max(0, low - labourCost * (1 - shareLow));
    let cashHigh = high - labourCost * (1 - shareHigh);

    cashLow = Math.min(cashLow, cashPoint);
    cashHigh = Math.max(cashHigh, cashPoint);

    let cashState;
    if (budgetRs >= cashHigh) {
      cashState = 'fits';
    } else if (budgetRs >= cashPoint) {
      cashState = 'likely_fits';
    } else {
      cashState = 'below_estimate';
    }

    const lowEndOnly = budgetRs < cashPoint && budgetRs >= cashLow;
    const cashShortfall = Math.max(0, cashPoint - budgetRs);

    cash = {
      available: true,
      share: {
        value: shareVal,
        low: shareLow,
        high: shareHigh,
      },
      materials: materialsCost,
      labour_cost: labourCost,
      cash_point: cashPoint,
      family_imputed: familyImputed,
      cash_low: cashLow,
      cash_high: cashHigh,
      approximate: true,
      state: cashState,
      low_end_only: lowEndOnly,
      shortfall: cashShortfall,
    };
  }

  return {
    supported: true,
    tier,
    crop,
    budget_rs: budgetRs,
    planting_material: !isPaddy
      ? {
          type: pmConfig.type,
          label: pmConfig.label,
          cost_rs: pmCost,
          is_known: true,
          use_saved: useSaved,
          source: 'entered by you',
          status: pmConfig.status,
        }
      : null,
    total: {
      modelled_subtotal: modelledSubtotal,
      planting_cost: pmCost,
      point_total: pointTotal,
      low: low,
      high: high,
      state: totalState,
      shortfall: {
        vs_low: shortfallLow,
        vs_point: shortfallPoint,
        vs_high: shortfallHigh,
      },
      category_shortfalls: categoryShortfalls,
      materials_cost: materialsCost,
      labour_cost: labourCost,
      discounts: {
        applied_saving_rs: discountApplied,
        has_lower_cost_tier: discountOpportunities.length > 0,
        opportunities: discountOpportunities,
        label: 'illustrative supplier prices',
      },
      note: !isPaddy
        ? 'Includes family labour valued at the survey wage; actual cash need may be lower.'
        : null,
    },
    cash,
    applied_quantities: simulateResponse.applied_quantities,
    pricing: simulateResponse.pricing,
  };
}
