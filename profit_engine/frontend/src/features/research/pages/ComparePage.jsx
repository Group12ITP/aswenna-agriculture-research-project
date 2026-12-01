import React, { useState } from 'react';
import { useNavigate } from '../navigation';
import { fmtRs, fmtKg } from '../utils/format';
import { rankScenarios, buildExportPayload, scenarioWorkers } from '../utils/scenarios';
import { useT } from '../i18n/LanguageContext';

export default function ComparePage({ simulationHook, scenariosHook }) {
  const { t } = useT();
  const navigate = useNavigate();
  const { scenarios, deleteScenario, clearAllScenarios, storageNotice } = scenariosHook;
  const { params, loadScenario } = simulationHook;

  const [selectedScenarioId, setSelectedScenarioId] = useState(null);
  const [showHowItWorks, setShowHowItWorks] = useState(false);

  const {
    baseline,
    comparable,
    nonComparable,
    cheapestComparable,
    maxSavingVsBaseline,
  } = rankScenarios(scenarios);

  // Active selected scenario for actions (defaults to cheapest, or baseline)
  const activeSelected =
    scenarios.find((s) => s.id === selectedScenarioId) ||
    cheapestComparable ||
    baseline ||
    scenarios[0];

  // Handle export JSON
  const handleExportJson = () => {
    const payload = buildExportPayload(scenarios);
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(payload, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute('href', dataStr);
    downloadAnchor.setAttribute('download', `scenarios_${new Date().toISOString().slice(0, 10)}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  // Handle load into simulation
  const handleLoadScenario = (scenario) => {
    if (!scenario) return;
    if (loadScenario) {
      loadScenario(scenario);
    }
    navigate('/simulation');
  };

  // Handle clear all with confirmation
  const handleClearAll = () => {
    if (window.confirm(t('compare.confirm_clear_all'))) {
      clearAllScenarios();
    }
  };

  // Vertical bar chart scaling
  const chartItems = comparable.length > 0 ? comparable : scenarios;
  const allTotals = chartItems.map((s) => s.total_rs || 0);
  const maxTotalRaw = allTotals.length > 0 ? Math.max(...allTotals) : 300000;
  // Round up maxTotal to a nice round number for Y-axis (e.g. 300k, 500k, 1M)
  const chartYMax = Math.max(100000, Math.ceil(maxTotalRaw / 50000) * 50000);
  const yTicks = [
    chartYMax,
    Math.round(chartYMax * 0.833),
    Math.round(chartYMax * 0.666),
    Math.round(chartYMax * 0.5),
    Math.round(chartYMax * 0.333),
    Math.round(chartYMax * 0.166),
    0,
  ];

  const formatK = (val) => {
    if (val === 0) return 'Rs. 0';
    if (val >= 1000000) return `Rs. ${(val / 1000000).toFixed(1)}M`;
    return `Rs. ${Math.round(val / 1000)}k`;
  };

  // Representative profile data
  const profileDistrict = baseline?.district || params?.district || 'Kurunegala';
  const profileArea = baseline?.area_acres || params?.area_acres || 0.5;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
      {storageNotice && (
        <div className="notice-card warning">
          ℹ️ {storageNotice}
        </div>
      )}

      {showHowItWorks && (
        <div className="notice-card info" style={{ animation: 'fadeIn 0.2s' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
            <strong>{t('compare.how_it_works_title')}</strong>
            <p style={{ margin: 0, fontSize: '0.84rem' }}>
              {t('compare.how_it_works_p1')} <strong>{t('compare.how_it_works_baseline')}</strong> {t('compare.how_it_works_comparable_desc')} <strong>{t('compare.how_it_works_comparable')}</strong> {t('compare.how_it_works_ranked_desc')} <strong>{t('compare.how_it_works_lowest_cost')}</strong>.
            </p>
          </div>
        </div>
      )}

      {/* Profile Context Banner (Wireframe 2) */}
      <div className="profile-banner">
        <div className="profile-items">
          <div className="profile-metric">
            <div className="profile-icon">
              <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </div>
            <div className="profile-meta">
              <span className="profile-label">{t('profile.district_title')}</span>
              <span className="profile-val">{profileDistrict}</span>
            </div>
          </div>

          <div className="profile-metric">
            <div className="profile-icon">
              <svg width="22" height="22" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
              </svg>
            </div>
            <div className="profile-meta">
              <span className="profile-label">{t('compare.field_size_label')}</span>
              <span className="profile-val">{profileArea} {t('profile.acres_suffix')}</span>
            </div>
          </div>
        </div>

        <button
          type="button"
          className="btn-edit-profile"
          onClick={() => navigate('/simulation')}
        >
          <svg width="15" height="15" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
          </svg>
          {t('profile.edit_profile_btn')}
        </button>
      </div>

      {/* Empty State */}
      {scenarios.length === 0 ? (
        <div
          style={{
            background: '#ffffff',
            borderRadius: '16px',
            padding: '3.5rem 2rem',
            textAlign: 'center',
            border: '2px dashed var(--border-card)',
          }}
        >
          <div style={{ fontSize: '2.5rem', marginBottom: '0.75rem' }}>📋</div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--forest-dark)', margin: '0 0 0.5rem 0' }}>
            {t('compare.no_scenarios_title')}
          </h2>
          <p style={{ maxWidth: '460px', margin: '0 auto 1.5rem auto', color: 'var(--text-muted)', fontSize: '0.9rem', lineHeight: '1.5' }}>
            {t('compare.no_scenarios_sub')}
          </p>
          <button
            type="button"
            className="pill-btn"
            onClick={() => navigate('/simulation')}
            style={{
              background: 'var(--emerald)',
              color: '#ffffff',
              border: 'none',
              padding: '0.65rem 1.5rem',
              fontWeight: 700,
            }}
          >
            {t('compare.no_scenarios_btn')}
          </button>
        </div>
      ) : (
        <>
          {/* Section 1: Saved Strategies (Wireframe 2) */}
          <section className="section-box">
            <div className="section-header" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '1rem' }}>
              <div className="section-title-wrap">
                <span className="section-badge-num">1</span>
                <h2 className="section-title">{t('compare.sec1_title')}</h2>
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="pill-btn"
                  onClick={() => setShowHowItWorks(!showHowItWorks)}
                  style={{ color: 'var(--forest-dark)' }}
                >
                  <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  {t('compare.btn_how_it_works')}
                </button>

                <button
                  type="button"
                  className="pill-btn"
                  onClick={handleExportJson}
                  style={{ color: 'var(--emerald-dark)' }}
                >
                  {t('compare.btn_export_json')}
                </button>

                <button
                  type="button"
                  className="pill-btn"
                  onClick={handleClearAll}
                  style={{ color: '#dc2626' }}
                >
                  {t('compare.btn_clear_all')}
                </button>
              </div>
            </div>

            <div className="strategy-cards-grid">
              {scenarios.map((s) => {
                const isBestValue = cheapestComparable && s.id === cheapestComparable.id;
                const isSelected = activeSelected && s.id === activeSelected.id;
                const nonComp = nonComparable.find((nc) => nc.id === s.id);

                const seedStr = s.seed != null ? fmtKg(s.seed) : t('compare.model_default');
                const fieldStr = `${s.area_acres} ${t('profile.acres_suffix')}`;
                const workersStr = scenarioWorkers(s) ?? '-';

                return (
                  <div
                    key={s.id}
                    className={`wireframe-strategy-card ${isBestValue ? 'best-value' : ''}`}
                    onClick={() => setSelectedScenarioId(s.id)}
                    style={{
                      cursor: 'pointer',
                      outline: isSelected && !isBestValue ? '2px solid #94a3b8' : 'none',
                    }}
                  >
                    <div>
                      <div className="strategy-card-header">
                        <div className="strategy-card-title">{s.name}</div>
                        {isBestValue && (
                          <span className="badge-best-value">{t('compare.badge_lowest_cost')}</span>
                        )}
                        {nonComp && (
                          <span style={{ fontSize: '0.74rem', color: '#b91c1c', fontWeight: 600 }}>
                            {nonComp.reason}
                          </span>
                        )}
                      </div>

                      <div className="strategy-specs-list" style={{ marginTop: '0.85rem' }}>
                        <div className="strategy-spec-row">
                          <svg fill="currentColor" viewBox="0 0 20 20">
                            <path d="M10 2a8 8 0 100 16 8 8 0 000-16zm1 11H9v-2h2v2zm0-4H9V5h2v4z" />
                          </svg>
                          <span>{t('compare.spec_seed')} <strong>{seedStr}</strong></span>
                        </div>

                        <div className="strategy-spec-row">
                          <svg fill="currentColor" viewBox="0 0 20 20">
                            <path d="M4 3a2 2 0 00-2 2v10a2 2 0 002 2h12a2 2 0 002-2V5a2 2 0 00-2-2H4zm12 12H4V5h12v10z" />
                          </svg>
                          <span>{t('compare.spec_field')} <strong>{fieldStr}</strong></span>
                        </div>

                        <div className="strategy-spec-row">
                          <svg fill="currentColor" viewBox="0 0 20 20">
                            <path d="M9 6a3 3 0 11-6 0 3 3 0 016 0zM17 6a3 3 0 11-6 0 3 3 0 016 0zM12.93 17c.046-.327.07-.66.07-1a6.97 6.97 0 00-1.5-4.33A5 5 0 0119 16v1h-6.07zM6 11a5 5 0 015 5v1H1v-1a5 5 0 015-5z" />
                          </svg>
                          <span>{t('compare.spec_workers')} <strong>{workersStr}</strong></span>
                        </div>
                      </div>
                    </div>

                    <div className="strategy-card-footer">
                      <div className="strategy-cost-label">{t('compare.total_cost_label')}</div>
                      <div className="strategy-cost-amount">
                        {fmtRs(s.total_rs)}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          {/* Section 2 & 3: Middle Split (Detailed Table + Vertical Bar Chart) (Wireframe 3) */}
          <div className="compare-middle-split">
            {/* Left: Detailed Comparison Table */}
            <div className="compare-card-panel">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                  {t('compare.detailed_breakdown_title')}
                </h3>
              </div>

              <div style={{ overflowX: 'auto' }}>
                <table className="compare-table">
                  <thead>
                    <tr>
                      <th style={{ width: '130px' }}>{t('compare.th_strategy')}</th>
                      {scenarios.map((s) => (
                        <th key={s.id}>
                          {s.name}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>{t('compare.field_size_label')}</td>
                      {scenarios.map((s) => (
                        <td key={s.id}>{s.area_acres} {t('profile.acres_suffix')}</td>
                      ))}
                    </tr>
                    <tr>
                      <td>{t('compare.workforce_label')}</td>
                      {scenarios.map((s) => (
                        <td key={s.id}>{scenarioWorkers(s) != null ? `${scenarioWorkers(s)} ${t('compare.workers_suffix')}` : '-'}</td>
                      ))}
                    </tr>
                    <tr>
                      <td>{t('compare.seed_cost_label')}</td>
                      {scenarios.map((s) => (
                        <td key={s.id}>{s.seed_cost_rs != null ? fmtRs(s.seed_cost_rs) : 'N/A'}</td>
                      ))}
                    </tr>
                    <tr>
                      <td>{t('compare.labour_cost_label')}</td>
                      {scenarios.map((s) => (
                        <td key={s.id}>{s.labour_cost_rs != null ? fmtRs(s.labour_cost_rs) : 'N/A'}</td>
                      ))}
                    </tr>
                    <tr className="highlight-total">
                      <td>{t('compare.total_cost_label')}</td>
                      {scenarios.map((s) => {
                        const isCheapest = cheapestComparable && s.id === cheapestComparable.id;
                        return (
                          <td key={s.id} style={{ color: isCheapest ? 'var(--emerald)' : 'var(--forest-dark)' }}>
                            {fmtRs(s.total_rs)}
                          </td>
                        );
                      })}
                    </tr>
                    <tr>
                      <td>{t('compare.savings_vs_base_label')}</td>
                      {scenarios.map((s) => {
                        const isNonComp = nonComparable.find((nc) => nc.id === s.id);
                        if (isNonComp) {
                          return (
                            <td key={s.id} style={{ color: '#b91c1c', fontSize: '0.78rem' }}>
                              {isNonComp.reason}
                            </td>
                          );
                        }
                        const comp = comparable.find((c) => c.id === s.id);
                        const diff = comp?.diffVsBaseline || { rs: 0 };
                        if (baseline && s.id === baseline.id) {
                          return <td key={s.id} style={{ color: 'var(--text-muted)' }}>Rs. 0.00</td>;
                        }
                        const sign = diff.rs < 0 ? '-' : diff.rs > 0 ? '+' : '';
                        const color = diff.rs < 0 ? 'var(--emerald-dark)' : diff.rs > 0 ? '#b91c1c' : 'inherit';
                        return (
                          <td key={s.id} style={{ color, fontWeight: 700 }}>
                            {sign}{fmtRs(Math.abs(diff.rs))}
                          </td>
                        );
                      })}
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* Right: Vertical Bar Chart (Wireframe 3) */}
            <div className="compare-card-panel">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.85rem' }}>
                <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                  {t('compare.strategy_cost_chart_title')}
                </h3>
                <span className="placeholder-tag">{t('donut.placeholder_prices')}</span>
              </div>

              <div className="scenario-svg-chart-wrap">
                <svg
                  viewBox="0 0 380 200"
                  width="100%"
                  height="210"
                  role="img"
                  aria-label={t('compare.aria_chart')}
                >
                  {/* Y Grid lines and labels */}
                  {yTicks.map((val, idx) => {
                    const y = 20 + 140 - (val / chartYMax) * 140;
                    return (
                      <g key={idx}>
                        <line x1="50" y1={y} x2="365" y2={y} stroke="#e5e7eb" strokeWidth="1" strokeDasharray="3 3" />
                        <text x="44" y={y + 3.5} textAnchor="end" fontSize="9.5" fill="#6b7280">
                          {formatK(val)}
                        </text>
                      </g>
                    );
                  })}
                  {/* Baseline */}
                  <line x1="50" y1="160" x2="365" y2="160" stroke="#cbd5e1" strokeWidth="1.5" />
                  {/* Bars */}
                  {chartItems.map((s, idx) => {
                    const n = chartItems.length || 1;
                    const slotW = 315 / n;
                    const barW = Math.min(48, slotW * 0.55);
                    const barX = 50 + idx * slotW + (slotW - barW) / 2;
                    const barH = Math.max(4, ((s.total_rs || 0) / chartYMax) * 140);
                    const barY = 160 - barH;
                    const isLowest = cheapestComparable && s.id === cheapestComparable.id;

                    return (
                      <g key={s.id}>
                        {isLowest && (
                          <g>
                            <rect
                              x={barX - 8}
                              y={barY - 20}
                              width={barW + 16}
                              height="14"
                              rx="3"
                              fill="#dcfce7"
                              stroke="#86efac"
                              strokeWidth="0.8"
                            />
                            <text
                              x={barX + barW / 2}
                              y={barY - 10}
                              textAnchor="middle"
                              fontSize="8"
                              fontWeight="800"
                              fill="#15803d"
                            >
                              {t('compare.chart_lowest_badge')}
                            </text>
                          </g>
                        )}
                        <rect
                          x={barX}
                          y={barY}
                          width={barW}
                          height={barH}
                          rx="4"
                          fill={isLowest ? '#059669' : '#38bdf8'}
                          stroke={isLowest ? '#047857' : '#0284c7'}
                          strokeWidth="1"
                        />
                        <text
                          x={barX + barW / 2}
                          y="176"
                          textAnchor="middle"
                          fontSize="10"
                          fontWeight="600"
                          fill="#374151"
                        >
                          {s.name && s.name.length > 10 ? `${s.name.slice(0, 9)}…` : s.name}
                        </text>
                        <text
                          x={barX + barW / 2}
                          y="190"
                          textAnchor="middle"
                          fontSize="9"
                          fill="#6b7280"
                        >
                          {fmtRs(s.total_rs, 0)}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            </div>
          </div>

          {/* Bottom Row: Section 4 & Section 5 (Wireframe 3) */}
          <div className="compare-bottom-row">
            {/* Section 4: Recommendation */}
            <div className="compare-card-panel">
              <div className="section-title-wrap">
                <span className="section-badge-num">4</span>
                <h3 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                  {t('compare.recommendation_title')}
                </h3>
              </div>

              {cheapestComparable ? (
                <>
                  <div className="recommendation-subcards-grid">
                    {/* Subcard 1: Recommended Strategy */}
                    <div className="recommendation-subcard">
                      <div className="rec-subcard-icon">
                        🏆
                      </div>
                      <div className="rec-subcard-info">
                        <span className="rec-subcard-label">{t('compare.recommended_strategy_label')}</span>
                        <span className="rec-subcard-val">{cheapestComparable.name}</span>
                      </div>
                    </div>

                    {/* Subcard 2: Potential Savings */}
                    <div className="recommendation-subcard">
                      <div className="rec-subcard-icon">
                        🏷️
                      </div>
                      <div className="rec-subcard-info">
                        <span className="rec-subcard-label">{t('compare.potential_savings_label')}</span>
                        <span className="rec-subcard-val">
                          {maxSavingVsBaseline > 0 ? fmtRs(maxSavingVsBaseline) : 'Rs. 0.00'}
                        </span>
                        {baseline && maxSavingVsBaseline > 0 && (
                          <span className="rec-subcard-sub">
                            {t('compare.compared_to', { name: baseline.name })}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Mandatory exact disclaimer text */}
                  <p style={{ margin: 0, fontSize: '0.8rem', color: '#065f46', fontStyle: 'italic', lineHeight: 1.45 }}>
                    {t('compare.disclaimer_text')}
                  </p>
                </>
              ) : (
                <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                  {t('compare.no_comparable_msg')}
                </p>
              )}
            </div>

            {/* Section 5: What would you like to do next? */}
            <div className="compare-card-panel">
              <div className="section-title-wrap">
                <span className="section-badge-num">5</span>
                <h3 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 800, color: 'var(--forest-dark)' }}>
                  {t('compare.next_actions_title')}
                </h3>
              </div>

              <div className="next-actions-grid">
                {/* Action 1: Edit Strategy */}
                <div
                  className="next-action-card"
                  onClick={() => handleLoadScenario(activeSelected)}
                >
                  <div className="next-action-icon-box green">
                    <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                    </svg>
                  </div>
                  <div className="next-action-text">
                    <div className="next-action-title">{t('compare.action_edit_title')}</div>
                    <div className="next-action-sub">{t('compare.action_edit_sub')}</div>
                  </div>
                </div>

                {/* Action 2: Delete Strategy */}
                <div
                  className="next-action-card"
                  onClick={() => {
                    if (activeSelected) {
                      if (window.confirm(t('compare.confirm_delete_scenario', { name: activeSelected.name }))) {
                        deleteScenario(activeSelected.id);
                      }
                    }
                  }}
                >
                  <div className="next-action-icon-box red">
                    <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </div>
                  <div className="next-action-text">
                    <div className="next-action-title" style={{ color: '#b91c1c' }}>{t('compare.action_delete_title')}</div>
                    <div className="next-action-sub">{t('compare.action_delete_sub')}</div>
                  </div>
                </div>

                {/* Action 3: Use lowest-cost plan */}
                <div
                  className="next-action-card"
                  onClick={() => {
                    if (cheapestComparable) {
                      handleLoadScenario(cheapestComparable);
                    }
                  }}
                >
                  <div className="next-action-icon-box green">
                    <svg width="20" height="20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                  </div>
                  <div className="next-action-text">
                    <div className="next-action-title">{t('compare.action_use_lowest_title')}</div>
                    <div className="next-action-sub">{t('compare.action_use_lowest_sub')}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Non-comparable Scenarios Notice (if any) */}
          {nonComparable.length > 0 && (
            <div className="notice-card warning" style={{ marginTop: '0.5rem' }}>
              <div>
                <strong>{t('compare.non_comp_notice_title')}</strong>
                <ul style={{ margin: '0.35rem 0 0 1.25rem', fontSize: '0.84rem' }}>
                  {nonComparable.map((nc) => (
                    <li key={nc.id}>
                      <strong>"{nc.name}"</strong>: {nc.reason} (Total: {fmtRs(nc.total_rs)})
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
