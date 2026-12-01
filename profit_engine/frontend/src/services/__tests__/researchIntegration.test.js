import { afterEach, describe, expect, it, vi } from 'vitest';
import { so2Api, researchErrorMessage } from '../../features/research/api/so2Api';
import { RESEARCH_ROUTES } from '../../features/research/navigation';
import { buildSnapshot, scenarioWorkers } from '../../features/research/utils/scenarios';

afterEach(() => vi.unstubAllGlobals());
describe('imported research feature integration', () => {
  it('uses the main API origin and preserves canonical quantities and overrides', async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ applied_quantities: { seed_kg: { value: 17 } } }),
      { headers: { 'Content-Type': 'application/json' } }));
    vi.stubGlobal('fetch', fetch);
    const payload = { crop: 'Paddy', district: 'Kurunegala', area_acres: .5, seed_kg_total: 17 };
    await so2Api.simulate(payload);
    expect(fetch.mock.calls[0][0]).toBe('/api/research/simulate');
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual(payload);
  });
  it('sends images as multipart without replacing the browser boundary header', async () => {
    const fetch = vi.fn().mockResolvedValue(new Response('{"supported":true}', { headers: { 'Content-Type': 'application/json' } }));
    vi.stubGlobal('fetch', fetch);
    const form = new FormData();
    form.append('crop', 'Paddy');
    await so2Api.predictDisease(form);
    expect(fetch.mock.calls[0][0]).toBe('/api/research/disease/predict');
    expect(fetch.mock.calls[0][1].body).toBe(form);
    expect(fetch.mock.calls[0][1].headers).toBeUndefined();
  });
  it('renders validation details as readable messages', () => {
    expect(researchErrorMessage({ detail: [{ loc: ['body', 'area_acres'], msg: 'Must be greater than zero' }] }, { status: 422 }))
      .toBe('area_acres: Must be greater than zero');
  });
  it('maps imported actions into the main navigation', () => {
    expect(RESEARCH_ROUTES['/budget']).toBe('research-budget');
    expect(RESEARCH_ROUTES['/compare']).toBe('research-compare');
    expect(Object.keys(RESEARCH_ROUTES)).toHaveLength(5);
  });
  it('keeps labour-days distinct from workers and retains the saved model settings', () => {
    const snapshot = buildSnapshot('Plan', '', { working_days: 14, model: 'dl', supplier: 'default' },
      { labour: 10.3 }, { pricing: { labour: { workers_needed: 1 } } });
    expect(snapshot.labour).toBe(10.3);
    expect(scenarioWorkers(snapshot)).toBe(1);
    expect(snapshot.working_days).toBe(14);
    expect(snapshot.model).toBe('dl');
    expect(scenarioWorkers({ labour: 10.3 })).toBeNull();
    expect(scenarioWorkers({ labour: 10.3, working_days: 5 })).toBe(3);
  });
});
