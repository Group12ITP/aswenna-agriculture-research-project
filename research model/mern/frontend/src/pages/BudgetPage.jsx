import React, { useState } from 'react';
import ProfileBanner from '../components/ProfileBanner';
import ProfileModal from '../components/ProfileModal';
import BudgetCheckCard from '../components/BudgetCheckCard';
import BudgetComparisonChart from '../components/charts/BudgetComparisonChart';
import { checkBudget, computeCoverageTier } from '../utils/budget';
import { getPlantingMaterialConfig } from '../config/cropConfig';

export default function BudgetPage({ simulationHook }) {
  const {
    params,
    setParams,
    simulationData,
    overrides,
    metadata,
    budgetInput,
    setBudgetInput,
    pmCostInput,
    setPmCostInput,
    useSavedMaterial,
    setUseSavedMaterial,
  } = simulationHook;

  const [isEditModalOpen, setIsEditModalOpen] = useState(false);

  const crop = params.crop || 'Paddy';
  const coverage = computeCoverageTier(crop, metadata);
  const userBudget = parseFloat(budgetInput) || 0;
  const pmConfig = getPlantingMaterialConfig(crop);

  const budgetResult = simulationData
    ? checkBudget(simulationData, userBudget, {
        crop,
        metadata,
        plantingMaterial: {
          costRs: pmCostInput,
          useSaved: useSavedMaterial,
          label: pmConfig.label,
          type: pmConfig.type,
        },
      })
    : null;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Profile Context Banner */}
      <ProfileBanner
        params={params}
        onOpenEditModal={() => setIsEditModalOpen(true)}
      />

      {/* Budget Comparison Range Chart */}
      <BudgetComparisonChart
        budgetRs={userBudget}
        budgetResult={budgetResult}
        tier={coverage.tier}
        isCannotConfirm={budgetResult?.cannot_confirm || coverage.tier === 3}
        missingDetails={coverage.missingDetails || []}
      />

      {/* Existing Full Budget Check Card */}
      <BudgetCheckCard
        simulationData={simulationData}
        crop={crop}
        params={params}
        overrides={overrides}
        metadata={metadata}
        budgetInput={budgetInput}
        setBudgetInput={setBudgetInput}
        pmCostInput={pmCostInput}
        setPmCostInput={setPmCostInput}
        useSavedMaterial={useSavedMaterial}
        setUseSavedMaterial={setUseSavedMaterial}
      />

      {/* Profile Modal */}
      <ProfileModal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        params={params}
        onSave={(newParams) => setParams(newParams)}
        metadata={metadata}
      />
    </div>
  );
}
