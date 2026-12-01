import { calendarPests } from '../../../services/journeyCalendarView.js';
import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { Shield, Sparkles, ArrowRight, ArrowLeft, Eye, Leaf, Umbrella } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import PersistentField from '../three/PersistentField.jsx';

export default function Stage08Protect({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const calendarData = useJourneyStore(s => s.calendarData);

  const [filterType, setFilterType] = useState('All');
  const [selectedPestKey, setSelectedPestKey] = useState('thrips');
  const [inspectMode, setInspectMode] = useState(false);
  const [showRainShelter, setShowRainShelter] = useState(true);

  const activePestsList = useMemo(() => calendarPests(calendarData), [calendarData]);
  const categories = ['All', ...new Set(activePestsList.map(p => p.type))];
  const effectiveFilter = categories.includes(filterType) ? filterType : 'All';
  const filteredPests = effectiveFilter === 'All' ? activePestsList : activePestsList.filter(p => p.type === effectiveFilter);
  const activePest = filteredPests.find(p => p.id === selectedPestKey) || filteredPests[0];

  return (
    <div className="stage-page-layout">
      {/* 1. Stage Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 8 of 11 • Integrated Pest Management (IPM)")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Protect Your ")}{__uiTranslate(selectedCrop)}{__uiTranslate(" Crop")}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Calendar pests and diseases to monitor in ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone)}{__uiTranslate(" zone). ")}</p>
      </div>

      {/* 2. Educational Insight Callout */}
      <div className="stage-callout-card">
        <div className="callout-icon-box">
          <Sparkles size={20} />
        </div>
        <div className="callout-body">
          <h4 className="callout-title">{__uiTranslate("Spray by Threshold, Not by Calendar")}</h4>
          <p className="callout-text">{__uiTranslate(" Routine calendar spraying breeds chemical resistance and wipes out natural predators. This application lists historical calendar entries and does not provide a current treatment threshold or spray prescription. ")}</p>
        </div>
      </div>

      {/* 3. Main Split View Grid */}
      <div className="stage-two-col-grid">
        {/* Left Column: Pest Catalog & IPM Guide */}
        <div className="stage-controls-col">
          {/* A. Pest Category Tabs */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Shield size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Common Pests & Pathogens")}</h3>
                <p className="section-subtext">{__uiTranslate("Listed for ")}{__uiTranslate(selectedCrop)}{__uiTranslate(" in the selected historical calendar")}</p>
              </div>
            </div>

            <div className="pest-category-tabs">
              {__uiTranslate(categories.map(tab => (
                <button
                  key={tab}
                  type="button"
                  className={`pest-tab-btn ${effectiveFilter === tab ? 'active' : ''}`}
                  onClick={() => setFilterType(tab)}
                >
                  {__uiTranslate(tab === 'All' ? 'All Threats' : `${tab} Threats`)}
                </button>
              )))}
            </div>

            <div className="pest-cards-grid">
              {filteredPests.length === 0 && <p>{__uiTranslate("No pests or diseases are listed in the selected calendar.")}</p>}
              {__uiTranslate(filteredPests.map((pest) => {
                const isSelected = activePest?.id === pest.id;
                return (
                  <div
                    key={pest.id}
                    onClick={() => setSelectedPestKey(pest.id)}
                    className={`pest-item-card ${isSelected ? 'highlight' : ''}`}
                    tabIndex={0}
                    role="button"
                    onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setSelectedPestKey(pest.id); }}
                  >
                    <div className="pest-card-header">
                      <div>
                        <span className="pest-name">{__uiTranslate(pest.name)}</span>
                        <span style={{ display: 'block', fontSize: '11px', color: '#64748b' }}>{__uiTranslate(pest.sinhala)}</span>
                      </div>
                      <span className="pest-damage-badge">{__uiTranslate(pest.type)}</span>
                    </div>

                    <p style={{ fontSize: '12px', color: '#475569', margin: '4px 0 0 0', lineHeight: 1.4 }}>
                      <strong>{__uiTranslate("Symptoms:")}</strong> {__uiTranslate(pest.symptoms)}
                    </p>

                    <div className="pest-ipm-box">
                      <strong>{__uiTranslate("Category:")}</strong> {__uiTranslate(pest.type)}
                    </div>
                  </div>
                );
              }))}
            </div>
          </section>

          {/* B. Active Selected Threat Detail Card */}
          {__uiTranslate(activePest && (
            <section className="form-section-card" style={{ borderLeft: '4px solid #059669' }}>
              <div className="section-card-header">
                <Leaf size={18} className="section-icon" />
                <div>
                  <h3 className="section-title">{__uiTranslate("Calendar Pest Context: ")}{__uiTranslate(activePest.name)}</h3>
                  <p className="section-subtext">{__uiTranslate("Recorded calendar context and management notes")}</p>
                </div>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <div style={{ padding: '12px', borderRadius: '10px', background: '#ecfdf5', border: '1px solid #a7f3d0' }}>
                  <strong style={{ fontSize: '12px', color: '#065f46', display: 'block', marginBottom: '2px' }}>{__uiTranslate(" Field inspection ")}</strong>
                  <p style={{ fontSize: '12px', color: '#064e3b', margin: 0, lineHeight: 1.45 }}>
                    {__uiTranslate(activePest.biological)}
                  </p>
                </div>

                <div style={{ padding: '12px', borderRadius: '10px', background: '#fffbeb', border: '1px solid #fde68a' }}>
                  <strong style={{ fontSize: '12px', color: '#92400e', display: 'block', marginBottom: '2px' }}>{__uiTranslate(" Treatment guidance ")}</strong>
                  <p style={{ fontSize: '12px', color: '#78350f', margin: 0, lineHeight: 1.45 }}>
                    {__uiTranslate(activePest.etl)}
                  </p>
                </div>
              </div>
            </section>
          ))}

          {/* C. Rain Shelter Protection Card */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Umbrella size={18} className="section-icon" style={{ color: '#0284c7' }} />
              <div>
                <h3 className="section-title">{__uiTranslate("Rain Shelter Protection (Low Polythene Tunnel)")}</h3>
                <p className="section-subtext">{__uiTranslate("DOA standard rain-shelter structure against fungal blight and splash pathogens")}</p>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
              <p style={{ margin: 0, fontSize: '12px', color: '#475569', lineHeight: 1.5 }}>{__uiTranslate(" Heavy rain spreads Anthracnose, Downy Mildew, and Purple Blotch through soil splash. Installing a UV-stabilized polythene rain shelter shields delicate vegetative foliage while preserving air circulation. ")}</p>

              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '12px 14px',
                borderRadius: '12px',
                background: showRainShelter ? '#ecfdf5' : '#f8fafc',
                border: showRainShelter ? '1.5px solid #059669' : '1px solid #e2e8f0'
              }}>
                <div>
                  <strong style={{ display: 'block', fontSize: '13px', color: showRainShelter ? '#065f46' : '#1e293b' }}>
                    {__uiTranslate(showRainShelter ? 'Rain Shelter Built & Shielding Field' : 'Build Rain Shelter (3D)')}
                  </strong>
                  <span style={{ fontSize: '11px', color: '#64748b' }}>
                    {__uiTranslate(showRainShelter ? 'Arched galvanized hoops with 150-micron UV film erected' : 'Click to build rain shelter tunnel over your field plot')}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setShowRainShelter(!showRainShelter)}
                  style={{
                    padding: '6px 14px',
                    borderRadius: '8px',
                    background: showRainShelter ? '#059669' : '#0284c7',
                    color: '#ffffff',
                    border: 'none',
                    fontWeight: 600,
                    fontSize: '12px',
                    cursor: 'pointer'
                  }}
                >
                  {__uiTranslate(showRainShelter ? 'Remove Shelter' : 'Build Shelter')}
                </button>
              </div>
            </div>
          </section>
        </div>

        {/* Right Column: Persistent 3D Field */}
        <div className="stage-field-col">
          <div className="sticky-field-wrapper">
            <div className="field-panel-header">
              <span className="panel-label">{__uiTranslate("Live 3D Agronomic Plot")}</span>
              <div style={{ display: 'flex', gap: '6px' }}>
                <button
                  type="button"
                  onClick={() => setShowRainShelter(!showRainShelter)}
                  className={`field-btn ${showRainShelter ? 'active' : ''}`}
                  title={__uiTranslate("Build or remove protective low polythene tunnel")}
                >
                  <Umbrella size={14} />
                  <span>{__uiTranslate(showRainShelter ? 'Shelter On' : 'Build Shelter')}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setInspectMode(!inspectMode)}
                  className={`field-btn ${inspectMode ? 'active' : ''}`}
                >
                  <Eye size={14} />
                  <span>{__uiTranslate(inspectMode ? 'Close Canopy' : 'Inspect Foliage')}</span>
                </button>
              </div>
            </div>

            <PersistentField
              crop={selectedCrop}
              stage={8}
              daysSincePlanting={60}
              tilth="furrows"
              inspectPests={inspectMode}
              forceTunnel={showRainShelter}
            />
          </div>
        </div>
      </div>

      {/* 4. Stage Navigation Footer */}
      <div className="stage-bottom-action-panel">
        <button
          type="button"
          onClick={onBack}
          className="stage-back-btn"
          aria-label={__uiTranslate("Return to Stage 7: Water")}
        >
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Back: Water & Weather")}</span>
        </button>

        <div className="selection-status-snippet">
          <span className="status-label">{__uiTranslate("IPM Protocol:")}</span>
          <strong className="status-value">{__uiTranslate(activePest?.name)}</strong>
          <span className="status-divider">{__uiTranslate("•")}</span>
          <span className="status-label">{__uiTranslate("Severity:")}</span>
          <strong className="status-value">{__uiTranslate(activePest?.severity)}</strong>
        </div>

        <button
          type="button"
          onClick={onNext}
          className="stage-next-btn"
          aria-label={__uiTranslate("Proceed to Stage 9: Harvest")}
        >
          <span>{__uiTranslate("Next: Harvest Window")}</span>
          <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}
