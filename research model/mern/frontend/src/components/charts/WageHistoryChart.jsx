import React from 'react';
import { fmtRs } from '../../utils/format';
import { useT } from '../../i18n/LanguageContext';

export default function WageHistoryChart({
  wageHistory = [],
  wagePrediction = null,
  crop = 'Paddy',
}) {
  const { t } = useT();

  if (!wageHistory || wageHistory.length === 0) {
    return (
      <div className="chart-card-box">
        <div className="chart-header-row">
          <div>
            <h3 className="chart-heading">{t('wage_chart.heading')}</h3>
            <p className="chart-subheading">
              {t('wage_chart.subheading_empty')}
            </p>
          </div>
        </div>
        <div className="chart-empty-state">
          <span>{t('wage_chart.empty_state')}</span>
        </div>
      </div>
    );
  }

  // Combine historical points and optional predicted point for scale
  const points = [...wageHistory];
  const predYear = wagePrediction?.year || 2026;
  const predVal = wagePrediction?.point || null;
  const predLow = wagePrediction?.low || null;
  const predHigh = wagePrediction?.high || null;
  const isExtrapolation = Boolean(wagePrediction?.is_extrapolation);

  const allWages = points.map((p) => p.observed_mean_wage);
  if (predVal != null) allWages.push(predVal);
  if (predLow != null) allWages.push(predLow);
  if (predHigh != null) allWages.push(predHigh);

  const minWage = Math.floor(Math.min(...allWages) * 0.85);
  const maxWage = Math.ceil(Math.max(...allWages) * 1.12);
  const wageRange = maxWage - minWage || 1;

  const minYear = 2015;
  const maxYear = Math.max(2025, predYear);
  const yearSpan = maxYear - minYear || 1;

  // Chart dimensions
  const chartW = 560;
  const chartH = 220;
  const padLeft = 60;
  const padRight = 36;
  const padBottom = 32;
  const padTop = 20;

  const plotW = chartW - padLeft - padRight;
  const plotH = chartH - padTop - padBottom;

  const toX = (y) => padLeft + ((y - minYear) / yearSpan) * plotW;
  const toY = (w) => padTop + plotH - ((w - minWage) / wageRange) * plotH;

  // Historical line coordinates
  const histCoords = points.map((p) => ({
    x: toX(p.year),
    y: toY(p.observed_mean_wage),
    year: p.year,
    wage: p.observed_mean_wage,
  }));

  const histPathD = histCoords.reduce((acc, pt, i) => `${acc} ${i === 0 ? 'M' : 'L'} ${pt.x} ${pt.y}`, '');

  // Projection line to predicted point
  let projPathD = '';
  if (predVal != null && histCoords.length > 0) {
    const lastHist = histCoords[histCoords.length - 1];
    const predX = toX(predYear);
    const predY = toY(predVal);
    projPathD = `M ${lastHist.x} ${lastHist.y} L ${predX} ${predY}`;
  }

  // Y-axis ticks
  const yTicks = [
    minWage,
    Math.round(minWage + wageRange * 0.33),
    Math.round(minWage + wageRange * 0.66),
    maxWage,
  ];

  return (
    <div className="chart-card-box">
      <div className="chart-header-row">
        <div>
          <h3 className="chart-heading">{t('wage_chart.heading')}</h3>
          <p className="chart-subheading">
            {t('wage_chart.subheading_active')}
          </p>
        </div>
        {isExtrapolation && (
          <span className="extrapolation-badge" title={t('wage_chart.extrapolation_title')}>
            {t('wage_chart.extrapolation_badge')}
          </span>
        )}
      </div>

      <div className="wage-chart-svg-wrap">
        <svg
          viewBox={`0 0 ${chartW} ${chartH}`}
          width="100%"
          height="220"
          role="img"
          aria-label={t('wage_chart.aria_chart')}
        >
          {/* Y Grid lines and tick labels */}
          {yTicks.map((val, idx) => {
            const y = toY(val);
            return (
              <g key={idx}>
                <line x1={padLeft} y1={y} x2={chartW - padRight} y2={y} stroke="#e5e7eb" strokeWidth="1" strokeDasharray="3 3" />
                <text x={padLeft - 8} y={y + 3.5} textAnchor="end" fontSize="10.5" fill="#6b7280">
                  {fmtRs(val, 0)}
                </text>
              </g>
            );
          })}

          {/* X Axis */}
          <line
            x1={padLeft}
            y1={chartH - padBottom}
            x2={chartW - padRight}
            y2={chartH - padBottom}
            stroke="#cbd5e1"
            strokeWidth="1.5"
          />

          {/* X Ticks for Years */}
          {Array.from({ length: maxYear - minYear + 1 }, (_, i) => minYear + i).map((yr) => {
            const x = toX(yr);
            const isPredYr = yr === predYear;
            return (
              <g key={yr}>
                <line x1={x} y1={chartH - padBottom} x2={x} y2={chartH - padBottom + 4} stroke="#94a3b8" strokeWidth="1.5" />
                <text
                  x={x}
                  y={chartH - padBottom + 16}
                  textAnchor="middle"
                  fontSize={isPredYr ? '10.5' : '10'}
                  fontWeight={isPredYr ? '700' : '500'}
                  fill={isPredYr ? '#0284c7' : '#6b7280'}
                >
                  {yr}
                </text>
              </g>
            );
          })}

          {/* Predicted Error Band (Whisker line for 90% range) */}
          {predLow != null && predHigh != null && (
            <g>
              <line
                x1={toX(predYear)}
                y1={toY(predLow)}
                x2={toX(predYear)}
                y2={toY(predHigh)}
                stroke="#38bdf8"
                strokeWidth="4"
                strokeLinecap="round"
                opacity="0.75"
              />
              <line
                x1={toX(predYear) - 4}
                y1={toY(predLow)}
                x2={toX(predYear) + 4}
                y2={toY(predLow)}
                stroke="#0284c7"
                strokeWidth="2"
              />
              <line
                x1={toX(predYear) - 4}
                y1={toY(predHigh)}
                x2={toX(predYear) + 4}
                y2={toY(predHigh)}
                stroke="#0284c7"
                strokeWidth="2"
              />
            </g>
          )}

          {/* Historical Survey Line */}
          <path d={histPathD} fill="none" stroke="#059669" strokeWidth="2.5" strokeLinejoin="round" />

          {/* Projected Line to 2026 */}
          {projPathD && (
            <path
              d={projPathD}
              fill="none"
              stroke="#0284c7"
              strokeWidth="2"
              strokeDasharray="4 3"
              strokeLinejoin="round"
            />
          )}

          {/* Historical Data Dots */}
          {histCoords.map((pt) => (
            <g key={pt.year}>
              <circle cx={pt.x} cy={pt.y} r="3.5" fill="#059669" stroke="#ffffff" strokeWidth="1.5" />
            </g>
          ))}

          {/* Predicted Point Marker */}
          {predVal != null && (
            <g>
              <circle
                cx={toX(predYear)}
                cy={toY(predVal)}
                r="5.5"
                fill="#0284c7"
                stroke="#ffffff"
                strokeWidth="2"
              />
              <text
                x={toX(predYear)}
                y={toY(predVal) - 9}
                textAnchor="middle"
                fontSize="10"
                fontWeight="700"
                fill="#0369a1"
              >
                {fmtRs(predVal, 0)}
              </text>
            </g>
          )}
        </svg>
      </div>

      <div className="wage-chart-footer-legend">
        <div className="wage-legend-entry">
          <span className="wage-legend-line-survey" />
          <span>{t('wage_chart.legend_observed')}</span>
        </div>
        <div className="wage-legend-entry">
          <span className="wage-legend-dot-pred" />
          <span>{t('wage_chart.legend_predicted', { predYear })}</span>
        </div>
      </div>
    </div>
  );
}
