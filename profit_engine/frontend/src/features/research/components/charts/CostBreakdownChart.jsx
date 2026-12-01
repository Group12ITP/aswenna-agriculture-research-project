import React from 'react';
import { fmtRs } from '../../utils/format';
import { useT } from '../../i18n/LanguageContext';

export default function CostBreakdownChart({ pricing, isPlaceholderPrices }) {
  const { t } = useT();

  if (!pricing) {
    return (
      <div className="chart-empty-state">
        <span>{t('cost_chart.empty_state')}</span>
      </div>
    );
  }

  const items = pricing.items || {};
  const labourCost = Number(pricing.labour?.cost_rs || 0);

  const breakdown = [
    { key: 'seed', label: t('donut.seed'), cost: Number(items.seed?.cost_rs || 0), color: '#10b981' },
    { key: 'urea', label: t('donut.urea'), cost: Number(items.urea?.cost_rs || 0), color: '#059669' },
    { key: 'tsp', label: t('donut.tsp'), cost: Number(items.tsp?.cost_rs || 0), color: '#047857' },
    { key: 'mop', label: t('donut.mop'), cost: Number(items.mop?.cost_rs || 0), color: '#065f46' },
    { key: 'labour', label: t('donut.labour'), cost: labourCost, color: '#d97706' },
  ];

  const totalCost = Number(pricing.inputs_expenditure_total_rs || 0) || breakdown.reduce((sum, b) => sum + b.cost, 0);

  // SVG Donut calculation
  const radius = 62;
  const strokeWidth = 22;
  const circumference = 2 * Math.PI * radius;
  let accumulatedPct = 0;

  return (
    <div className="chart-card-box">
      <div className="chart-header-row">
        <div>
          <h3 className="chart-heading">{t('donut.title')}</h3>
          <p className="chart-subheading">{t('cost_chart.subheading')}</p>
        </div>
        {isPlaceholderPrices && (
          <span className="placeholder-tag" title={t('cost_chart.placeholder_prices_title')}>
            {t('donut.placeholder_prices')}
          </span>
        )}
      </div>

      {totalCost <= 0 ? (
        <div className="chart-empty-state">
          <span>{t('cost_chart.empty_active_inputs')}</span>
        </div>
      ) : (
        <div className="breakdown-grid-wrap">
          {/* Donut Chart Visual */}
          <div className="donut-visual-container">
            <svg
              width="160"
              height="160"
              viewBox="0 0 160 160"
              role="img"
              aria-label={t('cost_chart.aria_donut')}
            >
              <circle
                cx="80"
                cy="80"
                r={radius}
                fill="none"
                stroke="#e2ece5"
                strokeWidth={strokeWidth}
              />
              {breakdown.map((item) => {
                if (item.cost <= 0) return null;
                const pct = item.cost / totalCost;
                const strokeDasharray = `${pct * circumference} ${circumference}`;
                const strokeDashoffset = -accumulatedPct * circumference;
                accumulatedPct += pct;

                return (
                  <circle
                    key={item.key}
                    cx="80"
                    cy="80"
                    r={radius}
                    fill="none"
                    stroke={item.color}
                    strokeWidth={strokeWidth}
                    strokeDasharray={strokeDasharray}
                    strokeDashoffset={strokeDashoffset}
                    transform="rotate(-90 80 80)"
                    style={{ transition: 'stroke-dasharray 0.4s ease' }}
                  />
                );
              })}
            </svg>
            <div className="donut-center-metric">
              <span className="donut-center-label">{t('cost_chart.total_cost_center')}</span>
              <span className="donut-center-val">{fmtRs(totalCost, 0)}</span>
            </div>
          </div>

          {/* Horizontal Stacked Bar & Legend */}
          <div className="breakdown-bars-container">
            {/* Stacked bar */}
            <div
              className="stacked-bar-track"
              role="progressbar"
              aria-valuenow={100}
              aria-valuemin={0}
              aria-valuemax={100}
            >
              {breakdown.map((item) => {
                if (item.cost <= 0) return null;
                const widthPct = (item.cost / totalCost) * 100;
                return (
                  <div
                    key={item.key}
                    className="stacked-bar-segment"
                    style={{
                      width: `${widthPct}%`,
                      backgroundColor: item.color,
                    }}
                    title={`${item.label}: ${fmtRs(item.cost)} (${Math.round(widthPct)}%)`}
                  />
                );
              })}
            </div>

            {/* Breakdown item rows */}
            <div className="breakdown-legend-list">
              {breakdown.map((item) => {
                const pct = totalCost > 0 ? Math.round((item.cost / totalCost) * 100) : 0;
                return (
                  <div key={item.key} className="breakdown-legend-row">
                    <div className="breakdown-legend-left">
                      <span className="legend-dot" style={{ backgroundColor: item.color }} />
                      <span className="legend-label-text">{item.label}</span>
                    </div>
                    <div className="breakdown-legend-right">
                      <span className="legend-pct-text">{pct}%</span>
                      <strong className="legend-amount-text">{fmtRs(item.cost, 0)}</strong>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
