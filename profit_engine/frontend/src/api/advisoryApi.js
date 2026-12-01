/**
 * Combined Advisory & Profit API Client
 * Backend Contracts:
 *   GET  /health
 *   GET  /api/metadata
 *   POST /api/advisory-predict
 */

export async function checkHealth() {
  const res = await fetch('/health');
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return await res.json();
}

export async function fetchMetadata() {
  const res = await fetch('/api/metadata');
  if (!res.ok) throw new Error(`Metadata fetch failed (${res.status})`);
  return await res.json();
}

async function postPrediction(path, payload, signal) {
  const res = await fetch(path, {
    method: 'POST',
    signal,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(error.detail?.message || (typeof error.detail === 'string' ? error.detail : `Advisory API returned ${res.status}`));
  }
  return await res.json();
}

export function predictAdvisory(payload, signal) {
  return postPrediction('/api/advisory-predict', payload, signal);
}

export function predictHarvestSales(payload, signal) {
  return postPrediction('/api/journey/harvest-sales', payload, signal);
}

export function simulateField(payload, signal) {
  return postPrediction('/api/planning/field', payload, signal);
}
