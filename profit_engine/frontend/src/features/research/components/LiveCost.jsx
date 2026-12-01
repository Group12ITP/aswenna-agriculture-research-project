import React from 'react';
import { fmtRs } from '../utils/format';
import { useT } from '../i18n/LanguageContext';

export default function LiveCost({ pricing, crop, areaAcres, loading, history, isPlaceholderPrices, delta }) {
  const { t } = useT();
  const totalCost = pricing?.inputs_expenditure_total_rs || 0;
  const range = pricing?.expenditure_range_rs;

  const low = range?.low != null ? range.low : 0;
  const high = range?.high != null ? range.high : 0;
  const span = high - low;
  const pct = span > 0 ? Math.max(0, Math.min(100, ((totalCost - low) / span) * 100)) : 50;

  const nRecords = history?.n_records != null ? history.n_records : 0;
  const isOutside = Boolean(history?.outside_range);
  const warningText = history?.warning;

  return (
    <div className="projected-cost-box">
      <div>
        <div className="projected-cost-header">
          {t('live_cost.estimated_total', { area: areaAcres })}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap', margin: '0.35rem 0 0.5rem 0' }}>
          <div className={`projected-cost-amount ${loading ? 'loading' : ''}`} style={{ margin: 0 }}>
            {fmtRs(totalCost)}
          </div>
          {isPlaceholderPrices && (
            <div className="placeholder-badge">
              {t('live_cost.placeholder_prices')}
            </div>
          )}
        </div>

        {delta && delta.hasOverrides && (
          <div className="live-cost-tags-row">
            <div className="live-cost-delta-tag">
              {delta.text}
            </div>
          </div>
        )}
      </div>

      <div className="estimated-range-box">
        <div className="range-header-row">
          <span className="range-title-label">
            {t('live_cost.prediction_range')}
          </span>
          <span className="range-summary-text">
            {t('live_cost.likely_between', { low: fmtRs(low, 0), high: fmtRs(high, 0) })}
          </span>
        </div>

        {/* Prediction range bar with point estimate marker */}
        <div className="range-bar-wrapper">
          <div className="range-track-bg">
            <div className="range-track-fill" />
            <div
              className="range-indicator"
              style={{ left: `${pct}%` }}
            >
              <div className="range-tooltip-pill">
                {fmtRs(totalCost, 0)}
              </div>
              <div className="range-pin-dot" />
            </div>
          </div>
          <div className="range-bounds-row">
            <span>{fmtRs(low, 0)}</span>
            <span>{fmtRs(high, 0)}</span>
          </div>
        </div>

        {/* Plain line: Based on N past records for this district and season */}
        <div className="range-history-text">
          {t('live_cost.based_on_records', { count: nRecords })}
        </div>

        {/* Visible warning when outside recorded range */}
        {isOutside && warningText && (
          <div className="outside-range-warning">
            {t('live_cost.warning_prefix')}{warningText}
          </div>
        )}
      </div>
    </div>
  );
}


