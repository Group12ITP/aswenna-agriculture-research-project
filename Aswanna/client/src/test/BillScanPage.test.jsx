import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import BillScanPage from '../pages/BillScanPage.jsx';
import i18n from '../i18n/i18n.js';
import { apiFetch } from '../utils/api.js';
vi.mock('../utils/api.js', async importOriginal => ({ ...await importOriginal(), apiFetch: vi.fn() }));

describe('Standalone receipt review page', () => {
  beforeEach(() => {
    i18n.changeLanguage('en');
    vi.clearAllMocks();
    URL.createObjectURL = vi.fn(() => 'blob:test-receipt');
    URL.revokeObjectURL = vi.fn();
    apiFetch.mockImplementation(async endpoint => {
      if (endpoint.startsWith('/cycles')) return { items: [{ _id: 'fixture-cycle', status: 'active' }] };
      if (endpoint === '/activity-codes') return { items: [{ _id: 'fixture-activity', code: 'TEST-ONLY', nameEn: 'Test activity' }] };
      if (endpoint === '/bill-scan') return { items: [{ description: 'TEST RECEIPT', category: 'fertilizer', totalAmount: 1250, dateISO: '2026-10-20', reasons: [] }] };
      return { _id: 'fixture-expense' };
    });
  });
  it('keeps the scanned date and requires activity selection plus explicit confirmation before saving', async () => {
    const query = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
    render(<MemoryRouter><QueryClientProvider client={query}><BillScanPage /></QueryClientProvider></MemoryRouter>);
    const file = new File(['TEST ONLY'], 'fixture.png', { type: 'image/png' });
    fireEvent.change(screen.getByTestId('bill-file-input'), { target: { files: [file] } });
    fireEvent.click(document.getElementById('bill-scan-page-submit-btn'));
    await waitFor(() => expect(screen.getByDisplayValue('2026-10-20')).toBeInTheDocument(), { timeout: 2500 });
    const save = document.getElementById('btn-save-scanned-expense');
    fireEvent.click(document.getElementById('btn-accept-scanned-bill'));
    expect(save).toBeDisabled();
    expect(apiFetch.mock.calls.filter(([endpoint]) => endpoint === '/expenses')).toHaveLength(0);
    fireEvent.change(screen.getByRole('combobox', { name: 'Activity code (required)' }), { target: { value: 'fixture-activity' } });
    expect(save).toBeDisabled();
    fireEvent.click(document.getElementById('btn-accept-scanned-bill'));
    fireEvent.click(save);
    await waitFor(() => expect(apiFetch.mock.calls.filter(([endpoint]) => endpoint === '/expenses')).toHaveLength(1));
    const payload = JSON.parse(apiFetch.mock.calls.find(([endpoint]) => endpoint === '/expenses')[1].body);
    expect(payload).toMatchObject({ activityCode: 'fixture-activity', entryDate: '2026-10-20', cycleId: 'fixture-cycle', inputs: [{ cost: 1250, categoryTag: 'fertilizer' }] });
    expect(payload.clientRequestId).toBeTruthy();
  });
});
