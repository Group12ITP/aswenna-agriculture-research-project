/**
 * Cost Estimator API Client
 * Backend Contract: POST /api/cost/predict
 */

export function buildCostRequest(inputs) {
  return {
    crop: inputs.selectedCrop,
    district: inputs.selectedDistrict,
    season: inputs.selectedSeason,
    irrigation_type: inputs.selectedIrrigation,
    year_start: new Date().getFullYear(),
    usd_lkr_rate: 310.0,
    acreage: inputs.acreage,
    custom_yield_kg: inputs.customYield ? parseFloat(inputs.customYield) : null,
  };
}

export async function predictCost(payload, { signal } = {}) {
  const res = await fetch('/api/cost/predict', {
    method: 'POST',
    signal,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(error.detail?.message || (typeof error.detail === 'string' ? error.detail : `Cost API responded with status ${res.status}`));
  }
  return await res.json();
}
