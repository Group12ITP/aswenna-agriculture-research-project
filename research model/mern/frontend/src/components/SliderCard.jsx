import React from 'react';
import { useT } from '../i18n/LanguageContext';

export default function SliderCard({
  id,
  title,
  icon,
  value,
  unit,
  min,
  max,
  step = 1,
  isOverridden,
  onDrag,
  onReset,
  showReset = true,
  statusLabel,
  disabled = false,
  children,
}) {
  const { t } = useT();
  const isNull = value === null || value === undefined;
  const displayVal = isNull
    ? t('sim.no_data')
    : typeof value === 'number'
    ? (step < 1 ? value.toFixed(1) : Math.round(value).toLocaleString())
    : value;

  return (
    <div className={`param-card ${isNull ? 'is-null' : ''}`} id={`card-slider-${id}`}>
      <div className="param-card-top">
        <div className="param-meta-wrap">
          <div className="param-icon-box">{icon}</div>
          <div>
            <div className="param-title-text">{title}</div>
            <div className="param-main-val">
              <span>{displayVal}</span> {!isNull && <span className="val-unit">{unit}</span>}
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center' }}>
          {isNull ? (
            <span className="param-status-tag" style={{ background: '#f3f4f6', color: '#6b7280' }}>{t('sim.no_data')}</span>
          ) : statusLabel ? (
            <span className="param-status-tag ml-default">{statusLabel}</span>
          ) : (
            <span className={`param-status-tag ${isOverridden ? 'override' : 'ml-default'}`}>
              {isOverridden ? t('slider.your_override') : t('slider.ml_default_tag')}
            </span>
          )}

          {showReset && isOverridden && (
            <button
              className="btn-slider-reset"
              onClick={onReset}
              title={t('slider.reset_to_default', { title })}
            >
              ↺
            </button>
          )}
        </div>
      </div>

      <div className="slider-wrap">
        <input
          type="range"
          className="range-slider"
          id={`slider-${id}`}
          min={min}
          max={max}
          step={step}
          value={isNull ? min : value}
          disabled={isNull || disabled}
          onChange={(e) => onDrag(e.target.value)}
          style={isNull ? { opacity: 0.4, cursor: 'not-allowed' } : {}}
        />
        <div className="slider-limits">
          <span>{min}</span>
          <span>{max}</span>
        </div>
      </div>
      {children}
    </div>
  );
}

