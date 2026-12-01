import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { computeDonutSegments } from '../../utils/metrics';

export default function CostDonut({ items = [], totalAmount = 0 }) {
  __useUiLocale();
  const [hoveredIdx, setHoveredIdx] = useState(null);

  const segments = useMemo(() => {
    return computeDonutSegments(items, 45);
  }, [items]);

  return (
    <div className="donut-component-card">
      <div className="card-head">
        <h4>{__uiTranslate("Operational Outlay Categorization")}</h4>
        <span className="tag">{__uiTranslate("Empirical DOA Model")}</span>
      </div>

      <div className="donut-layout-split">
        {/* SVG Donut */}
        <div className="donut-chart-view">
          <div className="donut-svg-box">
            <svg viewBox="0 0 130 130" width="100%" height="100%">
              <g transform="rotate(-90 65 65)">
                {__uiTranslate(segments.map((seg, idx) => {
                  const isHovered = hoveredIdx === idx;
                  return (
                    <circle
                      key={idx}
                      cx="65"
                      cy="65"
                      r="45"
                      fill="transparent"
                      stroke={seg.color}
                      strokeWidth={isHovered ? "18" : "15"}
                      strokeDasharray={seg.strokeDasharray}
                      strokeDashoffset={seg.strokeDashoffset}
                      onMouseEnter={() => setHoveredIdx(idx)}
                      onMouseLeave={() => setHoveredIdx(null)}
                      style={{
                        cursor: 'pointer',
                        transition: 'stroke-width 0.2s ease, opacity 0.2s ease',
                        opacity: hoveredIdx !== null && !isHovered ? 0.6 : 1
                      }}
                    />
                  );
                }))}
              </g>
            </svg>

            <div className="donut-center-kpi">
              <span className="center-lbl">{__uiTranslate("Total Outlay")}</span>
              <span className="center-val">{__uiTranslate(" LKR ")}{__uiTranslate(Math.round(totalAmount).toLocaleString())}
              </span>
            </div>
          </div>
        </div>

        {/* Legend List */}
        <div className="donut-legend-wrap">
          {__uiTranslate(items.map((item, idx) => {
            const isHovered = hoveredIdx === idx;
            return (
              <div
                key={idx}
                className={`legend-row-item ${isHovered ? 'hovered' : ''}`}
                onMouseEnter={() => setHoveredIdx(idx)}
                onMouseLeave={() => setHoveredIdx(null)}
              >
                <div className="legend-left">
                  <span className="color-dot" style={{ background: item.color }} />
                  <span className="item-name">{__uiTranslate(item.name)}</span>
                </div>
                <div className="legend-right">
                  <span className="item-pct">{__uiTranslate(item.pct.toFixed(1))}{__uiTranslate("%")}</span>
                  <span className="item-amount">{__uiTranslate("LKR ")}{__uiTranslate(Math.round(item.amount).toLocaleString())}</span>
                </div>
              </div>
            );
          }))}
        </div>
      </div>
    </div>
  );
}
