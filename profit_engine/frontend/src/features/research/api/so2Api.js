const BASE_URL = '/api/research'.replace(/\/$/, '');

export function researchErrorMessage(data, response) {
  const detail = data?.message || data?.detail?.error || data?.detail || data?.error;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(item => [item.loc?.slice(1).join(' '), item.msg].filter(Boolean).join(': ')).join('; ');
  if (detail && typeof detail === 'object') return detail.message || JSON.stringify(detail);
  return 'The research service could not complete this request (HTTP ' + response.status + ').';
}

async function fetchJson(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
  });

  const contentType = response.headers.get('content-type');
  const isJson = contentType && contentType.includes('application/json');
  const data = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    const error = new Error(researchErrorMessage(data, response));
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export const so2Api = {
  getHealth: (signal) => fetchJson('/health', { signal }),
  getMetadata: (signal) => fetchJson('/metadata', { signal }),
  getModels: (signal) => fetchJson('/models', { signal }),
  getTiers: (signal) => fetchJson('/tiers', { signal }),
  simulate: (payload, signal) =>
    fetchJson('/simulate', {
      method: 'POST',
      body: JSON.stringify(payload),
      signal,
    }),
  priceSimulation: (payload, signal) =>
    fetchJson('/price-simulation', {
      method: 'POST',
      body: JSON.stringify(payload),
      signal,
    }),
  predictDisease: async (formData, signal) => {
    const url = `${BASE_URL}/disease/predict`;
    const response = await fetch(url, {
      method: 'POST',
      body: formData,
      signal,
    });

    const contentType = response.headers.get('content-type');
    const isJson = contentType && contentType.includes('application/json');
    const data = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const error = new Error(researchErrorMessage(data, response));
      error.status = response.status;
      error.data = data;
      throw error;
    }

    return data;
  },
};
