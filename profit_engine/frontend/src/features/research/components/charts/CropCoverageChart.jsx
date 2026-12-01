import React from 'react';
import { useT } from '../../i18n/LanguageContext';

const COVERAGE_ITEMS = [
  { key: 'Seed_kg_ac', label: 'Seed' },
  { key: 'Urea_kg_ac', label: 'Urea' },
  { key: 'TSP_kg_ac', label: 'TSP' },
  { key: 'MOP_kg_ac', label: 'MOP' },
  { key: 'Labour_days_ac', label: 'Labour' },
  { key: 'Wage_rate', label: 'Wage' },
];

const THRESHOLD = 10;

export default function CropCoverageChart({ crop = 'Paddy', metadata = null }) {
  const { t } = useT();
  const isPaddy = crop && String(crop).trim().toLowerCase() === 'paddy';
  const targets = metadata?.pooled?.targets || metadata?.targets || {};

  // Extract component counts for this crop
  const cropLower = String(crop || '').trim().toLowerCase();
  const rows = COVERAGE_ITEMS.map(({ key, label }) => {
    if (isPaddy) {
      return { label, count: 535, isLimited: false };
    }
    const tgtMeta = targets[key];
    const cropCounts = tgtMeta?.crop_counts || {};

    let foundCount = null;
    for (const [k, v] of Object.entries(cropCounts)) {
      if (k.toLowerCase() === cropLower) {
        foundCount = v;
        break;
      }
    }
    // Check aliases
    if (foundCount === null) {
      if (cropLower === 'cassava') {
        for (const [k, v] of Object.entries(cropCounts)) {
          if (k.toLowerCase() === 'manioc') {
            foundCount = v;
            break;
          }
        }
      } else if (cropLower === 'manioc') {
        for (const [k, v] of Object.entries(cropCounts)) {
          if (k.toLowerCase() === 'cassava') {
            foundCount = v;
            break;
          }
        }
      }
    }

    const count = foundCount !== null ? foundCount : 0;
    return {
      label,
      count,
      isLimited: count < THRESHOLD,
    };
  });

  const maxCount = Math.max(THRESHOLD * 2, ...rows.map((r) => r.count), 25);

  return (
    <div className="chart-card-box">
      <div className="chart-header-row">
        <div>
          <h3 className="chart-heading">
            {t('coverage_chart.heading_prefix')} ({t('crop.' + crop, crop)})
          </h3>
          <p className="chart-subheading">
            {t('coverage_chart.subheading')}
          </p>
        </div>
      </div>

      <div className="coverage-chart-container">
        {/* Threshold reference note */}
        <div className="coverage-threshold-marker-info">
          <span className="coverage-thresh-line-sample" />
          <span>{t('coverage_chart.thresh_info')}</span>
        </div>

        <div className="coverage-bars-list">
          {rows.map((item) => {
            const widthPct = Math.min(100, Math.max(2, (item.count / maxCount) * 100));
            const threshPct = Math.min(100, (THRESHOLD / maxCount) * 100);

            return (
              <div key={item.label} className="coverage-bar-row">
                <div className="coverage-bar-label">
                  <strong>{t('item.' + item.label.toLowerCase(), item.label)}</strong>
                  <span className="coverage-row-count-text">
                    {item.count} {item.count === 1 ? t('coverage_chart.unit_row') : t('coverage_chart.unit_rows')}
                  </span>
                </div>

                <div className="coverage-bar-track-wrap">
                  <div className="coverage-bar-track">
                    {/* 10-row reference vertical line */}
                    <div
                      className="coverage-threshold-line"
                      style={{ left: `${threshPct}%` }}
                      title={t('coverage_chart.thresh_title')}
                    />

                    {/* Progress Fill */}
                    <div
                      className={`coverage-bar-fill ${item.isLimited ? 'limited' : 'sufficient'}`}
                      style={{ width: `${widthPct}%` }}
                    />
                  </div>

                  {item.isLimited ? (
                    <span className="coverage-flag-pill limited" title={t('coverage_chart.limited_title')}>
                      {t('coverage_chart.limited_label')}
                    </span>
                  ) : (
                    <span className="coverage-flag-pill sufficient" title={t('coverage_chart.sufficient_title')}>
                      {t('coverage_chart.sufficient_label')}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
