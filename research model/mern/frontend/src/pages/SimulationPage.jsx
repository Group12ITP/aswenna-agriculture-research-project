import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import ProfileBanner from '../components/ProfileBanner';
import ProfileModal from '../components/ProfileModal';
import ModelSelector from '../components/ModelSelector';
import WarningBanner from '../components/WarningBanner';
import SliderCard from '../components/SliderCard';
import LiveCost from '../components/LiveCost';
import CostDonut from '../components/CostDonut';
import OptimizationFeedback from '../components/OptimizationFeedback';
import SaveScenarioModal from '../components/SaveScenarioModal';
import CostBreakdownChart from '../components/charts/CostBreakdownChart';
import QuantityRangeWhiskerChart from '../components/charts/QuantityRangeWhiskerChart';
import { fmtRs } from '../utils/format';
import { checkBudget } from '../utils/budget';
import { useT } from '../i18n/LanguageContext';

export default function SimulationPage({ simulationHook, scenariosHook }) {
  const navigate = useNavigate();
  const { t } = useT();
  const {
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
    simulationData,
    metadata,
    loading,
    budgetInput,
  } = simulationHook;

  const { scenarios = [], saveScenario, canSave = true, storageNotice } = scenariosHook || {};

  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [isSaveModalOpen, setIsSaveModalOpen] = useState(false);
  const [isNutrientsOpen, setIsNutrientsOpen] = useState(true);
  const [baselineTotal, setBaselineTotal] = useState(null);

  const pricing = simulationData?.pricing;
  const pred = simulationData?.prediction;
  const predWarnings = pred?.warnings || [];
  const cropNotice = params.crop !== 'Paddy' ? [t('sim.experimental_crop_notice')] : [];
  const modelUsed = simulationData?.model_used || pred?.model_used;
  const ranges = simulationData?.slider_ranges || {};

  // Track baseline total when no overrides are active
  const currentTotal = pricing?.inputs_expenditure_total_rs || 0;
  useEffect(() => {
    if (Object.keys(overrides).length === 0 && currentTotal > 0) {
      setBaselineTotal(currentTotal);
    }
  }, [overrides, currentTotal]);

  // Compute delta change vs baseline
  let deltaInfo = null;
  if (baselineTotal && Object.keys(overrides).length > 0) {
    const diff = currentTotal - baselineTotal;
    const diffPct = baselineTotal > 0 ? (diff / baselineTotal) * 100 : 0;
    const sign = diff > 0 ? '+' : (diff < 0 ? '-' : '');
    deltaInfo = {
      hasOverrides: true,
      diff,
      diffPct,
      text: t('sim.delta_vs_plan', {
        sign,
        diff: fmtRs(Math.abs(diff), 0),
        diffPct: diffPct.toFixed(1),
      }),
    };
  }

  // Active values (override takes precedence over ML default; null if unavailable)
  const seedVal = overrides.seed !== undefined ? overrides.seed : (mlDefaults.seed ?? null);
  const ureaVal = overrides.urea !== undefined ? overrides.urea : (mlDefaults.urea ?? null);
  const tspVal = overrides.tsp !== undefined ? overrides.tsp : (mlDefaults.tsp ?? null);
  const mopVal = overrides.mop !== undefined ? overrides.mop : (mlDefaults.mop ?? null);
  const labourVal = overrides.labour !== undefined ? overrides.labour : (mlDefaults.labour ?? null);
  const wageVal = overrides.wage !== undefined ? overrides.wage : (mlDefaults.wage ?? null);
  const workersNeeded = pricing?.labour?.workers_needed != null ? pricing.labour.workers_needed : '-';

  const wageBasis = simulationData?.wage_basis;
  const wagePred = simulationData?.wage_prediction;
  let combinedWageNote = null;
  if (wageBasis) {
    const parts = [];
    const seasonLabel = wageBasis.latest_season ? t('season.' + wageBasis.latest_season, wageBasis.latest_season) : '';
    if (wageBasis.record_after_period) {
      parts.push(t('sim.wage_note_after_period', { year: wageBasis.latest_year, season: seasonLabel }));
    } else if (wageBasis.elapsed_months != null) {
      parts.push(t('sim.wage_note_months', { year: wageBasis.latest_year, season: seasonLabel, months: wageBasis.elapsed_months }));
    } else {
      parts.push(t('sim.wage_note_years', { year: wageBasis.latest_year, season: seasonLabel, years: wageBasis.gap_years }));
    }

    if (wageBasis.coverage) {
      parts.push(t('sim.wage_note_coverage', {
        bin: wageBasis.coverage.name,
        coverage: wageBasis.coverage.coverage,
        n: wageBasis.coverage.N,
        nominal: wageBasis.coverage.nominal || '90%',
      }));
    }

    if (wagePred?.is_extrapolation && wagePred.extrapolation_label) {
      parts.push(wagePred.extrapolation_label);
    }

    combinedWageNote = parts.join(' ');
  }

  const effectiveWarnings = [
    ...cropNotice.filter((n) => !predWarnings.includes(n)),
    ...predWarnings,
    ...(combinedWageNote ? [combinedWageNote] : []),
  ];

  // Budget Verdict Chip computation (for paddy only; other crops show "Open Budget Check")
  const isPaddy = params.crop && String(params.crop).trim().toLowerCase() === 'paddy';
  const userBudget = parseFloat(budgetInput) || 0;
  let budgetChip = null;

  if (isPaddy) {
    if (userBudget > 0 && simulationData) {
      const budgetResult = checkBudget(simulationData, userBudget, { crop: 'Paddy', metadata });
      let chipText = t('kpi.chip_fits');
      let chipClass = 'kpi-chip-success';
      if (budgetResult?.status === 'fits') {
        chipText = t('kpi.chip_fits_comfortably');
        chipClass = 'kpi-chip-success';
      } else if (budgetResult?.status === 'likely_fits') {
        chipText = t('kpi.chip_fits_within_range');
        chipClass = 'kpi-chip-success';
      } else if (budgetResult?.status === 'exceeds') {
        chipText = t('kpi.chip_shortfall', { amount: fmtRs(budgetResult.shortfall_point || 0, 0) });
        chipClass = 'kpi-chip-warn';
      }
      budgetChip = (
        <button
          type="button"
          className={`kpi-verdict-chip ${chipClass}`}
          onClick={() => navigate('/budget')}
          title={t('kpi.chip_open_title')}
        >
          <span>{chipText}</span>
          <span className="chip-arrow">→</span>
        </button>
      );
    } else {
      budgetChip = (
        <button
          type="button"
          className="kpi-verdict-chip kpi-chip-neutral"
          onClick={() => navigate('/budget')}
          title={t('kpi.chip_open_title')}
        >
          <span>{t('kpi.chip_check_budget')}</span>
          <span className="chip-arrow">→</span>
        </button>
      );
    }
  } else {
    budgetChip = (
      <button
        type="button"
        className="kpi-verdict-chip kpi-chip-neutral"
        onClick={() => navigate('/budget')}
        title={t('kpi.chip_open_title')}
      >
        <span>{t('kpi.chip_open_budget_check')}</span>
        <span className="chip-arrow">→</span>
      </button>
    );
  }

  const expRange = pricing?.expenditure_range_rs;
  const rangeStr = expRange && expRange.low != null && expRange.high != null
    ? `${fmtRs(expRange.low, 0)} – ${fmtRs(expRange.high, 0)}`
    : t('sim.no_data');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {/* Permanent note */}
      <div className="permanent-note">
        {t('sim.permanent_note')}
      </div>

      {/* Profile Context Banner */}
      <ProfileBanner
        params={params}
        onOpenEditModal={() => setIsEditModalOpen(true)}
      />

      {/* Model Selector Strip */}
      <ModelSelector
        currentModel={params.model}
        modelUsed={modelUsed}
        modelScope={pred?.model_scope || params.crop}
        onSelectModel={selectModel}
      />

      {/* Warnings & Notices */}
      <WarningBanner warnings={effectiveWarnings} />

      {/* Top KPI Strip */}
      <section className="kpi-strip-container">
        <div className="kpi-card">
          <span className="kpi-card-label">{t('kpi.total_cost')}</span>
          <span className="kpi-card-value text-emerald">{fmtRs(currentTotal, 0)}</span>
          <span className="kpi-card-sub">{t('kpi.per_acre', { area: params.area_acres || 0.5 })}</span>
        </div>

        <div className="kpi-card">
          <span className="kpi-card-label">{t('kpi.range_title')}</span>
          <span className="kpi-card-value">{rangeStr}</span>
          <span className="kpi-card-sub">{t('kpi.range_sub')}</span>
        </div>

        <div className="kpi-card">
          <span className="kpi-card-label">{t('kpi.workers_needed')}</span>
          <span className="kpi-card-value" id="val-workers-needed">{workersNeeded}</span>
          <span className="kpi-card-sub">{t('kpi.working_days_sub', { days: params.working_days || 14 })}</span>
        </div>

        <div className="kpi-card kpi-chip-card">
          <span className="kpi-card-label">{t('kpi.budget_check')}</span>
          <div style={{ marginTop: '0.35rem' }}>
            {budgetChip}
          </div>
          <span className="kpi-card-sub">{t('kpi.budget_check_sub')}</span>
        </div>
      </section>

      {/* Section 1: Simulation Setup Sliders */}
      <section className="section-box">
        <div className="section-header">
          <div className="section-title-wrap">
            <span className="section-badge-num">1</span>
            <h2 className="section-title">{t('sim.sec1_title')}</h2>
          </div>
          <button
            className="btn-section-reset"
            onClick={resetAllOverrides}
            title={t('sim.reset_title')}
          >
            <svg width="15" height="15" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            {t('sim.reset_btn')}
          </button>
        </div>
        <div style={{ fontSize: '0.82rem', color: '#64748b', fontStyle: 'italic', marginBottom: '0.85rem' }}>
          {t('sim.sec1_sub')}
        </div>

        {/* Primary Row 1 Sliders */}
        <div className="cards-grid-3">
          {/* Seed Quantity */}
          <SliderCard
            id="seed"
            title={t('slider.seed_title')}
            value={seedVal}
            unit={t('slider.kg_unit')}
            min={ranges.seed?.min || 5}
            max={ranges.seed?.max || 120}
            step={ranges.seed?.step || 1}
            isOverridden={overrides.seed !== undefined}
            onDrag={(val) => setOverride('seed', val)}
            onReset={() => resetOverride('seed')}
            icon={
              <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z" />
              </svg>
            }
          />

          {/* Field Area */}
          <SliderCard
            id="area"
            title={t('slider.area_title')}
            value={params.area_acres}
            unit={t('slider.acres_unit')}
            min={0.1}
            max={5.0}
            step={0.1}
            showReset={false}
            statusLabel={t('slider.field_area_tag')}
            onDrag={(val) => updateFieldSize(val)}
            icon={
              <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z" />
              </svg>
            }
          />

          {/* Labour days */}
          <SliderCard
            id="labour"
            title={t('slider.labour_title')}
            value={labourVal}
            unit={t('slider.days_unit')}
            min={ranges.labour?.min || 1}
            max={ranges.labour?.max || 100}
            step={ranges.labour?.step || 0.5}
            isOverridden={overrides.labour !== undefined}
            onDrag={(val) => setOverride('labour', val)}
            onReset={() => resetOverride('labour')}
            icon={
              <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            }
          >
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', paddingTop: '0.45rem', marginTop: '0.2rem', borderTop: '1px dashed var(--border-card)', fontSize: '0.84rem' }}>
              <span style={{ color: 'var(--text-muted)' }}>
                {t('slider.workers_needed_inline')} <strong style={{ color: 'var(--text-dark)' }}>{workersNeeded}</strong>
                <span style={{ fontSize: '0.78rem', marginLeft: '5px' }}>{t('slider.available_working_days', { days: params.working_days || 14 })}</span>
              </span>
              <div className="tooltip-container" title={t('slider.labour_tooltip')}>
                <div className="tooltip-icon" style={{ cursor: 'help' }}>i</div>
                <div className="tooltip-box">
                  {t('slider.labour_tooltip')}
                </div>
              </div>
            </div>
          </SliderCard>
        </div>

        {/* Collapsible Nutrients / Overrides Drawer */}
        <div
          className="collapsible-toggle-bar"
          onClick={() => setIsNutrientsOpen(!isNutrientsOpen)}
        >
          <span>{t('sim.nutrients_drawer_title')}</span>
          <span>{isNutrientsOpen ? '▲' : '▼'}</span>
        </div>

        {isNutrientsOpen && (
          <div className="cards-grid-3">
            <SliderCard
              id="urea"
              title={t('slider.urea_title')}
              value={ureaVal}
              unit={t('slider.kg_unit')}
              min={ranges.urea?.min || 5}
              max={ranges.urea?.max || 300}
              step={ranges.urea?.step || 1}
              isOverridden={overrides.urea !== undefined}
              onDrag={(val) => setOverride('urea', val)}
              onReset={() => resetOverride('urea')}
              icon={
                <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                </svg>
              }
            />

            <SliderCard
              id="tsp"
              title={t('slider.tsp_title')}
              value={tspVal}
              unit={t('slider.kg_unit')}
              min={ranges.tsp?.min || 2}
              max={ranges.tsp?.max || 150}
              step={ranges.tsp?.step || 1}
              isOverridden={overrides.tsp !== undefined}
              onDrag={(val) => setOverride('tsp', val)}
              onReset={() => resetOverride('tsp')}
              icon={
                <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                </svg>
              }
            />

            <SliderCard
              id="mop"
              title={t('slider.mop_title')}
              value={mopVal}
              unit={t('slider.kg_unit')}
              min={ranges.mop?.min || 2}
              max={ranges.mop?.max || 150}
              step={ranges.mop?.step || 1}
              isOverridden={overrides.mop !== undefined}
              onDrag={(val) => setOverride('mop', val)}
              onReset={() => resetOverride('mop')}
              icon={
                <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19.428 15.428a2 2 0 00-1.022-.547l-2.387-.477a6 6 0 00-3.86.517l-.318.158a6 6 0 01-3.86.517L6.05 15.21a2 2 0 00-1.806.547M8 4h8l-1 1v5.172a2 2 0 00.586 1.414l5 5c1.26 1.26.367 3.414-1.415 3.414H4.828c-1.782 0-2.674-2.154-1.414-3.414l5-5A2 2 0 009 10.172V5L8 4z" />
                </svg>
              }
            />

            <SliderCard
              id="wage"
              title={t('slider.wage_title')}
              value={wageVal}
              unit={t('slider.rs_per_day_unit')}
              min={1000}
              max={5000}
              step={50}
              isOverridden={overrides.wage !== undefined}
              onDrag={(val) => setOverride('wage', val)}
              onReset={() => resetOverride('wage')}
              icon={
                <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              }
            />
          </div>
        )}
      </section>

      {/* Section 2: Live Cost & Section 3: Optimization Feedback */}
      <div className="analysis-row">
        {/* Section 2: Live Cost Analysis */}
        <section className="section-box">
          <div className="section-header" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', minHeight: '42px' }}>
            <div className="section-title-wrap">
              <span className="section-badge-num">2</span>
              <h2 className="section-title">{t('sim.sec2_title')}</h2>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
              <button
                type="button"
                onClick={() => setIsSaveModalOpen(true)}
                style={{
                  padding: '0.45rem 0.85rem',
                  fontSize: '0.82rem',
                  fontWeight: 700,
                  color: '#ffffff',
                  background: canSave ? '#059669' : '#64748b',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.35rem',
                  boxShadow: '0 1px 2px rgba(0,0,0,0.05)',
                }}
              >
                {scenarios.length > 0 ? t('sim.save_scenario_count', { count: scenarios.length }) : t('sim.save_scenario')}
              </button>

              <button
                type="button"
                onClick={() => navigate('/compare')}
                style={{
                  padding: '0.45rem 0.85rem',
                  fontSize: '0.82rem',
                  fontWeight: 700,
                  color: '#0284c7',
                  background: '#f0f9ff',
                  border: '1px solid #bae6fd',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.35rem',
                }}
              >
                {t('sim.compare_strategies')}
              </button>
            </div>
          </div>

          <div className="live-cost-cards-grid">
            <LiveCost
              pricing={pricing}
              crop={params.crop}
              areaAcres={params.area_acres}
              loading={loading}
              history={simulationData?.history}
              isPlaceholderPrices={simulationData?.is_placeholder_prices}
              delta={deltaInfo}
            />
            <CostDonut
              pricing={pricing}
              areaAcres={params.area_acres}
              isPlaceholderPrices={simulationData?.is_placeholder_prices}
            />
          </div>
        </section>

        {/* Section 3: Workforce */}
        <section className="section-box">
          <div className="section-header" style={{ display: 'flex', alignItems: 'center', minHeight: '42px' }}>
            <div className="section-title-wrap">
              <span className="section-badge-num">3</span>
              <h2 className="section-title">{t('sim.sec3_title')}</h2>
            </div>
          </div>

          <OptimizationFeedback
            pricing={pricing}
            workingDays={params.working_days}
          />
        </section>
      </div>

      {/* Visual Charts Section */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
        {/* Chart A: Cost Breakdown (Donut + Stacked Bar) */}
        <CostBreakdownChart
          pricing={pricing}
          isPlaceholderPrices={simulationData?.is_placeholder_prices}
        />

        {/* Chart B: Quantity vs Typical Survey Range */}
        <QuantityRangeWhiskerChart
          appliedQuantities={simulationData?.applied_quantities}
          sliderRanges={ranges}
          mlDefaults={mlDefaults}
          isFallback={Boolean(ranges?.used_fallback || simulationData?.history?.used_fallback)}
        />
      </div>

      {/* Edit Profile Modal */}
      <ProfileModal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        params={params}
        onSave={(newParams) => setParams(newParams)}
        metadata={metadata}
      />

      {/* Save Scenario Modal */}
      <SaveScenarioModal
        isOpen={isSaveModalOpen}
        onClose={() => setIsSaveModalOpen(false)}
        onSave={(name, notes) => {
          if (saveScenario) {
            return saveScenario(
              name,
              notes,
              params,
              {
                seed: seedVal,
                urea: ureaVal,
                tsp: tspVal,
                mop: mopVal,
                labour: labourVal,
                wage: wageVal,
              },
              simulationData
            );
          }
        }}
        params={params}
        quantities={{
          seed: seedVal,
          labour: labourVal,
        }}
        totalCost={currentTotal}
        workersNeeded={workersNeeded}
        range={pricing?.expenditure_range_rs}
        canSave={canSave}
        storageNotice={storageNotice}
      />
    </div>
  );
}
