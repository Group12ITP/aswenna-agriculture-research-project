// @vitest-environment jsdom
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import L from 'leaflet';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import FieldSimulatorPage from './FieldSimulatorPage';
import SharedTruckPage from './SharedTruckPage';
import { simulateField } from '../../api/advisoryApi';

vi.hoisted(() => { SVGSVGElement.prototype.createSVGRect = () => ({}); });
vi.mock('../../api/advisoryApi', () => ({ simulateField: vi.fn(), predictHarvestSales: vi.fn() }));

let container, root, map;
L.Map.addInitHook(function () { map = this; });

const button = label => [...container.querySelectorAll('button')].find(item => item.textContent.trim() === label);
const click = label => act(async () => button(label).click());
const step = () => container.querySelector('[aria-current="step"]').textContent;

beforeEach(() => {
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });
  container = document.createElement('div');
  document.body.append(container);
  root = createRoot(container);
});

afterEach(async () => {
  await act(async () => root.unmount());
  container.remove();
  vi.unstubAllGlobals();
});

it('advances the truck planner after the market and both pickups are pinned on the map', async () => {
  await act(async () => root.render(<SharedTruckPage />));
  expect(button('Continue to loads and dates').disabled).toBe(true);
  await act(async () => map.fire('click', { latlng: L.latLng(6.87, 80.91) }));
  expect(container.querySelector('[role="alert"]').textContent).toContain('Zoom in');
  await act(async () => map.setView([6.87, 80.91], 15));
  await act(async () => map.fire('click', { latlng: L.latLng(6.87, 80.91) }));
  await act(async () => map.fire('click', { latlng: L.latLng(6.88, 80.92) }));
  expect(button('Continue to loads and dates').disabled).toBe(true);
  await click('Use map centre');
  expect(container.querySelectorAll('.planning-pin-row button')).toHaveLength(3);
  expect([...container.querySelectorAll('.planning-pin-row span')].map(node => node.textContent)).toEqual(['Pinned', 'Pinned', 'Pinned']);
  expect(button('Continue to loads and dates').disabled).toBe(false);
  await click('Continue to loads and dates');
  expect(step()).toContain('Loads and dates');
  expect(container.querySelectorAll('fieldset')).toHaveLength(2);
  await click('Back to locations');
  expect(button('Continue to loads and dates').disabled).toBe(false);
  expect(map.getZoom()).toBe(15);
});

it('shows one shared route for the three-farm demo', async () => {
  await act(async () => root.render(<SharedTruckPage />));
  await click('Load three-farm demo');
  await click('Compare delivery plans');
  expect(step()).toContain('Compare trips');
  expect(container.textContent).toContain('Delivery comparison');
  expect(container.querySelector('.planning-route-stops').children).toHaveLength(5);
  expect(container.querySelector('.planning-summary dd').textContent).toMatch(/^3 ·/);
  expect(container.querySelectorAll('.planning-summary dd')[1].textContent).toMatch(/^1 ·/);
});

it('pins full and shortened links and keeps a view-only link from replacing a pickup', async () => {
  const fetch = vi.fn(async () => ({ ok: true, json: async () => ({ url: 'https://www.google.com/maps/place/Farm/data=!3d6.88!4d80.92' }) }));
  vi.stubGlobal('fetch', fetch);
  await act(async () => root.render(<SharedTruckPage />));
  async function paste(url) {
    const input = container.querySelector('.planning-location-link input');
    await act(async () => {
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, url);
      input.dispatchEvent(new Event('input', { bubbles: true }));
    });
    await click('Pin from link');
  }
  await paste('https://maps.apple.com/?coordinate=6.87,80.91');
  expect(map.getCenter().lat).toBeCloseTo(6.87);
  expect(fetch).not.toHaveBeenCalled();
  await paste('https://www.google.com/maps/@6.1,80.1,16z');
  expect(container.querySelector('[role="alert"]').textContent).toContain('does not include readable coordinates');
  await paste('https://maps.app.goo.gl/example');
  expect(fetch).toHaveBeenCalledWith('/api/planning/map-link', expect.objectContaining({ body: '{"url":"https://maps.app.goo.gl/example"}' }));
  expect(map.getCenter().lat).toBeCloseTo(6.88);
  expect(container.querySelectorAll('.planning-pin-row')[1].textContent).toContain('Pinned');
  expect(container.querySelector('[role="status"]').textContent).toContain('Pickup 2');
});

it('shows actual spans and a 30 cm model and switches the simulated crop split to the map', async () => {
  simulateField.mockImplementation(async ({ acreage }) => {
    const plot = (crop, share) => ({ crop, area_acres: acreage * share, cash_cost_lkr: 10000, economic_cost_lkr: 12000 });
    return { original: [plot('Potato', 1)], split: [plot('Potato', 0.75), plot('Cabbage', 0.25)], cash_budget_lkr: 30000 };
  });
  await act(async () => root.render(<FieldSimulatorPage />));
  expect(button('Continue to crop and budget').disabled).toBe(true);
  await click('Load Badulla demo');
  expect(step()).toContain('Compare plans');
  expect(container.querySelector('svg[role="img"]').getAttribute('aria-label')).toContain('3D field');
  const [actual, tabletop, ratio] = [...container.querySelectorAll('.field-model dd')].map(node => node.textContent);
  expect(actual).toMatch(/^\d+\.\d+ × \d+\.\d+ m$/);
  expect(tabletop).toMatch(/^30 × \d+\.\d+ cm$/);
  expect(ratio).toMatch(/^1 : \d+\.\d+$/);
  expect(container.querySelectorAll('.field-model-plot')).toHaveLength(2);
  await click('Map view');
  expect(container.querySelector('.planning-map').getAttribute('aria-label')).toBe('Mapped crop allocation');
  await click('Single crop');
  await click('3D field');
  expect(container.querySelectorAll('.field-model-plot')).toHaveLength(1);
});
