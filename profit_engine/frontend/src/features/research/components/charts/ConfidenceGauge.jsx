import React from 'react';
import { useT } from '../../i18n/LanguageContext';

function formatLabel(label) {
  if (!label) return '';
  return label
    .replace(/^tomato___/i, '')
    .replace(/^paddy___/i, '')
    .replace(/^rice___/i, '')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function ConfidenceGauge({ result }) {
  const { t } = useT();

  if (!result || result.supported === false) {
    return (
      <div className="chart-card-box">
        <div className="chart-header-row">
          <div>
            <h3 className="chart-heading">{t('gauge.heading')}</h3>
            <p className="chart-subheading">{t('gauge.subheading_empty')}</p>
          </div>
        </div>
        <div className="chart-empty-state">
          <span>{t('gauge.empty_state')}</span>
        </div>
      </div>
    );
  }

  const top3 = result.top3 || [];
  const topItem = top3[0];
  const topProb = topItem ? topItem.probability : 0;
  const pct = Math.round(topProb * 100);
  const thresholdVal = typeof result.threshold === 'number' ? result.threshold : 0.6;
  const threshPct = Math.round(thresholdVal * 100);
  const isAccepted = Boolean(result.accepted);

  // SVG Gauge (Semi-circle arc)
  // Arc parameters: cx=100, cy=95, r=70, from angle 180 (left) to 0 (right)
  const cx = 100;
  const cy = 95;
  const r = 70;
  const strokeWidth = 14;

  // Polar to cartesian
  const polarToCartesian = (centerX, centerY, radius, angleInDegrees) => {
    const angleInRadians = ((angleInDegrees - 180) * Math.PI) / 180.0;
    return {
      x: centerX + radius * Math.cos(angleInRadians),
      y: centerY + radius * Math.sin(angleInRadians),
    };
  };

  const describeArc = (x, y, radius, startAngle, endAngle) => {
    const start = polarToCartesian(x, y, radius, endAngle);
    const end = polarToCartesian(x, y, radius, startAngle);
    const largeArcFlag = endAngle - startAngle <= 180 ? '0' : '1';
    return ['M', start.x, start.y, 'A', radius, radius, 0, largeArcFlag, 0, end.x, end.y].join(' ');
  };

  const bgPath = describeArc(cx, cy, r, 0, 180);
  const fillDegrees = Math.max(1, Math.min(180, (topProb) * 180));
  const fillPath = describeArc(cx, cy, r, 0, fillDegrees);

  // Threshold angle and point
  const threshAngle = thresholdVal * 180;
  const threshInner = polarToCartesian(cx, cy, r - strokeWidth / 2 - 3, threshAngle);
  const threshOuter = polarToCartesian(cx, cy, r + strokeWidth / 2 + 3, threshAngle);

  return (
    <div className="chart-card-box">
      <div className="chart-header-row">
        <div>
          <h3 className="chart-heading">{t('gauge.heading')}</h3>
          <p className="chart-subheading">{t('gauge.subheading_active')}</p>
        </div>
        <span className={`status-pill ${isAccepted ? 'success' : 'warn'}`}>
          {isAccepted ? t('gauge.status_accepted') : t('gauge.status_not_sure')}
        </span>
      </div>

      <div className="gauge-chart-layout">
        {/* Semi-circular gauge */}
        <div className="gauge-visual-wrap">
          <svg
            viewBox="0 0 200 120"
            width="100%"
            height="130"
            role="img"
            aria-label={t('gauge.aria_gauge', { pct })}
          >
            {/* Background Arc */}
            <path
              d={bgPath}
              fill="none"
              stroke="#e2ece5"
              strokeWidth={strokeWidth}
              strokeLinecap="round"
            />

            {/* Filled Probability Arc */}
            <path
              d={fillPath}
              fill="none"
              stroke={isAccepted ? '#059669' : '#d97706'}
              strokeWidth={strokeWidth}
              strokeLinecap="round"
              style={{ transition: 'all 0.5s ease' }}
            />

            {/* Threshold Marker Line */}
            <line
              x1={threshInner.x}
              y1={threshInner.y}
              x2={threshOuter.x}
              y2={threshOuter.y}
              stroke="#dc2626"
              strokeWidth="2.5"
            />

            {/* Center Text */}
            <text x={cx} y={cy - 12} textAnchor="middle" fontSize="26" fontWeight="800" fill="#122e22">
              {pct}%
            </text>
            <text x={cx} y={cy + 6} textAnchor="middle" fontSize="11" fill="#5e7b6e">
              {t('gauge.top_prediction_label')}
            </text>

            {/* Range markers */}
            <text x="24" y="112" textAnchor="middle" fontSize="10" fill="#9ca3af">0%</text>
            <text x="176" y="112" textAnchor="middle" fontSize="10" fill="#9ca3af">100%</text>
          </svg>

          <div className="gauge-thresh-legend">
            <span className="thresh-line-sample" />
            <span>{t('gauge.threshold_legend', { threshPct })}</span>
          </div>
        </div>

        {/* Top Predictions Bar List */}
        <div className="gauge-bars-wrap">
          <h4 className="top-predictions-title">{t('gauge.top_predictions_title')}</h4>
          <div className="top-predictions-list">
            {top3.map((item, idx) => {
              const itemPct = Math.round(item.probability * 100);
              const isTop = idx === 0;
              return (
                <div key={idx} className="prediction-bar-item">
                  <div className="prediction-bar-meta">
                    <span className={`pred-label-text ${isTop ? 'highlight' : ''}`}>
                      {formatLabel(item.label)}
                    </span>
                    <strong className="pred-pct-text">{(item.probability * 100).toFixed(1)}%</strong>
                  </div>
                  <div className="prediction-bar-track">
                    <div
                      className="prediction-bar-fill"
                      style={{
                        width: `${itemPct}%`,
                        backgroundColor: isTop ? (isAccepted ? '#059669' : '#d97706') : '#94a3b8',
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
