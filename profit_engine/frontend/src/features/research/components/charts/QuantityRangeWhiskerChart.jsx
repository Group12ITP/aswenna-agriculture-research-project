import React from 'react';
import { fmtKg } from '../../utils/format';
import { useT } from '../../i18n/LanguageContext';

const INPUT_CONFIG = [
  { key: 'seed', apiKey: 'seed_kg', label: 'Seed', unit: 'kg' },
  { key: 'urea', apiKey: 'urea_kg', label: 'Urea', unit: 'kg' },
  { key: 'tsp', apiKey: 'tsp_kg', label: 'TSP', unit: 'kg' },
  { key: 'mop', apiKey: 'mop_kg', label: 'MOP', unit: 'kg' },
  { key: 'labour', apiKey: 'labour_days', label: 'Labour', unit: 'days' },
];

export default function QuantityRangeWhiskerChart({
  appliedQuantities = {},
  sliderRanges = {},
  mlDefaults = {},
  isFallback = false,
}) {
  const { t } = useT();
  const hasFallback = Boolean(isFallback || sliderRanges?.used_fallback);

  return (
    <div className="chart-card-box">
      <div className="chart-header-row">
        <div>
          <h3 className="chart-heading">{t('whisker.heading')}</h3>
          <p className="chart-subheading">
            {t('whisker.subheading')}
          </p>
        </div>
      </div>

      <div className="whisker-legend-bar">
        <div className="whisker-legend-item">
          <span className="whisker-legend-whisker" />
          <span>{t('whisker.legend_typical_range')}</span>
        </div>
        <div className="whisker-legend-item">
          <span className="whisker-legend-dot" />
          <span>{t('whisker.legend_predicted')}</span>
        </div>
        <div className="whisker-legend-item">
          <span className="whisker-legend-marker" />
          <span>{t('whisker.legend_current')}</span>
        </div>
      </div>

      <div className="whisker-rows-list">
        {INPUT_CONFIG.map(({ key, apiKey, label, unit }) => {
          const range = sliderRanges?.[key];
          const hasValidRange =
            !hasFallback &&
            range &&
            typeof range.min === 'number' &&
            typeof range.max === 'number' &&
            range.max > range.min;

          const currentVal = appliedQuantities?.[apiKey]?.value ?? null;
          const predictedVal = mlDefaults?.[key] ?? null;

          if (!hasValidRange || currentVal === null) {
            return (
              <div key={key} className="whisker-row">
                <div className="whisker-label-col">
                  <strong>{t('item.' + key, label)}</strong>
                  <span className="whisker-unit-tag">{unit === 'kg' ? 'kg' : t('whisker.days_unit')}</span>
                </div>
                <div className="whisker-nodata-box">
                  <span className="param-status-tag" style={{ background: '#f3f4f6', color: '#6b7280' }}>
                    {t('whisker.no_data_badge')}
                  </span>
                  <span className="whisker-nodata-note">
                    {hasFallback
                      ? t('whisker.fallback_cell_records')
                      : t('whisker.bounds_not_available')}
                  </span>
                </div>
              </div>
            );
          }

          // Compute horizontal scaling with padding so markers don't clip
          const rMin = range.min;
          const rMax = range.max;
          const span = rMax - rMin || 1;
          const pad = span * 0.15;
          const viewMin = Math.max(0, rMin - pad);
          const viewMax = rMax + pad;
          const totalSpan = viewMax - viewMin;

          const toPct = (val) => {
            if (val == null) return null;
            const clamped = Math.max(viewMin, Math.min(viewMax, val));
            return ((clamped - viewMin) / totalSpan) * 100;
          };

          const pLeftPct = toPct(rMin);
          const pRightPct = toPct(rMax);
          const whiskerWidthPct = pRightPct - pLeftPct;
          const currentPct = toPct(currentVal);
          const predictedPct = toPct(predictedVal);

          return (
            <div key={key} className="whisker-row">
              <div className="whisker-label-col">
                <strong>{t('item.' + key, label)}</strong>
                <span className="whisker-unit-tag">{unit === 'kg' ? 'kg' : t('whisker.days_unit')}</span>
                <span className="whisker-val-summary">
                  {unit === 'kg' ? fmtKg(currentVal) : `${currentVal} ${t('whisker.days_unit')}`}
                </span>
              </div>

              <div className="whisker-svg-container">
                <svg
                  width="100%"
                  height="36"
                  viewBox="0 0 100 36"
                  preserveAspectRatio="none"
                  role="img"
                  aria-label={`${t('item.' + key, label)} ${t('whisker.aria_comparison')}`}
                >
                  {/* Subtle baseline track */}
                  <line
                    x1="2"
                    y1="18"
                    x2="98"
                    y2="18"
                    stroke="#e5e7eb"
                    strokeWidth="1.5"
                    strokeDasharray="2 2"
                  />

                  {/* Survey range whisker line */}
                  <line
                    x1={pLeftPct}
                    y1="18"
                    x2={pRightPct}
                    y2="18"
                    stroke="#059669"
                    strokeWidth="3"
                    strokeLinecap="round"
                  />
                  {/* Left whisker cap */}
                  <line
                    x1={pLeftPct}
                    y1="11"
                    x2={pLeftPct}
                    y2="25"
                    stroke="#059669"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />
                  {/* Right whisker cap */}
                  <line
                    x1={pRightPct}
                    y1="11"
                    x2={pRightPct}
                    y2="25"
                    stroke="#059669"
                    strokeWidth="2"
                    strokeLinecap="round"
                  />

                  {/* Predicted value (Dot) */}
                  {predictedPct != null && (
                    <circle
                      cx={predictedPct}
                      cy="18"
                      r="4.5"
                      fill="#0284c7"
                      stroke="#ffffff"
                      strokeWidth="1.5"
                    />
                  )}

                  {/* Current slider value (Diamond Marker) */}
                  {currentPct != null && (
                    <polygon
                      points={`${currentPct},10 ${currentPct + 4},18 ${currentPct},26 ${currentPct - 4},18`}
                      fill="#d97706"
                      stroke="#ffffff"
                      strokeWidth="1.5"
                    />
                  )}
                </svg>

                {/* Min / Max Whisker Labels */}
                <div className="whisker-bounds-labels">
                  <span style={{ left: `${pLeftPct}%` }}>{rMin}</span>
                  <span style={{ left: `${pRightPct}%` }}>{rMax}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
