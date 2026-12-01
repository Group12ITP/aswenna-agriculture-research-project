import { useState, useEffect, useRef, useCallback } from 'react';
import { so2Api } from '../api/so2Api';

export function useSimulation() {
  const [params, setParams] = useState({
    crop: 'Paddy',
    district: 'Kurunegala',
    season: 'Maha',
    irrigation: 'Irrigated',
    area_acres: 0.5,
    year: 2026,
    working_days: 14,
    model: 'tree',
    supplier: 'default',
  });

  const [overrides, setOverrides] = useState({});
  const [mlDefaults, setMlDefaults] = useState({});
  const [simulationData, setSimulationData] = useState(null);
  const [metadata, setMetadata] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Lifted UI state for Budget Check (UI only)
  const [budgetInput, setBudgetInput] = useState('150000');
  const [pmCostInput, setPmCostInput] = useState('');
  const [useSavedMaterial, setUseSavedMaterial] = useState(false);

  const abortControllerRef = useRef(null);
  const debounceTimerRef = useRef(null);

  // Initial metadata load
  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    async function init() {
      try {
        const metaData = await so2Api.getMetadata(controller.signal).catch(() => null);
        if (mounted && metaData) {
          setMetadata(metaData);
        }
      } catch (err) {
        console.warn('Initial setup failed:', err);
      }
    }

    init();
    return () => {
      mounted = false;
      controller.abort();
    };
  }, []);

  // Execute simulation (cancels previous stale in-flight request)
  const executeSimulation = useCallback(
    async (currentParams, currentOverrides) => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort(); // Cancel stale in-flight request
      }
      abortControllerRef.current = new AbortController();
      const signal = abortControllerRef.current.signal;

      setLoading(true);

      const payload = {
        crop: currentParams.crop,
        district: currentParams.district,
        season: currentParams.season,
        irrigation: currentParams.irrigation,
        area_acres: currentParams.area_acres,
        year: currentParams.year,
        working_days: currentParams.working_days,
        model: currentParams.model,
        supplier: currentParams.supplier,
      };

      if (currentOverrides.seed !== undefined) payload.seed_kg_total = currentOverrides.seed;
      if (currentOverrides.urea !== undefined) payload.urea_kg_total = currentOverrides.urea;
      if (currentOverrides.tsp !== undefined) payload.tsp_kg_total = currentOverrides.tsp;
      if (currentOverrides.mop !== undefined) payload.mop_kg_total = currentOverrides.mop;
      if (currentOverrides.labour !== undefined) payload.labour_days_total = currentOverrides.labour;
      if (currentOverrides.wage !== undefined) payload.wage_rate = currentOverrides.wage;

      try {
        const data = await so2Api.simulate(payload, signal);
        setSimulationData(data);
        setError(null);

        // Update ML defaults for items that are not overridden
        const applied = data.applied_quantities || {};
        const newDefaults = {};
        ['seed', 'urea', 'tsp', 'mop', 'labour', 'wage'].forEach((k) => {
          const apiKey = k === 'labour' ? 'labour_days' : k === 'wage' ? 'wage_rate' : `${k}_kg`;
          if (applied[apiKey]?.value === null || applied[apiKey]?.source === 'unavailable') {
            newDefaults[k] = null;
          } else if (applied[apiKey]?.source === 'ml_default' || applied[apiKey]?.value !== undefined) {
            newDefaults[k] = applied[apiKey].value;
          }
        });
        setMlDefaults((prev) => ({ ...prev, ...newDefaults }));
      } catch (err) {
        if (err.name === 'AbortError') return; // Expected cancellation
        console.error('Simulation error:', err);
        setError(err.message || 'Failed to simulate. Displaying last valid estimate.');
      } finally {
        setLoading(false);
      }
    },
    []
  );

  // Trigger debounced simulation (300 ms)
  const triggerDebounced = useCallback(
    (newParams, newOverrides) => {
      if (debounceTimerRef.current) {
        clearTimeout(debounceTimerRef.current);
      }
      setLoading(true);
      debounceTimerRef.current = setTimeout(() => {
        executeSimulation(newParams, newOverrides);
      }, 300);
    },
    [executeSimulation]
  );

  // Run on mount or when params change
  useEffect(() => {
    executeSimulation(params, overrides);
    return () => {
      if (abortControllerRef.current) abortControllerRef.current.abort();
      if (debounceTimerRef.current) clearTimeout(debounceTimerRef.current);
    };
  }, [params.crop, params.district, params.season, params.irrigation, params.year, params.model]);

  const updateParam = (key, value) => {
    const updated = { ...params, [key]: value };
    setParams(updated);
    triggerDebounced(updated, overrides);
  };

  const updateFieldSize = (acres) => {
    const updated = { ...params, area_acres: parseFloat(acres) || 0.5 };
    setParams(updated);
    triggerDebounced(updated, overrides);
  };

  const setOverride = (key, value) => {
    const updated = { ...overrides, [key]: parseFloat(value) };
    setOverrides(updated);
    triggerDebounced(params, updated);
  };

  const resetOverride = (key) => {
    const updated = { ...overrides };
    delete updated[key];
    setOverrides(updated);
    triggerDebounced(params, updated);
  };

  const resetAllOverrides = () => {
    setOverrides({});
    triggerDebounced(params, {});
  };

  const selectModel = (model) => {
    const updated = { ...params, model };
    setParams(updated);
    executeSimulation(updated, overrides);
  };

  const loadScenario = (scenario) => {
    if (!scenario) return;
    const updatedParams = {
      ...params,
      crop: scenario.crop || params.crop,
      district: scenario.district || params.district,
      season: scenario.season || params.season,
      irrigation: scenario.irrigation || params.irrigation,
      area_acres: scenario.area_acres != null ? scenario.area_acres : params.area_acres,
      year: scenario.year != null ? scenario.year : params.year,
    };
    const updatedOverrides = {};
    if (scenario.seed != null) updatedOverrides.seed = scenario.seed;
    if (scenario.urea != null) updatedOverrides.urea = scenario.urea;
    if (scenario.tsp != null) updatedOverrides.tsp = scenario.tsp;
    if (scenario.mop != null) updatedOverrides.mop = scenario.mop;
    if (scenario.labour != null) updatedOverrides.labour = scenario.labour;
    if (scenario.wage != null) updatedOverrides.wage = scenario.wage;

    setParams(updatedParams);
    setOverrides(updatedOverrides);
    executeSimulation(updatedParams, updatedOverrides);
  };

  return {
    params,
    setParams,
    updateParam,
    updateFieldSize,
    overrides,
    mlDefaults,
    setOverride,
    resetOverride,
    resetAllOverrides,
    selectModel,
    loadScenario,
    simulationData,
    metadata,
    loading,
    error,
    clearError: () => setError(null),
    budgetInput,
    setBudgetInput,
    pmCostInput,
    setPmCostInput,
    useSavedMaterial,
    setUseSavedMaterial,
  };
}

