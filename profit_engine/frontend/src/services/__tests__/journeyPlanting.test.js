import { describe, it, expect, vi, afterEach } from 'vitest';
import { getCalendar } from '../calendarLoader.js';
import { getJourneyPlantingDetails } from '../journeyPlanting.js';
import { buildCostRequest, predictCost } from '../../api/costApi.js';

describe('Big Onion nursery and planting references', () => {
  const calendar = getCalendar('big-onion', 'dry-intermediate');
  it.each(['main', 'off_season'])('shows sourced nursery dimensions and bulb spacing for %s', key => {
    const details = getJourneyPlantingDetails(calendar, key, 2);
    expect(details.nursery).toMatchObject({ length_m: 3, width_cm: 75, height_cm: 15, totalBeds: [120, 140] });
    expect(details.spacings).toEqual(['7.5 cm × 8 cm', '10 cm × 10 cm']);
  });
  it('uses seed-production spacing without presenting bulb nursery beds', () => {
    const details = getJourneyPlantingDetails(calendar, 'true_seed', 1);
    expect(details.nursery).toBeNull();
    expect(details.spacings).toEqual(['22.5 cm x 22.5 cm', '22.5 cm x 15 cm']);
  });
  it('does not invent bed sizes for another crop or missing data', () => {
    expect(getJourneyPlantingDetails(getCalendar('potato', 'wet'), 'main', 1).nursery).toBeNull();
    expect(getJourneyPlantingDetails(null, 'main', 1)).toEqual({ spacings: [], nursery: null });
  });
  it('scales a fractional acre and does not silently treat invalid acreage as one acre', () => {
    expect(getJourneyPlantingDetails(calendar, 'main', 0.5).nursery.totalBeds).toEqual([30, 35]);
    expect(getJourneyPlantingDetails(calendar, 'main', NaN).nursery.totalBeds).toBeNull();
  });
});

describe('Journey cost API parity', () => {
  afterEach(() => vi.unstubAllGlobals());
  it('uses the estimator profile, year and defaults without calendar prices', () => {
    expect(buildCostRequest({ selectedCrop: 'Big Onion', selectedDistrict: 'Matale', selectedSeason: 'Yala', selectedIrrigation: 'Irrigated', acreage: 2, customYield: '' })).toEqual({ crop: 'Big Onion', district: 'Matale', season: 'Yala', irrigation_type: 'Irrigated', acreage: 2, year_start: new Date().getFullYear(), usd_lkr_rate: 310, custom_yield_kg: null });
  });
  it('forwards cancellation so an earlier profile cannot replace the latest result', async () => {
    const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ total_cost_incl_imputed: 123 }) });
    vi.stubGlobal('fetch', fetch);
    const signal = new AbortController().signal;
    await expect(predictCost({ acreage: 2 }, { signal })).resolves.toEqual({ total_cost_incl_imputed: 123 });
    expect(fetch.mock.calls[0][1].signal).toBe(signal);
  });
  it('keeps an unsupported combination as an error instead of a zero estimate', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, json: async () => ({ detail: { message: 'Season not covered' } }) }));
    await expect(predictCost({})).rejects.toThrow('Season not covered');
  });
});
