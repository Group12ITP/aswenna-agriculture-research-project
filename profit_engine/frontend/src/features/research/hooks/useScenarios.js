import { useState, useEffect, useCallback } from 'react';
import {
  MAX_SCENARIOS,
  buildSnapshot,
  loadStoredScenarios,
  saveStoredScenarios,
} from '../utils/scenarios';

export function useScenarios() {
  const [scenarios, setScenarios] = useState([]);
  const [isStorageAvailable, setIsStorageAvailable] = useState(true);

  // Load from localStorage on mount
  useEffect(() => {
    const { list, isStorageAvailable: available } = loadStoredScenarios();
    setScenarios(list);
    setIsStorageAvailable(available);
  }, []);

  const saveScenario = useCallback(
    (name, notes, params, quantities, simulationData) => {
      if (scenarios.length >= MAX_SCENARIOS) {
        return {
          success: false,
          error: `Scenario limit reached (max ${MAX_SCENARIOS}). Please delete a scenario first.`,
        };
      }

      const snapshot = buildSnapshot(name, notes, params, quantities, simulationData);
      const updated = [...scenarios, snapshot];

      setScenarios(updated);
      const ok = saveStoredScenarios(updated);
      if (!ok) {
        setIsStorageAvailable(false);
      }

      return { success: true, scenario: snapshot };
    },
    [scenarios]
  );

  const deleteScenario = useCallback(
    (id) => {
      const updated = scenarios.filter((s) => s.id !== id);
      setScenarios(updated);
      const ok = saveStoredScenarios(updated);
      if (!ok) setIsStorageAvailable(false);
    },
    [scenarios]
  );

  const clearAllScenarios = useCallback(() => {
    setScenarios([]);
    const ok = saveStoredScenarios([]);
    if (!ok) setIsStorageAvailable(false);
  }, []);

  return {
    scenarios,
    isStorageAvailable,
    storageNotice: !isStorageAvailable ? 'Scenarios are kept in this browser only' : null,
    canSave: scenarios.length < MAX_SCENARIOS,
    maxScenarios: MAX_SCENARIOS,
    saveScenario,
    deleteScenario,
    clearAllScenarios,
  };
}
