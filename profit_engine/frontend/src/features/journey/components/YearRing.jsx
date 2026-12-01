import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useMemo } from 'react';
import { motion } from 'framer-motion';
import { Sun, CloudSun, CloudRain, CloudLightning, Calendar, AlertTriangle, Check } from 'lucide-react';
import { MONTH_NAMES } from '../../../services/timingParser.js';

// Weather icon helper
function renderWeatherGlyph(pattern) {
  if (!pattern) return <Sun size={12} className="text-amber-400" />;
  const p = pattern.toLowerCase();
  if (p.includes('thunder')) return <CloudLightning size={12} className="text-purple-400" />;
  if (p.includes('rain')) return <CloudRain size={12} className="text-cyan-400" />;
  if (p.includes('cloud')) return <CloudSun size={12} className="text-amber-300" />;
  return <Sun size={12} className="text-amber-400" />;
}

export default function YearRing({
  selectedSeason = 'maha',
  seasonWindows = [],
  weatherByMonth = [],
  selectedMonth = 10,
  selectedWeek = 2,
  sourceYear = 2013,
  onSelectTime
}) {
  __useUiLocale();
  const months = useMemo(() => {
    return Array.from({ length: 12 }, (_, i) => i + 1);
  }, []);

  // Determine if a given (month, week) falls within the recommended season window
  const isWithinRecommendedWindow = useMemo(() => {
    return (m, w) => {
      if (!seasonWindows || seasonWindows.length === 0) return true;
      return seasonWindows.some(win => {
        const fromM = win.plant_from.month;
        const fromW = win.plant_from.week;
        const toM = win.plant_to.month;
        const toW = win.plant_to.week;

        // Same month check
        if (fromM === toM) {
          return m === fromM && w >= fromW && w <= toW;
        }

        // Multi-month range
        if (fromM < toM) {
          if (m === fromM) return w >= fromW;
          if (m === toM) return w <= toW;
          return m > fromM && m < toM;
        }

        // Wrap-around year range (e.g. Nov to Feb)
        if (m === fromM) return w >= fromW;
        if (m === toM) return w <= toW;
        return m > fromM || m < toM;
      });
    };
  }, [seasonWindows]);

  const activeWindowMatches = isWithinRecommendedWindow(selectedMonth, selectedWeek);

  return (
    <div className="year-ring-container" role="region" aria-label={__uiTranslate("12-Month Year Ring and Planting Window")}>
      {/* Header and Season Arcs Banner */}
      <div className="year-ring-header">
        <div className="season-arcs-legend">
          <div className="season-legend-pill maha">
            <span className="legend-indicator-dot maha" />
            <span className="legend-title">{__uiTranslate("Maha Monsoon Cycle (Oct – Mar)")}</span>
          </div>
          <div className="season-legend-pill yala">
            <span className="legend-indicator-dot yala" />
            <span className="legend-title">{__uiTranslate("Yala Monsoon Cycle (Apr – Sep)")}</span>
          </div>
        </div>

        <div className="source-year-tag" title={__uiTranslate("Ground truth reference source")}>
          <span>{__uiTranslate("DOA calendar, ")}{__uiTranslate(sourceYear)}</span>
        </div>
      </div>

      {/* 12-Month Interactive Horizontal Ring Track */}
      <div className="months-track-scroll">
        <div className="months-track-grid">
          {__uiTranslate(months.map(m => {
            const mName = MONTH_NAMES[m];
            const isMaha = m >= 10 || m <= 3;
            const weatherItem = weatherByMonth.find(w => w.month === m) || {};
            const isMonthActive = selectedMonth === m;

            return (
              <div
                key={m}
                className={`month-column-card ${isMaha ? 'season-maha' : 'season-yala'} ${isMonthActive ? 'active-month' : ''}`}
              >
                {/* Month Name & Weather Icons (h1, h2) */}
                <div className="month-card-header">
                  <span className="month-name-label">{__uiTranslate(mName)}</span>
                  <div className="month-weather-icons" title={__uiTranslate(`Half-month weather: ${weatherItem.h1 || 'sun'} / ${weatherItem.h2 || 'sun'}`)}>
                    <span title={__uiTranslate("First half (H1)")}>{__uiTranslate(renderWeatherGlyph(weatherItem.h1))}</span>
                    <span title={__uiTranslate("Second half (H2)")}>{__uiTranslate(renderWeatherGlyph(weatherItem.h2))}</span>
                  </div>
                </div>

                {/* 4 Weeks Buttons (W1, W2, W3, W4) */}
                <div className="month-weeks-grid">
                  {__uiTranslate([1, 2, 3, 4].map(w => {
                    const isSelected = selectedMonth === m && selectedWeek === w;
                    const inRecommended = isWithinRecommendedWindow(m, w);

                    return (
                      <button
                        key={w}
                        type="button"
                        onClick={() => onSelectTime && onSelectTime(m, w)}
                        className={`week-cell-btn ${isSelected ? 'selected' : ''} ${inRecommended ? 'recommended' : ''}`}
                        title={__uiTranslate(`${mName} Week ${w} ${inRecommended ? '(DOA Recommended Window)' : ''}`)}
                        aria-pressed={isSelected}
                      >
                        <span className="week-label">{__uiTranslate("W")}{__uiTranslate(w)}</span>
                        {__uiTranslate(inRecommended && (
                          <div className="rec-dot-indicator" title={__uiTranslate("Recommended planting window")} />
                        ))}
                        {__uiTranslate(isSelected && (
                          <motion.div
                            className="week-active-glow"
                            layoutId="activeWeekGlow"
                            transition={{ duration: 0.2 }}
                          />
                        ))}
                      </button>
                    );
                  }))}
                </div>
              </div>
            );
          }))}
        </div>
      </div>

      {/* Recommended Window Hint Badge & Status Bar */}
      <div className="year-ring-status-bar">
        <div className="selection-summary-text">
          <Calendar size={16} className="text-emerald-400 inline mr-2" />
          <span>{__uiTranslate(" Selected Planting Target: ")}<strong>{__uiTranslate(MONTH_NAMES[selectedMonth])}{__uiTranslate(" Week ")}{__uiTranslate(selectedWeek)}</strong>
          </span>
        </div>

        {__uiTranslate(activeWindowMatches ? (
          <div className="status-badge recommended-badge">
            <Check size={14} />
            <span>{__uiTranslate("Optimal Window (DOA calendar verified)")}</span>
          </div>
        ) : (
          <div className="status-badge warning-badge" role="alert">
            <AlertTriangle size={14} />
            <span>{__uiTranslate("Approximate: Outside recommended window (Farmer choice)")}</span>
          </div>
        ))}
      </div>

      {/* Warning banner if outside recommended window */}
      {__uiTranslate(!activeWindowMatches && (
        <div className="outside-window-alert" role="alert">
          <p>
            <strong>{__uiTranslate("Agronomic notice:")}</strong>{__uiTranslate(" Planting in ")}{__uiTranslate(MONTH_NAMES[selectedMonth])}{__uiTranslate(" Week ")}{__uiTranslate(selectedWeek)}{__uiTranslate(" is outside the standard Department of Agriculture monsoon planting window for this crop. Seedling germination and water demand may require supplementary irrigation. ")}</p>
        </div>
      ))}
    </div>
  );
}
