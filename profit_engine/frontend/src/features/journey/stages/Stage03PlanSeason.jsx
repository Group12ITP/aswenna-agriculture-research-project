import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import { Calendar, Sun, CloudRain, Clock, AlertTriangle, Check, ArrowRight, ArrowLeft, Sparkles, BookOpen } from 'lucide-react';
import YearRing from '../components/YearRing.jsx';
import { DoaPlanningReference } from '../components/DoaReference.jsx';
import { useJourneyStore } from '../state/journeyStore.js';
import { MONTH_NAMES } from '../../../services/timingParser.js';
import { weekToDate } from '../../../services/journeyPlanner.js';

export default function Stage03PlanSeason({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const selectedSeason = useJourneyStore(s => s.selectedSeason);
  const plantingDate = useJourneyStore(s => s.plantingDate);
  const calendarData = useJourneyStore(s => s.calendarData);
  const journeyPlan = useJourneyStore(s => s.journeyPlan);

  const setSeason = useJourneyStore(s => s.setSeason);
  const setPlantingDate = useJourneyStore(s => s.setPlantingDate);

  // Extract season windows for the current scenario
  const seasonWindows = useMemo(() => {
    if (!calendarData || !calendarData.scenarios) return [];
    const scenario = calendarData.scenarios[0] || {};
    return scenario.season_windows || [];
  }, [calendarData]);

  // Current active season window
  const activeSeasonWindow = useMemo(() => {
    return seasonWindows.find(w => w.season.toLowerCase() === selectedSeason.toLowerCase()) || seasonWindows[0] || null;
  }, [seasonWindows, selectedSeason]);

  // Parse planting date into Month and Week
  const { plantMonth, plantWeek } = useMemo(() => {
    const d = new Date(plantingDate || new Date());
    const m = isNaN(d.getMonth()) ? 10 : d.getMonth() + 1;
    const day = isNaN(d.getDate()) ? 15 : d.getDate();
    const w = Math.min(4, Math.floor((day - 1) / 7) + 1);
    return { plantMonth: m, plantWeek: w };
  }, [plantingDate]);

  // When farmer clicks a week in YearRing, compute approximate calendar date
  const handleSelectTime = (month, week) => {
    const year = new Date().getFullYear();
    const isoDate = weekToDate(year, month, week);
    setPlantingDate(isoDate);

    // Auto-align season if appropriate
    if (month >= 10 || month <= 3) {
      if (selectedSeason !== 'maha') setSeason('maha');
    } else {
      if (selectedSeason !== 'yala') setSeason('yala');
    }
  };

  const weatherList = calendarData?.weather_by_month || [];
  const sourceYear = calendarData?.source_year || 'year not recorded';

  return (
    <div className="stage-page-layout">
      {/* Stage Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 3 of 11")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Plan Your Cultivation Season")}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Calibrate your planting window with Sri Lanka's monsoon weather cycles and Department of Agriculture crop calendar guidelines. ")}</p>

        {/* Why This Matters Callout */}
        <div className="why-matters-callout" role="note">
          <div className="callout-icon-wrap">
            <Sparkles size={18} className="text-emerald-400" />
          </div>
          <div className="callout-body">
            <strong>{__uiTranslate("Why this matters:")}</strong>{__uiTranslate(" Synchronizing planting with optimal rainfall onset ensures strong seedling establishment, minimizes irrigation pumping costs, and prevents pest outbreaks associated with untimely rains. ")}</div>
        </div>
      </div>

      {/* Season Toggle Tabs */}
      <div className="season-selector-card">
        <div className="season-tabs-row" role="tablist" aria-label={__uiTranslate("Select Cultivation Season")}>
          <button
            type="button"
            role="tab"
            aria-selected={selectedSeason === 'maha'}
            className={`season-tab-btn ${selectedSeason === 'maha' ? 'active' : ''}`}
            onClick={() => setSeason('maha')}
          >
            <div className="season-tab-badge">{__uiTranslate("Maha Season")}</div>
            <div className="season-tab-details">
              <strong>{__uiTranslate("Northeast Monsoon Cycle (October – March)")}</strong>
              <p>{__uiTranslate("Primary agricultural season with higher rainfall and cooler night temperatures")}</p>
            </div>
            {__uiTranslate(selectedSeason === 'maha' && <Check size={18} className="text-emerald-400 ml-auto" />)}
          </button>

          <button
            type="button"
            role="tab"
            aria-selected={selectedSeason === 'yala'}
            className={`season-tab-btn ${selectedSeason === 'yala' ? 'active' : ''}`}
            onClick={() => setSeason('yala')}
          >
            <div className="season-tab-badge">{__uiTranslate("Yala Season")}</div>
            <div className="season-tab-details">
              <strong>{__uiTranslate("Southwest Monsoon Cycle (April – September)")}</strong>
              <p>{__uiTranslate("Dry-zone minor season requiring regulated irrigation management")}</p>
            </div>
            {__uiTranslate(selectedSeason === 'yala' && <Check size={18} className="text-emerald-400 ml-auto" />)}
          </button>
        </div>
      </div>

      {/* Recommended Planting Window Card */}
      {__uiTranslate(activeSeasonWindow && (
        <div className="recommended-window-banner" role="region" aria-label={__uiTranslate("Recommended Planting Window")}>
          <div className="window-icon-box">
            <Calendar size={22} className="text-emerald-400" />
          </div>

          <div className="window-content">
            <div className="window-header-row">
              <span className="window-label-chip">{__uiTranslate("DOA Recommended Planting Window")}</span>
              <span className="badge-approximate">{__uiTranslate("approximate (DOA calendar)")}</span>
              <span className="badge-source-year">{__uiTranslate("DOA calendar, ")}{__uiTranslate(sourceYear)}</span>
            </div>

            <h3 className="window-dates-title">
              {__uiTranslate(MONTH_NAMES[activeSeasonWindow.plant_from.month])}{__uiTranslate(" Week ")}{__uiTranslate(activeSeasonWindow.plant_from.week)}{__uiTranslate(" — ")}{__uiTranslate(MONTH_NAMES[activeSeasonWindow.plant_to.month])}{__uiTranslate(" Week ")}{__uiTranslate(activeSeasonWindow.plant_to.week)}
            </h3>

            <p className="window-desc">{__uiTranslate(" Calibrated for ")}{__uiTranslate(selectedCrop)}{__uiTranslate(" in ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone)}{__uiTranslate(" zone) to maximize solar radiation during bulb development and avoid heavy rains during curing. ")}</p>
          </div>
        </div>
      ))}

      {/* Interactive 12-Month Year Ring Dial */}
      <div className="year-ring-section-card">
        <h3 className="year-ring-section-title">{__uiTranslate("Interactive 12-Month Seasonal Dial")}</h3>
        <p className="year-ring-section-subtitle">{__uiTranslate(" Click any month and week (W1 – W4) below to set or adjust your planting date. Notice the weather patterns and highlighted green recommended window. ")}</p>

        <YearRing
          selectedSeason={selectedSeason}
          seasonWindows={seasonWindows}
          weatherByMonth={weatherList}
          selectedMonth={plantMonth}
          selectedWeek={plantWeek}
          sourceYear={sourceYear}
          onSelectTime={handleSelectTime}
        />
      </div>

      {/* Exact Date Picker Input */}
      <div className="exact-date-picker-card">
        <div className="date-picker-info">
          <Clock size={18} className="text-emerald-400" />
          <div>
            <strong>{__uiTranslate("Specific Planting Calendar Date")}</strong>
            <p>{__uiTranslate("Select your planned day in the ground or nursery seeding day")}</p>
          </div>
        </div>

        <input
          type="date"
          value={plantingDate}
          onChange={(e) => setPlantingDate(e.target.value)}
          className="planting-date-native-input"
          aria-label={__uiTranslate("Planned planting date")}
        />
      </div>

      <DoaPlanningReference crop={selectedCrop} district={selectedDistrict} season={selectedSeason} plantingDate={plantingDate} />

      {/* Stage Navigation Footer */}
      <div className="stage-bottom-action-panel">
        <button
          type="button"
          onClick={onBack}
          className="stage-back-btn"
          aria-label={__uiTranslate("Return to Stage 2: Locate")}
        >
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Back to Location")}</span>
        </button>

        <div className="selection-status-snippet">
          <span className="status-label">{__uiTranslate("Season:")}</span>
          <strong className="status-value">{__uiTranslate(selectedSeason.toUpperCase())}</strong>
          <span className="status-divider">{__uiTranslate("•")}</span>
          <span className="status-label">{__uiTranslate("Planting:")}</span>
          <strong className="status-value">{__uiTranslate(plantingDate)}</strong>
        </div>

        <button
          type="button"
          disabled={!plantingDate}
          onClick={onNext}
          className="stage-next-btn"
          aria-label={__uiTranslate("Proceed to Stage 4: Prepare Land")}
        >
          <span>{__uiTranslate("Next: Prepare Land")}</span>
          <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}
