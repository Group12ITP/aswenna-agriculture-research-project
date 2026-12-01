import React, { useState, useEffect, useRef } from 'react';
import { checkBudget } from '../utils/budget';
import { fmtRs } from '../utils/format';
import { so2Api } from '../api/so2Api';
import { getPlantingMaterialConfig } from '../config/cropConfig';
import { useT } from '../i18n/LanguageContext';

export default function BudgetCheckCard({
  simulationData,
  crop,
  params = {},
  overrides = {},
  metadata = null,
  budgetInput: liftedBudgetInput,
  setBudgetInput: liftedSetBudgetInput,
  pmCostInput: liftedPmCostInput,
  setPmCostInput: liftedSetPmCostInput,
  useSavedMaterial: liftedUseSavedMaterial,
  setUseSavedMaterial: liftedSetUseSavedMaterial,
}) {
  const { t, lang } = useT();
  const [localBudgetInput, setLocalBudgetInput] = useState('150000');
  const [localPmCostInput, setLocalPmCostInput] = useState('');
  const [localUseSavedMaterial, setLocalUseSavedMaterial] = useState(false);

  const budgetInput = liftedBudgetInput !== undefined ? liftedBudgetInput : localBudgetInput;
  const setBudgetInput = liftedSetBudgetInput || setLocalBudgetInput;
  const pmCostInput = liftedPmCostInput !== undefined ? liftedPmCostInput : localPmCostInput;
  const setPmCostInput = liftedSetPmCostInput || setLocalPmCostInput;
  const useSavedMaterial = liftedUseSavedMaterial !== undefined ? liftedUseSavedMaterial : localUseSavedMaterial;
  const setUseSavedMaterial = liftedSetUseSavedMaterial || setLocalUseSavedMaterial;

  const [nonPaddySimData, setNonPaddySimData] = useState(null);
  const [loadingNonPaddy, setLoadingNonPaddy] = useState(false);

  const isPaddy = crop && String(crop).trim().toLowerCase() === 'paddy';
  const pmConfig = getPlantingMaterialConfig(crop);
  const abortControllerRef = useRef(null);

  // For non-paddy crops, execute a separate budget-only /simulate call with seed_kg_total=0
  useEffect(() => {
    if (isPaddy) {
      setNonPaddySimData(null);
      return;
    }

    if (!params.crop) return;

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    abortControllerRef.current = new AbortController();
    const signal = abortControllerRef.current.signal;

    setLoadingNonPaddy(true);

    const payload = {
      crop: params.crop,
      district: params.district,
      season: params.season,
      irrigation: params.irrigation,
      area_acres: params.area_acres,
      year: params.year,
      working_days: params.working_days,
      model: params.model,
      supplier: params.supplier,
      seed_kg_total: 0, // Budget check excludes seed for non-paddy
    };

    if (overrides.urea !== undefined) payload.urea_kg_total = overrides.urea;
    if (overrides.tsp !== undefined) payload.tsp_kg_total = overrides.tsp;
    if (overrides.mop !== undefined) payload.mop_kg_total = overrides.mop;
    if (overrides.labour !== undefined) payload.labour_days_total = overrides.labour;
    if (overrides.wage !== undefined) payload.wage_rate = overrides.wage;

    so2Api
      .simulate(payload, signal)
      .then((data) => {
        setNonPaddySimData(data);
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          console.warn('Budget simulation fetch note:', err);
        }
      })
      .finally(() => {
        setLoadingNonPaddy(false);
      });

    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, [
    isPaddy,
    params.crop,
    params.district,
    params.season,
    params.irrigation,
    params.area_acres,
    params.year,
    params.working_days,
    params.model,
    params.supplier,
    overrides.urea,
    overrides.tsp,
    overrides.mop,
    overrides.labour,
    overrides.wage,
  ]);

  const activeSimData = isPaddy ? simulationData : nonPaddySimData || simulationData;
  const numBudget = Number(budgetInput);

  const evaluation = checkBudget(activeSimData, numBudget, {
    crop,
    metadata,
    plantingMaterial: {
      costRs: pmCostInput,
      useSaved: useSavedMaterial,
      label: pmConfig.label,
      type: pmConfig.type,
    },
  });

  const total = evaluation?.total;
  const cash = evaluation?.cash;
  const isCannotConfirm = evaluation?.state === 'cannot_confirm' || evaluation?.cannot_confirm;

  const totalStateLabels = {
    fits: { label: t('budget.state_fits'), color: '#166534', bg: '#dcfce7', border: '#86efac' },
    likely_fits: { label: t('budget.state_likely_fits'), color: '#065f46', bg: '#d1fae5', border: '#6ee7b7' },
    tight: { label: t('budget.state_tight'), color: '#92400e', bg: '#fef3c7', border: '#fcd34d' },
    does_not_fit: { label: t('budget.state_does_not_fit'), color: '#991b1b', bg: '#fee2e2', border: '#fca5a5' },
    cannot_confirm: { label: t('budget.state_cannot_confirm'), color: '#854d0e', bg: '#fef9c3', border: '#fde047' },
  };

  const cashStateLabels = {
    fits: { label: t('budget.cash_state_fits'), color: '#166534', bg: '#dcfce7', border: '#86efac' },
    likely_fits: { label: t('budget.cash_state_likely_fits'), color: '#065f46', bg: '#d1fae5', border: '#6ee7b7' },
    below_estimate: { label: t('budget.cash_state_below_estimate'), color: '#991b1b', bg: '#fee2e2', border: '#fca5a5' },
  };

  const getUnsupportedReason = () => {
    if (!evaluation) return t('budget.simulation_required');
    if (evaluation.reason === 'Simulation response is required.') {
      return t('budget.simulation_required');
    }
    if (evaluation.reason === 'Please enter a valid positive budget amount in LKR.') {
      return t('budget.positive_amount_required');
    }
    return evaluation.reason;
  };

  const getCannotConfirmReason = () => {
    if (!evaluation) return '';
    if (lang === 'en') {
      return evaluation.reason;
    }
    // Sinhala fallback based on state and numbers from evaluation
    if (evaluation.is_below_lower_bound) {
      return t('budget.below_lower_bound_msg', {
        budget: Math.round(evaluation.budget_rs || numBudget).toLocaleString(),
        low: Math.round(evaluation.low || 0).toLocaleString(),
        high: Math.round(evaluation.high || 0).toLocaleString(),
      });
    }
    if (evaluation.reason && evaluation.reason.startsWith('Planting material cost is unknown')) {
      return t('budget.planting_material_unknown_msg');
    }
    if (evaluation.missing_details && evaluation.missing_details.length > 0) {
      return t('budget.cannot_confirm_msg', {
        details: evaluation.missing_details.join(', '),
      });
    }
    return evaluation.reason || t('budget.reference_subtotal_msg');
  };

  return (
    <section className="section-box" style={{ marginTop: '1.5rem' }}>
      <div className="section-header" style={{ flexWrap: 'wrap', gap: '0.85rem' }}>
        <div className="section-title-wrap">
          <span className="section-badge-num">💰</span>
          <h2 className="section-title">{t('budget.check_title')}</h2>
        </div>

        {/* Inputs Strip: Farmer Budget + Non-Paddy Planting Material */}
        <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <label style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--forest-dark)' }}>
              {t('budget.farmer_budget_label')}
            </label>
            <input
              type="number"
              min="1"
              step="1000"
              className="wireframe-input"
              style={{ width: '135px', padding: '0.35rem 0.6rem', fontWeight: 700 }}
              value={budgetInput}
              onChange={(e) => setBudgetInput(e.target.value)}
              placeholder={t('budget.placeholder_budget')}
            />
          </div>

          {/* Planting Material Input for Non-Paddy */}
          {!isPaddy && (
            <div style={{ display: 'flex', alignItems: 'center', flexWrap: 'wrap', gap: '0.65rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                <label style={{ fontSize: '0.84rem', fontWeight: 700, color: 'var(--forest-dark)' }}>
                  {t('budget.pm_cost_label', { label: pmConfig.label })}
                </label>
                <input
                  type="number"
                  min="0"
                  step="500"
                  disabled={useSavedMaterial}
                  className="wireframe-input"
                  style={{
                    width: '120px',
                    padding: '0.35rem 0.6rem',
                    fontWeight: 700,
                    opacity: useSavedMaterial ? 0.6 : 1,
                  }}
                  value={useSavedMaterial ? '0' : pmCostInput}
                  onChange={(e) => setPmCostInput(e.target.value)}
                  placeholder={t('budget.placeholder_pm')}
                />
              </div>

              <label
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.35rem',
                  fontSize: '0.78rem',
                  color: 'var(--text-muted)',
                  cursor: 'pointer',
                  userSelect: 'none',
                }}
              >
                <input
                  type="checkbox"
                  checked={useSavedMaterial}
                  onChange={(e) => setUseSavedMaterial(e.target.checked)}
                />
                <span>{t('budget.own_saved_material')}</span>
              </label>
            </div>
          )}
        </div>
      </div>

      {!evaluation?.supported ? (
        <div className="budget-check-slim-banner">
          <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <span>{getUnsupportedReason()}</span>
        </div>
      ) : isCannotConfirm ? (
        /* State cannot_confirm (Tier 3 OR Unknown Planting Material) */
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div
            style={{
              background: '#fffdf5',
              border: '1px solid #fef08a',
              borderRadius: '8px',
              padding: '1rem 1.15rem',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.5rem',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 800, color: '#854d0e', fontSize: '0.92rem' }}>
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                <span>{t('budget.cannot_confirm_title')}</span>
              </div>
              <span
                style={{
                  padding: '0.2rem 0.6rem',
                  borderRadius: '999px',
                  fontSize: '0.74rem',
                  fontWeight: 700,
                  background: '#fef08a',
                  color: '#854d0e',
                  border: '1px solid #facc15',
                }}
              >
                {t('budget.cannot_confirm_badge')}
              </span>
            </div>

            <p style={{ margin: 0, fontSize: '0.82rem', color: '#713f12', lineHeight: 1.45 }}>
              {getCannotConfirmReason()}
            </p>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '1.5rem', marginTop: '0.35rem', fontSize: '0.82rem', color: '#713f12' }}>
              <div>
                {t('budget.modelled_inputs_subtotal_label')} <strong>{fmtRs(evaluation.modelled_subtotal)}</strong> {t('budget.model_predicted_suffix')}
              </div>
              <div>
                {t('budget.subtotal_90_range_label')} <strong>{fmtRs(evaluation.low)} – {fmtRs(evaluation.high)}</strong>
              </div>
            </div>

            {evaluation.missing_details?.length > 0 && (
              <div style={{ fontSize: '0.78rem', color: '#854d0e', marginTop: '0.2rem' }}>
                {t('budget.unmodelled_limited_items')} <strong>{evaluation.missing_details.join(', ')}</strong> {t('budget.never_treated_zero')}
              </div>
            )}
          </div>

          {/* Mandatory Disclaimers */}
          <div
            style={{
              fontSize: '0.76rem',
              color: 'var(--text-muted)',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.25rem',
              borderTop: '1px solid #e2e8f0',
              paddingTop: '0.75rem',
            }}
          >
            <div>
              {t('budget.disclaimer_machinery')}
            </div>
            <div>
              {t('budget.disclaimer_estimates')}
            </div>
          </div>
        </div>
      ) : (
        /* Confirmed View (Tier 1 Paddy, or Tier 2 with known planting material) */
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: isPaddy && cash ? 'repeat(auto-fit, minmax(320px, 1fr))' : '1fr',
              gap: '1.25rem',
            }}
          >
            {/* Column 1: Total Requirements View */}
            <div className="budget-view-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                  {isPaddy ? t('budget.est_requirements_model') : t('budget.est_requirements_model_pm')}
                </span>
                <span
                  style={{
                    padding: '0.25rem 0.65rem',
                    borderRadius: '999px',
                    fontSize: '0.78rem',
                    fontWeight: 700,
                    background: totalStateLabels[total?.state]?.bg || '#f1f5f9',
                    color: totalStateLabels[total?.state]?.color || '#334155',
                    border: `1px solid ${totalStateLabels[total?.state]?.border || '#cbd5e1'}`,
                  }}
                >
                  {totalStateLabels[total?.state]?.label || total?.state}
                </span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
                <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                  {isPaddy ? t('budget.point_est_total') : t('budget.total_point_est')}
                </span>
                <span style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                  {fmtRs(total?.point_total)}
                </span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                <span>{t('budget.estimated_90_range')}</span>
                <span>{fmtRs(total?.low)} – {fmtRs(total?.high)}</span>
              </div>

              {/* Breakdown rows */}
              {isPaddy ? (
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  <span>{t('budget.materials_subtotal_paddy')}</span>
                  <span style={{ fontWeight: 600 }}>{fmtRs(total?.materials_cost)}</span>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem', background: '#f8fafc', padding: '0.6rem 0.75rem', borderRadius: '6px', border: '1px solid #e2e8f0', fontSize: '0.8rem' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>{t('budget.pm_entered_by_you', { label: pmConfig.label })}</span>
                    <span style={{ fontWeight: 700 }}>{fmtRs(total?.planting_cost)}</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>{t('budget.modelled_inputs_subtotal_pred')}</span>
                    <span style={{ fontWeight: 700 }}>{fmtRs(total?.modelled_subtotal)}</span>
                  </div>
                </div>
              )}

              {/* Shortfall breakdown */}
              {total?.shortfall?.vs_point > 0 ? (
                <div style={{ background: '#ffffff', borderRadius: '8px', padding: '0.75rem', border: '1px solid #fee2e2' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', color: '#b91c1c', fontWeight: 700, fontSize: '0.84rem', marginBottom: '0.35rem' }}>
                    <span>{t('budget.estimated_shortfall')}</span>
                    <span>{fmtRs(total.shortfall.vs_point)}</span>
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                    {t('budget.prop_category_shortfall')}
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.3rem', fontSize: '0.76rem' }}>
                    {isPaddy && (
                      <div>{t('item.seed')}: <strong>{fmtRs(total.category_shortfalls?.seed)}</strong></div>
                    )}
                    {!isPaddy && total.planting_cost > 0 && (
                      <div>{pmConfig.label}: <strong>{fmtRs(total.category_shortfalls?.planting_material)}</strong></div>
                    )}
                    <div>{t('item.urea')}: <strong>{fmtRs(total.category_shortfalls?.urea)}</strong></div>
                    <div>{t('item.tsp')}: <strong>{fmtRs(total.category_shortfalls?.tsp)}</strong></div>
                    <div>{t('item.mop')}: <strong>{fmtRs(total.category_shortfalls?.mop)}</strong></div>
                    <div style={{ gridColumn: 'span 2' }}>{t('item.labour')}: <strong>{fmtRs(total.category_shortfalls?.labour)}</strong></div>
                  </div>
                </div>
              ) : (
                <div style={{ background: '#f0fdf4', borderRadius: '8px', padding: '0.6rem 0.75rem', border: '1px solid #bbf7d0', fontSize: '0.8rem', color: '#166534' }}>
                  {t('budget.cushion_msg', { amount: fmtRs(Math.abs(numBudget - (total?.point_total || 0))) })}
                </div>
              )}

              {/* Note for Tier 2 */}
              {total?.note && (
                <div style={{ fontSize: '0.76rem', color: '#475569', background: '#f1f5f9', padding: '0.5rem 0.7rem', borderRadius: '6px' }}>
                  {lang === 'si' && total.note === 'Includes family labour valued at the survey wage; actual cash need may be lower.'
                    ? t('budget.non_paddy_note')
                    : total.note}
                </div>
              )}

            </div>

            {/* Column 2: Cash View (Tier 1 Paddy Only) */}
            {isPaddy && cash ? (
              <div className="budget-view-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.92rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                    {t('budget.cash_view_card')}
                  </span>
                  <span
                    style={{
                      padding: '0.25rem 0.65rem',
                      borderRadius: '999px',
                      fontSize: '0.78rem',
                      fontWeight: 700,
                      background: cashStateLabels[cash.state]?.bg || '#f1f5f9',
                      color: cashStateLabels[cash.state]?.color || '#334155',
                      border: `1px solid ${cashStateLabels[cash.state]?.border || '#cbd5e1'}`,
                    }}
                  >
                    {cashStateLabels[cash.state]?.label || cash.state}
                  </span>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
                  <span style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>{t('budget.estimated_cash_need')}</span>
                  <span style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                    {fmtRs(Math.round(cash.cash_point))}
                  </span>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  <span>{t('budget.approximate_range')}</span>
                  <span>{fmtRs(Math.round(cash.cash_low))} – {fmtRs(Math.round(cash.cash_high))}</span>
                </div>

                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  <span>{t('budget.hired_labour_share')}</span>
                  <span style={{ fontWeight: 600 }}>{Math.round(cash.share.value * 100)}%</span>
                </div>

                <div style={{ background: '#f1f5f9', borderRadius: '8px', padding: '0.65rem 0.75rem', fontSize: '0.78rem', color: '#334155' }}>
                  {t('budget.unpaid_family_labour', { amount: fmtRs(Math.round(cash.family_imputed)) })}
                </div>

                {cash.low_end_only && (
                  <div style={{ background: '#fef3c7', borderRadius: '8px', padding: '0.6rem 0.75rem', border: '1px solid #fcd34d', fontSize: '0.76rem', color: '#92400e' }}>
                    {t('budget.low_end_only_warning')}
                  </div>
                )}

                {cash.shortfall > 0 && !cash.low_end_only && (
                  <div style={{ display: 'flex', justifyContent: 'space-between', color: '#b91c1c', fontWeight: 700, fontSize: '0.84rem' }}>
                    <span>{t('budget.cash_shortfall_label')}</span>
                    <span>{fmtRs(Math.round(cash.shortfall))}</span>
                  </div>
                )}

                <p style={{ margin: 0, fontSize: '0.74rem', color: 'var(--text-muted)', lineHeight: 1.4 }}>
                  {t('budget.cash_model_note')}
                </p>
              </div>
            ) : null}
          </div>

          {/* Mandatory Disclaimers */}
          <div
            style={{
              fontSize: '0.76rem',
              color: 'var(--text-muted)',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.25rem',
              borderTop: '1px solid #e2e8f0',
              paddingTop: '0.75rem',
            }}
          >
            <div>
              {t('budget.disclaimer_machinery')}
            </div>
            <div>
              {t('budget.disclaimer_estimates')}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
