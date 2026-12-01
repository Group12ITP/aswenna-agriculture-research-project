const BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000/api').replace(/\/$/, '');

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
    const error = new Error(
      (data && (data.message || data.detail?.error || data.detail || data.error)) ||
      `HTTP ${response.status}: ${response.statusText}`
    );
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
      const error = new Error(
        (data && (data.detail?.error || data.detail || data.message || data.error)) ||
        `HTTP ${response.status}: ${response.statusText}`
      );
      error.status = response.status;
      error.data = data;
      throw error;
    }

    return data;
  },
};
