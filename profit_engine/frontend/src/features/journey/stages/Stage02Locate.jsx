import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useMemo } from 'react';
import { motion } from 'framer-motion';
import { MapPin, Droplets, CloudRain, Layers, AlertTriangle, Check, ArrowRight, ArrowLeft, Sparkles, HelpCircle } from 'lucide-react';
import SriLankaMap from '../../../components/map/SriLankaMap.jsx';
import { useJourneyStore } from '../state/journeyStore.js';
import { resolveZone, getAezPlainDescription, SRI_LANKA_DISTRICTS } from '../../../services/zoneResolver.js';
import { getAllCalendars } from '../../../services/calendarLoader.js';

export default function Stage02Locate({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const selectedIrrigation = useJourneyStore(s => s.selectedIrrigation);
  const selectedScenario = useJourneyStore(s => s.selectedScenario);
  const resolutionStatus = useJourneyStore(s => s.resolutionStatus);
  const resolutionCandidates = useJourneyStore(s => s.resolutionCandidates);
  const calendarData = useJourneyStore(s => s.calendarData);

  const setDistrict = useJourneyStore(s => s.setDistrict);
  const setZone = useJourneyStore(s => s.setZone);
  const setIrrigation = useJourneyStore(s => s.setIrrigation);
  const setScenario = useJourneyStore(s => s.setScenario);

  // Compute eligible districts for this crop from all available calendars
  const eligibleDistricts = useMemo(() => {
    // If Paddy, all 25 administrative districts across Sri Lanka are eligible
    if (/paddy/i.test(selectedCrop)) {
      return SRI_LANKA_DISTRICTS;
    }

    const matched = new Set();
    const allCals = getAllCalendars();
    const folder = selectedCrop.toLowerCase().replace(/\s+/g, '-');

    // 1. From region text in calendar JSON files
    for (const [key, data] of allCals.entries()) {
      if (key.startsWith(`${folder}/`) && !key.endsWith('ipm')) {
        for (const reg of data.regions || []) {
          const match = reg.match(/^([A-Za-z\s-]+?)(?:\s+[DILMWU]{2}|\s+District|\(|$)/);
          if (match) {
            matched.add(match[1].trim());
          }
        }
      }
    }

    // 2. From zoneResolver across all 25 districts
    for (const d of SRI_LANKA_DISTRICTS) {
      const res = resolveZone(selectedCrop, d);
      if (res && res.status !== 'no_calendar_for_district' && res.status !== 'no_calendar_for_crop') {
        matched.add(d);
      }
    }

    return Array.from(matched);
  }, [selectedCrop]);

  const handleDistrictClick = (districtName) => {
    setDistrict(districtName);
  };

  const scenariosList = useMemo(() => {
    if (calendarData && calendarData.scenarios) {
      return calendarData.scenarios.map(sc => {
        let friendlyDesc = 'Standard commercial field cultivation';
        if (sc.scenario === 'true_seed') friendlyDesc = 'Seed bulb production and certified seed heads';
        if (sc.scenario === 'third_season') friendlyDesc = 'Quick-turnaround cultivation in post-harvest rice stubble';
        if (sc.scenario === 'off_season') friendlyDesc = 'Off-season production with rain-shelter / polythene protection';

        return {
          key: sc.scenario,
          label: sc.label,
          desc: friendlyDesc,
          harvestType: sc.harvest_type
        };
      });
    }

    return [
      { key: 'main', label: 'Main Commercial Season', desc: 'Standard market production' }
    ];
  }, [calendarData]);

  // Candidate zone options if district is ambiguous (e.g. Badulla or Kurunegala)
  const isAmbiguous = resolutionStatus === 'ambiguous';

  return (
    <div className="stage-page-layout">
      {/* Stage Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 2 of 11")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Where is Your Field?")}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Select your cultivation district on the map, confirm your agro-ecological zone, and pick your irrigation regime. ")}</p>

        {/* Why This Matters Callout */}
        <div className="why-matters-callout" role="note">
          <div className="callout-icon-wrap">
            <Sparkles size={18} className="text-emerald-400" />
          </div>
          <div className="callout-body">
            <strong>{__uiTranslate("Why this matters:")}</strong>{__uiTranslate(" Sri Lanka features 46 distinct Agro-Ecological Regions. Rainfall volume, onset week, and drought risk vary greatly between Lowland Dry Plains and Up-Country Intermediate Basins. ")}</div>
        </div>
      </div>

      {/* Main 2-Column Workspace: Map on Left, Zone & Scenario Settings on Right */}
      <div className="locate-stage-grid">
        {/* Left Column: Interactive Map */}
        <div className="map-column-card">
          <div className="map-card-header">
            <div className="map-header-title">
              <MapPin size={18} className="text-emerald-400" />
              <span>{__uiTranslate("Sri Lanka District Selector")}</span>
            </div>
            <span className="selected-district-badge">
              {__uiTranslate(selectedDistrict || 'Click a district')}
            </span>
          </div>

          <label style={{ display: 'grid', gap: 8, padding: '12px 20px' }}>
            {__uiTranslate('District')}
            <select aria-label={__uiTranslate('District')} value={selectedDistrict} onChange={event => setDistrict(event.target.value)} style={{ padding: 12, borderRadius: 10, background: '#fff', color: '#172b22' }}>
              {SRI_LANKA_DISTRICTS.map(district => <option key={district} value={district}>{__uiTranslate(district)}</option>)}
            </select>
          </label>
          <div className="map-viewport-container">
            <SriLankaMap
              selectedDistrict={selectedDistrict}
              validDistricts={eligibleDistricts}
              cropName={selectedCrop}
              onSelectDistrict={handleDistrictClick}
            />
          </div>

          <div className="map-legend-footer">
            <div className="legend-item">
              <span className="legend-box glowing" />
              <span>{__uiTranslate("DOA Calendar Growing Zone")}</span>
            </div>
            <div className="legend-item">
              <span className="legend-box selected" />
              <span>{__uiTranslate("Selected Field Location")}</span>
            </div>
          </div>
        </div>

        {/* Right Column: Zone Disambiguation, Irrigation & Scenario */}
        <div className="settings-column-stack">
          {/* 1. Zone Disambiguation (Triggered if district spans multiple zones) */}
          {__uiTranslate(isAmbiguous ? (
            <div className="zone-disambiguation-card" role="region" aria-label={__uiTranslate("Zone disambiguation")}>
              <div className="disambiguation-header">
                <HelpCircle size={18} className="text-amber-400" />
                <div>
                  <h3 className="disambiguation-title">{__uiTranslate(" Which zone is your field in (")}{__uiTranslate(selectedDistrict)}{__uiTranslate(")? ")}</h3>
                  <p className="disambiguation-desc">
                    {__uiTranslate(selectedDistrict)}{__uiTranslate(" spans multiple agro-ecological zones with distinct monsoon rainfall patterns. Please choose your field's climatic area: ")}</p>
                </div>
              </div>

              <div className="zone-options-grid">
                {__uiTranslate(resolutionCandidates.map(cand => {
                  const isCandActive = selectedZone === cand.primaryZone;
                  return (
                    <button
                      key={cand.fileKey}
                      type="button"
                      className={`zone-candidate-btn ${isCandActive ? 'selected' : ''}`}
                      onClick={() => setZone(cand.primaryZone)}
                    >
                      <div className="candidate-top">
                        <span className="candidate-zone-tag">{__uiTranslate(cand.primaryZone.toUpperCase())}{__uiTranslate(" ZONE")}</span>
                        {__uiTranslate(isCandActive && <Check size={16} className="text-emerald-400" />)}
                      </div>

                      <div className="candidate-regions-list">
                        {__uiTranslate(cand.plainDescriptions.map((pd, i) => (
                          <div key={i} className="aez-snippet-row">
                            <strong className="aez-code-badge">{__uiTranslate(pd.code)}</strong>
                            <span className="aez-text">{__uiTranslate(pd.plainText)}</span>
                          </div>
                        )))}
                      </div>

                      <div className="candidate-footer">
                        <span>{__uiTranslate("Source: ")}{__uiTranslate(cand.sourceYear)}{__uiTranslate(" DOA Calendar")}</span>
                      </div>
                    </button>
                  );
                }))}
              </div>
            </div>
          ) : (resolutionStatus === 'no_calendar_for_district' || resolutionStatus === 'no_calendar_for_crop') ? (
            <div className="no-calendar-notice-card" role="alert">
              <AlertTriangle size={20} className="text-amber-400" />
              <div>
                <h4 style={{ color: '#92400e', margin: '0 0 6px 0', fontSize: '15px', fontWeight: 700 }}>{__uiTranslate(" No calendar guide for ")}{__uiTranslate(selectedCrop)}{__uiTranslate(" in ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(" yet ")}</h4>
                <p style={{ margin: 0, fontSize: '12px', color: '#475569', lineHeight: '1.5' }}>{__uiTranslate(" The Department of Agriculture has not published an official crop calendar poster for ")}{__uiTranslate(selectedCrop)}{__uiTranslate(" in this area. However, the rest of your journey — including ML Cultivation Cost estimation, Market Price forecasting, and Dedicated Economic Centre routes — remains fully functional! ")}</p>
              </div>
            </div>
          ) : (
            <div className="zone-confirmed-card">
              <div className="confirmed-icon-badge">
                <Check size={16} className="text-emerald-400" />
              </div>
              <div className="confirmed-details">
                <span className="confirmed-sub">{__uiTranslate("Calendar Zone Match")}</span>
                <strong className="confirmed-title">
                  {__uiTranslate(selectedDistrict)}{__uiTranslate(" — ")}{__uiTranslate(selectedZone ? selectedZone.toUpperCase() + ' ZONE' : 'Calendar match')}
                </strong>
                {__uiTranslate(calendarData && (
                  <span className="source-year-footnote">{__uiTranslate(" Source: Department of Agriculture Crop Calendar (")}{__uiTranslate(calendarData.source_year || 'year not recorded')}{__uiTranslate(") ")}</span>
                ))}
              </div>
            </div>
          ))}

          {/* 2. Irrigation Regime Choice */}
          <div className="control-section-card">
            <h3 className="section-card-title">{__uiTranslate("Irrigation Regime")}</h3>
            <p className="section-card-subtitle">{__uiTranslate(" Choose how your crop will receive water across the season. ")}</p>

            <div className="irrigation-toggle-grid">
              <button
                type="button"
                className={`irrigation-btn ${selectedIrrigation === 'irrigated' ? 'selected' : ''}`}
                onClick={() => setIrrigation('irrigated')}
              >
                <div className="irrigation-icon-wrap">
                  <Droplets size={20} className="text-cyan-400" />
                </div>
                <div>
                  <strong>{__uiTranslate("Irrigated Cultivation")}</strong>
                  <p>{__uiTranslate("Major / minor irrigation tank, canal scheme, or agro-well")}</p>
                </div>
                {__uiTranslate(selectedIrrigation === 'irrigated' && <Check size={16} className="text-emerald-400 ml-auto" />)}
              </button>

              <button
                type="button"
                className={`irrigation-btn ${selectedIrrigation === 'rainfed' ? 'selected' : ''}`}
                onClick={() => setIrrigation('rainfed')}
              >
                <div className="irrigation-icon-wrap">
                  <CloudRain size={20} className="text-blue-400" />
                </div>
                <div>
                  <strong>{__uiTranslate("Rain-fed Cultivation")}</strong>
                  <p>{__uiTranslate("Dependent purely on Maha/Yala monsoon rainfalls")}</p>
                </div>
                {__uiTranslate(selectedIrrigation === 'rainfed' && <Check size={16} className="text-emerald-400 ml-auto" />)}
              </button>
            </div>
          </div>

          {/* 3. Cultivation Scenario */}
          <div className="control-section-card">
            <h3 className="section-card-title">{__uiTranslate("Cultivation Scenario")}</h3>
            <p className="section-card-subtitle">{__uiTranslate(" Select the purpose and cultivation system for this crop. ")}</p>

            <div className="scenarios-list-stack">
              {__uiTranslate(scenariosList.map(sc => {
                const isSelected = selectedScenario === sc.key;
                return (
                  <button
                    key={sc.key}
                    type="button"
                    className={`scenario-choice-card ${isSelected ? 'selected' : ''}`}
                    onClick={() => setScenario(sc.key)}
                  >
                    <div className="scenario-card-header">
                      <strong>{__uiTranslate(sc.label)}</strong>
                      {__uiTranslate(isSelected && <Check size={16} className="text-emerald-400" />)}
                    </div>
                    <p className="scenario-card-desc">{__uiTranslate(sc.desc)}</p>
                  </button>
                );
              }))}
            </div>
          </div>
        </div>
      </div>

      {/* Stage Navigation Footer */}
      <div className="stage-bottom-action-panel">
        <button
          type="button"
          onClick={onBack}
          className="stage-back-btn"
          aria-label={__uiTranslate("Return to Stage 1: Choose")}
        >
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Back to Crop")}</span>
        </button>

        <div className="selection-status-snippet">
          <span className="status-label">{__uiTranslate("Location:")}</span>
          <strong className="status-value">{__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone)}{__uiTranslate(")")}</strong>
          <span className="status-divider">{__uiTranslate("•")}</span>
          <span className="status-label">{__uiTranslate("Irrigation:")}</span>
          <strong className="status-value">{__uiTranslate(selectedIrrigation)}</strong>
        </div>

        <button
          type="button"
          disabled={!selectedDistrict}
          onClick={onNext}
          className="stage-next-btn"
          aria-label={__uiTranslate("Proceed to Stage 3: Plan the Season")}
        >
          <span>{__uiTranslate("Next: Plan Season")}</span>
          <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}
