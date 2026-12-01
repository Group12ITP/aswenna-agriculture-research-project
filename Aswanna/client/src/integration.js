export const integrated = import.meta.env.BASE_URL === '/aswanna/';
export const officerWorkspace = integrated && typeof window !== 'undefined'
  && /^\/aswanna\/call-availability\/?$/.test(window.location.pathname);
export function apiUrl(endpoint) {
  if (!integrated) return endpoint;
  return endpoint.startsWith('/api/') ? endpoint.replace('/api/', '/api/aswanna/') : endpoint;
}
