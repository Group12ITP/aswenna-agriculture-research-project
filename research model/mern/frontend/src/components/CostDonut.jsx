import React from 'react';
import { fmtRs } from '../utils/format';
import { useT } from '../i18n/LanguageContext';

export default function CostDonut({ pricing, areaAcres, isPlaceholderPrices }) {
  const { t } = useT();
  const items = pricing?.items || {};
  const labour = pricing?.labour;

  // Build segments dynamically from available, non-null items
  const segments = [];
  if (items.seed && items.seed.cost_rs != null) {
    segments.push({
      key: 'seed',
      label: t('donut.seed_cost'),
      cost: items.seed.cost_rs,
      color: '#0ea5e9',
    });
  }
  if (items.urea && items.urea.cost_rs != null) {
    segments.push({
      key: 'urea',
      label: t('donut.urea_fertilizer'),
      cost: items.urea.cost_rs,
      color: '#f59e0b',
    });
  }
  if (items.tsp && items.tsp.cost_rs != null) {
    segments.push({
      key: 'tsp',
      label: t('donut.tsp_fertilizer'),
      cost: items.tsp.cost_rs,
      color: '#10b981',
    });
  }
  if (items.mop && items.mop.cost_rs != null) {
    segments.push({
      key: 'mop',
      label: t('donut.mop_fertilizer'),
      cost: items.mop.cost_rs,
      color: '#8b5cf6',
    });
  }
  if (labour && labour.cost_rs != null) {
    segments.push({
      key: 'labour',
      label: t('donut.labour_cost'),
      cost: labour.cost_rs,
      color: '#00a86b',
    });
  }

  const total = segments.reduce((acc, s) => acc + s.cost, 0);
  const safeTotal = total > 0 ? total : 1;

  const hasData = Boolean(pricing && segments.length > 0 && total > 0);

  if (!hasData) {
    return (
      <div className="cost-breakdown-box">
        <div className="breakdown-title">
          {t('donut.live_breakdown_title', { area: areaAcres })}
        </div>
        <div className="donut-no-data-box">
          <span className="donut-no-data-text">{t('sim.no_data')}</span>
        </div>
        <div className="breakdown-disclaimer">
          {t('donut.breakdown_disclaimer')}
        </div>
      </div>
    );
  }

  let cumulativePct = 0;
  const segmentsWithPct = segments.map((s, idx) => {
    const pct = idx === segments.length - 1
      ? Math.max(0, 100 - cumulativePct)
      : Math.round((s.cost / safeTotal) * 100);
    const offset = 25 - cumulativePct;
    cumulativePct += pct;
    return { ...s, pct, offset };
  });

  return (
    <div className="cost-breakdown-box">
      <div className="breakdown-title">
        {t('donut.live_breakdown_title', { area: areaAcres })}
      </div>

      <div className="breakdown-content">
        <div className="donut-chart-wrap">
          <svg viewBox="0 0 36 36" width="120" height="120">
            <circle
              cx="18"
              cy="18"
              r="15.91549430918954"
              fill="transparent"
              stroke="#f0f5f2"
              strokeWidth="4.5"
            />
            {segmentsWithPct.map((seg) => (
              <circle
                key={seg.key}
                cx="18"
                cy="18"
                r="15.91549430918954"
                fill="transparent"
                stroke={seg.color}
                strokeWidth="4.5"
                strokeDasharray={`${seg.pct} ${100 - seg.pct}`}
                strokeDashoffset={seg.offset}
              />
            ))}
          </svg>
          <div className="donut-center-text">
            <div className="donut-center-label">{t('donut.total_center_label')}</div>
            <div className="donut-center-val">
              Rs. {(total / 1000).toFixed(0)}k
            </div>
          </div>
        </div>

        <div className="breakdown-legend">
          {segmentsWithPct.map((seg) => (
            <div key={seg.key} className="legend-row">
              <span className="legend-indicator">
                <span className="legend-dot" style={{ background: seg.color }} />
                {seg.label}
              </span>
              <span>
                <strong>{fmtRs(seg.cost, 0)}</strong>
                <span className="legend-percent">({seg.pct}%)</span>
              </span>
            </div>
          ))}
        </div>
      </div>

      <div className="breakdown-disclaimer">
        {t('donut.breakdown_disclaimer')}
      </div>
    </div>
  );
}

