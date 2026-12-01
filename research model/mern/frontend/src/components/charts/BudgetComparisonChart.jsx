import React from 'react';
import { fmtRs } from '../../utils/format';
import { useT } from '../../i18n/LanguageContext';

export default function BudgetComparisonChart({
  budgetRs = 0,
  budgetResult,
  tier = 1,
  isCannotConfirm = false,
  missingDetails = [],
}) {
  const { t } = useT();
  const isTier3 = tier === 3 || isCannotConfirm || budgetResult?.cannot_confirm;

  if (isTier3) {
    return (
      <div className="chart-card-box">
        <div className="chart-header-row">
          <div>
            <h3 className="chart-heading">{t('budget_chart.heading')}</h3>
            <p className="chart-subheading">{t('budget_chart.subheading_range')}</p>
          </div>
          <span className="placeholder-tag">{t('donut.placeholder_prices')}</span>
        </div>

        <div className="budget-chart-muted-box">
          <div className="budget-muted-badge">
            <span>⚠️</span>
            <strong>{t('budget_chart.cannot_confirm_badge')}</strong>
          </div>
          <p className="budget-muted-text">
            {t('budget_chart.cannot_confirm_text')}
          </p>
          {missingDetails && missingDetails.length > 0 && (
            <div className="missing-components-list">
              <span className="missing-tag-title">{t('budget.missing_components_label')}</span>
              <div className="missing-tag-wrap">
                {missingDetails.map((item, idx) => (
                  <span key={idx} className="missing-row-pill">
                    {item}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    );
  }

  // Tier 1 or Tier 2: Range available
  const totalObj = budgetResult?.total;
  const low = Number(totalObj?.low ?? budgetResult?.low ?? 0);
  const point = Number(
    totalObj?.point_total ??
    totalObj?.point ??
    totalObj?.modelled_subtotal ??
    budgetResult?.point ??
    budgetResult?.modelled_subtotal ??
    0
  );
  const high = Number(totalObj?.high ?? budgetResult?.high ?? 0);

  const hasValidRange = Number.isFinite(low) && Number.isFinite(high) && high > low;

  if (!hasValidRange) {
    return (
      <div className="chart-card-box">
        <div className="chart-header-row">
          <div>
            <h3 className="chart-heading">{t('budget_chart.heading')}</h3>
            <p className="chart-subheading">{t('budget_chart.subheading_range')}</p>
          </div>
        </div>
        <div className="chart-empty-state">
          <span>{t('budget_chart.no_range_state')}</span>
        </div>
      </div>
    );
  }

  // Fixed coordinate system for SVG to prevent aspect-ratio stretching
  const userBudget = Number(budgetRs) || 0;
  const minVal = Math.max(0, Math.min(low, point, userBudget || low) * 0.85);
  const maxVal = Math.max(high, point, userBudget || high) * 1.15;
  const span = maxVal - minVal || 1;

  const chartWidth = 600;
  const plotPadLeft = 24;
  const plotPadRight = 24;
  const plotWidth = chartWidth - plotPadLeft - plotPadRight;

  const toX = (val) => {
    const clamped = Math.max(minVal, Math.min(maxVal, val));
    return plotPadLeft + ((clamped - minVal) / span) * plotWidth;
  };

  const lowX = toX(low);
  const pointX = toX(point);
  const highX = toX(high);
  const budgetX = userBudget > 0 ? toX(userBudget) : null;
  const rangeSpanWidth = Math.max(4, highX - lowX);

  return (
    <div className="chart-card-box">
      <div className="chart-header-row">
        <div>
          <h3 className="chart-heading">{t('budget_chart.heading')}</h3>
          <p className="chart-subheading">{t('budget_chart.subheading_compare')}</p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
          <span className="placeholder-tag">{t('donut.placeholder_prices')}</span>
          {(() => {
            const st = budgetResult?.total?.state || budgetResult?.state || budgetResult?.status;
            if (!st) return null;
            return (
              <span
                className={`status-pill ${
                  st === 'fits' || st === 'likely_fits' ? 'success' : 'warn'
                }`}
              >
                {st === 'fits'
                  ? t('budget.status_fits')
                  : st === 'likely_fits'
                  ? t('budget_chart.status_fits_range')
                  : st === 'tight'
                  ? t('budget_chart.status_low_end_only')
                  : t('budget_chart.status_shortfall')}
              </span>
            );
          })()}
        </div>
      </div>

      <div className="budget-range-chart-wrap">
        {/* SVG Range Bar with fixed aspect ratio viewBox */}
        <div className="budget-meter-svg-container">
          <svg
            viewBox={`0 0 ${chartWidth} 64`}
            width="100%"
            height="64"
            role="img"
            aria-label={t('budget_chart.aria_meter')}
          >
            {/* Background Track */}
            <rect
              x={plotPadLeft}
              y="25"
              width={plotWidth}
              height="14"
              rx="7"
              fill="#f1f5f9"
            />

            {/* 90% Range Span */}
            <rect
              x={lowX}
              y="25"
              width={rangeSpanWidth}
              height="14"
              rx="7"
              fill="#d1fae5"
              stroke="#059669"
              strokeWidth="1.5"
            />

            {/* Low Bound Marker */}
            <line
              x1={lowX}
              y1="19"
              x2={lowX}
              y2="45"
              stroke="#059669"
              strokeWidth="2"
              strokeLinecap="round"
            />

            {/* High Bound Marker */}
            <line
              x1={highX}
              y1="19"
              x2={highX}
              y2="45"
              stroke="#059669"
              strokeWidth="2"
              strokeLinecap="round"
            />

            {/* Estimated Point Pin & Circle Marker */}
            <line
              x1={pointX}
              y1="15"
              x2={pointX}
              y2="49"
              stroke="#047857"
              strokeWidth="3"
              strokeLinecap="round"
            />
            <circle
              cx={pointX}
              cy="32"
              r="6.5"
              fill="#047857"
              stroke="#ffffff"
              strokeWidth="2.5"
            />

            {/* Farmer Budget Marker (Blue Pin) */}
            {budgetX != null && (
              <g>
                <line
                  x1={budgetX}
                  y1="6"
                  x2={budgetX}
                  y2="58"
                  stroke="#2563eb"
                  strokeWidth="2.5"
                  strokeDasharray="3 2"
                />
                <polygon
                  points={`${budgetX},6 ${budgetX + 5},15 ${budgetX - 5},15`}
                  fill="#2563eb"
                />
                <circle
                  cx={budgetX}
                  cy="32"
                  r="4.5"
                  fill="#2563eb"
                  stroke="#ffffff"
                  strokeWidth="1.5"
                />
              </g>
            )}
          </svg>
        </div>

        {/* Structured, Non-Overlapping Metrics Cards Row */}
        <div className="budget-metrics-grid">
          <div className="budget-metric-card">
            <span className="budget-card-lbl">{t('budget_chart.low_card_lbl')}</span>
            <strong className="budget-card-amt">{fmtRs(low, 0)}</strong>
            <span className="budget-card-note">{t('budget_chart.low_card_note')}</span>
          </div>

          <div className="budget-metric-card highlight-point">
            <span className="budget-card-lbl">{t('budget_chart.point_card_lbl')}</span>
            <strong className="budget-card-amt text-emerald">{fmtRs(point, 0)}</strong>
            <span className="budget-card-note">{t('budget_chart.point_card_note')}</span>
          </div>

          <div className="budget-metric-card">
            <span className="budget-card-lbl">{t('budget_chart.high_card_lbl')}</span>
            <strong className="budget-card-amt">{fmtRs(high, 0)}</strong>
            <span className="budget-card-note">{t('budget_chart.high_card_note')}</span>
          </div>

          {userBudget > 0 && (
            <div className="budget-metric-card highlight-budget">
              <span className="budget-card-lbl">{t('budget_chart.budget_card_lbl')}</span>
              <strong className="budget-card-amt text-blue">{fmtRs(userBudget, 0)}</strong>
              <span className="budget-card-note">{t('budget_chart.budget_card_note')}</span>
            </div>
          )}
        </div>

        {/* Farmer's Budget Status Callout */}
        <div className="budget-callout-panel">
          <div className="budget-callout-header">
            <span>{t('budget_chart.callout_header')}</span>
            <strong className="text-blue">{userBudget > 0 ? fmtRs(userBudget, 0) : t('budget_chart.no_budget_entered')}</strong>
          </div>
          <p className="budget-callout-desc">
            {userBudget <= 0
              ? t('budget_chart.desc_no_budget')
              : userBudget >= high
              ? t('budget_chart.desc_covers_high')
              : userBudget >= point
              ? t('budget_chart.desc_meets_point')
              : userBudget >= low
              ? t('budget_chart.desc_within_range')
              : t('budget_chart.desc_below_lower')}
          </p>
        </div>
      </div>
    </div>
  );
}
