import { describe, expect, it } from 'vitest';
import { area } from '@turf/area';
import { fieldGeoJSON } from '../fieldSize/fieldGeometry';
import { layoutPlots } from './fieldLayout';
import { planTruckTrips, truckDemoDistances } from './truckPlanning';

it('draws the requested fractions inside a concave field, even where the cut crosses several edges', () => {
  const field = fieldGeoJSON([
    [7, 80], [7, 80.002], [7.0005, 80.002], [7.0005, 80.0005],
    [7.0015, 80.0005], [7.0015, 80.002], [7.002, 80.002], [7.002, 80],
  ]);
  const plots = layoutPlots(field, [0.3, 0.7].map(share => ({
    area_acres: share * field.properties.area_acres,
  })));
  expect(area(plots[0].geometry) / area(field)).toBeCloseTo(0.3, 5);
  expect(area(plots[1].geometry) / area(field)).toBeCloseTo(0.7, 5);
});

describe('truck matching', () => {
  const loads = [280, 260, 310].map(kg => ({ kg, start: '2026-11-20', end: '2026-11-25' }));
  const inputs = { loads, distances: truckDemoDistances, capacity: 1000, costPerKm: 315 / 17 + 8, fee: 600, maxPickupKm: 10 };

  it('consolidates three trips into one and attributes exactly the shared cost', () => {
    const plan = planTruckTrips(inputs);
    expect(plan.soloTrips).toBe(3);
    expect(plan.trips).toBe(1);
    expect(plan.groups[0].order).toEqual([2, 1, 0]);
    expect(plan.groups[0].shares.reduce((total, item) => total + item.share, 0)).toBe(plan.cost);
    expect(plan.groups[0].shares.every(item => item.share < item.solo)).toBe(true);
  });

  it('keeps unmatched pickups separate when capacity, harvest dates or road distance rule out a group', () => {
    expect(planTruckTrips({ ...inputs, capacity: 400 }).trips).toBe(3);
    expect(planTruckTrips({ ...inputs, maxPickupKm: 1 }).trips).toBe(3);
    expect(planTruckTrips({ ...inputs, loads: [{ ...loads[0], start: '2026-12-01', end: '2026-12-05' }, ...loads.slice(1)] }).trips).toBe(2);
  });
});
