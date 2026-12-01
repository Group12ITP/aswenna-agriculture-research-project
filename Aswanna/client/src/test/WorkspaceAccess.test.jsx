import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AuthProvider, useAuth } from '../utils/auth.jsx';
import { apiFetch, setAuthToken } from '../utils/api.js';
vi.mock('../integration.js', () => ({ integrated: true, officerWorkspace: false }));
vi.mock('../utils/api.js', () => ({ apiFetch: vi.fn(), setAuthToken: vi.fn(), OFFICER_SESSION: 'aswanna_officer_session' }));
function Probe() {
  const { user, loading, workspaceError } = useAuth();
  return <div>{loading ? 'Opening' : user?.name || workspaceError}</div>;
}
describe('Automatic local workspace access', () => {
  beforeEach(() => { vi.clearAllMocks(); localStorage.clear(); sessionStorage.clear(); });
  it('opens directly through the workspace endpoint without credentials', async () => {
    apiFetch.mockResolvedValue({ token: 'fixture-session', user: { _id: 'workspace', name: 'Workspace ready' } });
    render(<AuthProvider><Probe /></AuthProvider>);
    await screen.findByText('Workspace ready');
    expect(apiFetch).toHaveBeenCalledWith('/auth/workspace', { method: 'POST' });
    expect(setAuthToken).toHaveBeenCalledWith('fixture-session');
    expect(localStorage.getItem('aswanna_session')).toBeNull();
  });
  it('shows a service failure instead of redirecting to sign-in', async () => {
    apiFetch.mockRejectedValue(new Error('Local service unavailable'));
    render(<AuthProvider><Probe /></AuthProvider>);
    await screen.findByText('Local service unavailable');
  });
});
