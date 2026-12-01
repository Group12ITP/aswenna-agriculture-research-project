import { describe, it, expect } from 'vitest';
import { createStore } from 'zustand/vanilla';
import { attachSavedPlan, clearSavedPlans, selectPlanInputs, getPlanStorageStatus } from '../savedPlans';

const makeStorage = () => {
  const data = new Map();
  return { getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, value),
    removeItem: key => data.delete(key), data };
};

describe('Saved planning inputs', () => {
  it('restores inputs and progress while keeping results and quotes temporary', () => {
    const storage = makeStorage();
    const first = createStore(() => ({ selectedCrop: 'Tomato', acreage: 1, currentStep: 1 }));
    const stop = attachSavedPlan(first, 'calculator', () => storage);
    first.setState({ acreage: 2, currentStep: 4, liveData: { profit: 999 }, customMarketPrice: '900', userLocation: { lat: 7 } });
    stop();
    const second = createStore(() => ({ acreage: 1, liveData: null, customMarketPrice: '' }));
    attachSavedPlan(second, 'calculator', () => storage);
    expect(second.getState()).toMatchObject({ acreage: 2, currentStep: 4, liveData: null, customMarketPrice: '' });
    expect(second.getState().userLocation).toBeUndefined();
    expect(JSON.stringify([...storage.data.values()])).not.toContain('profit');
  });

  it('rejects invalid numbers, stages, categories, and impossible dates', () => {
    expect(selectPlanInputs('journey', { acreage: -2, currentStage: 99, selectedSeason: 'unknown',
      plantingDate: '2026-02-31', completedStages: [1, 99] })).toEqual({});
  });

  it('recovers from malformed saved JSON and unsupported versions', () => {
    const storage = makeStorage();
    storage.setItem('aswenna.plan.v1.cost', '{bad');
    const store = createStore(() => ({ acreage: 1 }));
    expect(() => attachSavedPlan(store, 'cost', () => storage)).not.toThrow();
    store.setState({ acreage: 2 });
    expect(JSON.parse(storage.getItem('aswenna.plan.v1.cost')).inputs.acreage).toBe(2);
    storage.setItem('aswenna.plan.v1.cost', JSON.stringify({ version: 99, inputs: { acreage: 9 } }));
    const next = createStore(() => ({ acreage: 1 }));
    attachSavedPlan(next, 'cost', () => storage);
    expect(next.getState().acreage).toBe(1);
  });

  it('keeps editing possible when browser storage is blocked', () => {
    const store = createStore(() => ({ acreage: 1 }));
    attachSavedPlan(store, 'cost', () => { throw new Error('blocked'); });
    expect(() => store.setState({ acreage: 2 })).not.toThrow();
    expect(store.getState().acreage).toBe(2);
    expect(getPlanStorageStatus()).toBe('unavailable');
  });

  it('clears only application plan keys and saves again after future edits', () => {
    const storage = makeStorage();
    const store = createStore(() => ({ acreage: 1 }));
    attachSavedPlan(store, 'cost', () => storage);
    store.setState({ acreage: 2 });
    storage.setItem('unrelated', 'keep');
    clearSavedPlans(() => storage);
    expect(storage.getItem('aswenna.plan.v1.cost')).toBeNull();
    expect(storage.getItem('unrelated')).toBe('keep');
    expect(store.getState().acreage).toBe(2);
    store.setState({ acreage: 3 });
    expect(storage.getItem('aswenna.plan.v1.cost')).not.toBeNull();
  });
});
