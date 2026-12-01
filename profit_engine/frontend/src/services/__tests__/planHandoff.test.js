import { describe, it, expect, vi } from 'vitest';
import { prepareCalculatorPlan, openCalculatorFromJourney } from '../planHandoff';
import { useCostStore } from '../../state/costStore';
import { useCalculatorStore } from '../../state/calculatorStore';

const journey = { selectedCrop: 'Tomato', selectedDistrict: 'Badulla',
  selectedSeason: 'maha', selectedIrrigation: 'irrigated', acreage: 2 };

describe('Journey calculator handoff', () => {
  it('normalizes categories and preserves acreage without inventing a yield', () => {
    expect(prepareCalculatorPlan(journey).inputs).toEqual({ ...journey,
      selectedSeason: 'Maha', selectedIrrigation: 'Irrigated', customYield: '' });
  });

  it('preserves an uncovered district and prevents navigation', () => {
    const navigate = vi.fn();
    const before = useCalculatorStore.getState();
    expect(openCalculatorFromJourney({ ...journey, selectedDistrict: 'Jaffna' }, 'calculator', navigate).error).toBeTruthy();
    expect(navigate).not.toHaveBeenCalled();
    expect(useCalculatorStore.getState()).toBe(before);
  });

  it('clears stale calculator results and market quote when replacing a plan', () => {
    useCalculatorStore.setState({ liveData: { old: true }, customMarketPrice: '999', customYield: '123' });
    const navigate = vi.fn();
    openCalculatorFromJourney(journey, 'calculator', navigate);
    const state = useCalculatorStore.getState();
    expect(state.selectedCrop).toBe('Tomato');
    expect(state.acreage).toBe(2);
    expect(state.customMarketPrice).toBe('');
    expect(state.customYield).toBe('');
    expect(state.liveData).toBeNull();
    expect(navigate).toHaveBeenCalledWith('calculator');
  });

  it('opens cost estimator with the same plan and no stale cost result', () => {
    useCostStore.setState({ costResult: { old: true } });
    const navigate = vi.fn();
    openCalculatorFromJourney(journey, 'cost', navigate);
    expect(useCostStore.getState().selectedDistrict).toBe('Badulla');
    expect(useCostStore.getState().selectedSeason).toBe('Maha');
    expect(useCostStore.getState().costResult).toBeNull();
    expect(navigate).toHaveBeenCalledWith('cost');
  });

  it.each([0, -1, 11, NaN])('rejects unsupported acreage %s', acreage => {
    expect(prepareCalculatorPlan({ ...journey, acreage }).error).toBeTruthy();
  });
});
