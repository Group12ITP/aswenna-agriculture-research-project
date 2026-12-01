import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import SimulationPage from './pages/SimulationPage';
import BudgetPage from './pages/BudgetPage';
import LeafCheckPage from './pages/LeafCheckPage';
import ComparePage from './pages/ComparePage';
import InsightsPage from './pages/InsightsPage';
import { useSimulation } from './hooks/useSimulation';
import { useScenarios } from './hooks/useScenarios';

export default function App() {
  const simulationHook = useSimulation();
  const scenariosHook = useScenarios();

  return (
    <Layout
      error={simulationHook.error}
      onClearError={simulationHook.clearError}
    >
      <Routes>
        <Route
          path="/simulation"
          element={
            <SimulationPage
              simulationHook={simulationHook}
              scenariosHook={scenariosHook}
            />
          }
        />
        <Route
          path="/budget"
          element={<BudgetPage simulationHook={simulationHook} />}
        />
        <Route
          path="/leaf-check"
          element={<LeafCheckPage simulationHook={simulationHook} />}
        />
        <Route
          path="/compare"
          element={
            <ComparePage
              simulationHook={simulationHook}
              scenariosHook={scenariosHook}
            />
          }
        />
        <Route
          path="/insights"
          element={<InsightsPage simulationHook={simulationHook} />}
        />
        <Route path="/bulk-discount" element={<Navigate to="/simulation" replace />} />
        <Route path="/" element={<Navigate to="/simulation" replace />} />
        <Route path="*" element={<Navigate to="/simulation" replace />} />
      </Routes>
    </Layout>
  );
}
