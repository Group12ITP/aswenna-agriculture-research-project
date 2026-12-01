import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import { Sparkles, Calendar, CheckSquare, Check, ArrowRight, ArrowLeft, Award, Scale, Sun, Package, Trophy } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import PersistentField from '../three/PersistentField.jsx';

export default function Stage09Harvest({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const acreage = useJourneyStore(s => s.acreage);
  const plantingDate = useJourneyStore(s => s.plantingDate);
  const calendarData = useJourneyStore(s => s.calendarData);
  const journeyPlan = useJourneyStore(s => s.journeyPlan);

  const [harvestCelebrated, setHarvestCelebrated] = useState(false);
  const [checkedIndices, setCheckedIndices] = useState({
    neck_fall: true,
    scale_drying: true,
    foliage_color: false,
    soil_dry: true
  });

  const toggleIndex = (key) => {
    setCheckedIndices(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const isPaddy = selectedCrop.toLowerCase().includes('paddy');
  const isChilli = selectedCrop.toLowerCase().includes('chilli');
  const isMaize = selectedCrop.toLowerCase().includes('maize');

  // Crop-specific maturity checklist
  const maturityIndices = useMemo(() => [
    { key: 'crop_guidance', title: 'Review crop and variety maturity guidance', desc: 'Use a crop-specific reference; maturity indicators differ between grains, bulbs, roots, and fruits.' },
    { key: 'market_grade', title: 'Confirm the intended market grade', desc: 'Check buyer requirements and the intended fresh or stored use before harvest.' },
    { key: 'field_check', title: 'Inspect the field before choosing a harvest date', desc: 'Calendar dates are planning estimates rather than a measurement of crop maturity.' }
  ], []);

  // Harvest date window
  const harvestPlan = journeyPlan?.harvest || {
    expectedStartDate: 'Unavailable',
    expectedEndDate: 'Unavailable',
    durationDays: 'Not recorded'
  };

  // Reference Yield
  const refYieldText = journeyPlan?.doaReferenceYield?.label || 'Reference yield unavailable in the selected calendar';

  return (
    <div className="stage-page-layout">
      {/* 1. Stage Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 9 of 11 • Harvest Window & Maturity")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Harvesting Your ")}{__uiTranslate(selectedCrop)}{__uiTranslate(" Crop")}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Verify maturity indices, execute proper curing protocols, and achieve premium grade quality in ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(". ")}</p>
      </div>

      {/* 2. Educational Insight Callout */}
      <div className="stage-callout-card">
        <div className="callout-icon-box">
          <Sparkles size={20} />
        </div>
        <div className="callout-body">
          <h4 className="callout-title">{__uiTranslate("Use Crop-Specific Post-Harvest Guidance")}</h4>
          <p className="callout-text">{__uiTranslate(" Curing and storage methods differ by crop and intended use. This application does not establish a storage-life gain or a universal drying schedule. ")}</p>
        </div>
      </div>

      {/* 3. Main Split View Grid */}
      <div className="stage-two-col-grid">
        {/* Left Column: Maturity Indices & Curing */}
        <div className="stage-controls-col">
          {/* A. Harvest Calendar Window Card */}
          <section className="form-section-card" style={{ background: 'linear-gradient(135deg, #ecfdf5 0%, #ffffff 100%)', borderColor: '#a7f3d0' }}>
            <div className="section-card-header">
              <Calendar size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Estimated Harvest Window")}</h3>
                <p className="section-subtext">{__uiTranslate("Calculated from planting date (")}{__uiTranslate(plantingDate)}{__uiTranslate(")")}</p>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '12px 16px', background: '#ffffff', borderRadius: '12px', border: '1px solid #e2e8f0' }}>
              <div>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#047857', textTransform: 'uppercase' }}>{__uiTranslate("Target Period")}</span>
                <h4 style={{ fontFamily: 'var(--font-heading)', fontSize: '18px', fontWeight: 800, color: '#0f172a', margin: '2px 0 0 0' }}>
                  {__uiTranslate(harvestPlan.expectedStartDate || 'Unavailable')}{__uiTranslate(" — ")}{__uiTranslate(harvestPlan.expectedEndDate || 'Unavailable')}
                </h4>
              </div>
              <span style={{ fontSize: '12px', fontWeight: 700, color: '#065f46', background: '#ecfdf5', border: '1px solid #a7f3d0', padding: '4px 10px', borderRadius: '20px' }}>
                {__uiTranslate(harvestPlan.durationDays)}
              </span>
            </div>
          </section>

          {/* B. Maturity Indices Checklist */}
          <section className="form-section-card">
            <div className="section-card-header">
              <CheckSquare size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Field Maturity Checklist")}</h3>
                <p className="section-subtext">{__uiTranslate("Check off each physical indicator before cutting or pulling")}</p>
              </div>
            </div>

            <div className="maturity-checklist-grid">
              {__uiTranslate(maturityIndices.map((idx) => {
                const isChecked = !!checkedIndices[idx.key];
                return (
                  <div
                    key={idx.key}
                    onClick={() => toggleIndex(idx.key)}
                    className={`maturity-card ${isChecked ? 'checked' : ''}`}
                    tabIndex={0}
                    role="checkbox"
                    aria-checked={isChecked}
                    onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') toggleIndex(idx.key); }}
                  >
                    <div className="check-box-indicator">
                      {__uiTranslate(isChecked ? <Check size={16} /> : <div className="empty-box" />)}
                    </div>
                    <div>
                      <strong style={{ fontSize: '13px', color: '#0f172a', display: 'block', marginBottom: '2px' }}>
                        {__uiTranslate(idx.title)}
                      </strong>
                      <p style={{ fontSize: '11.5px', color: '#64748b', margin: 0, lineHeight: 1.4 }}>
                        {__uiTranslate(idx.desc)}
                      </p>
                    </div>
                  </div>
                );
              }))}
            </div>
          </section>

          {/* C. Post-Harvest Curing & Storage Steps */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Package size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Post-Harvest Curing & Packaging Protocol")}</h3>
                <p className="section-subtext">{__uiTranslate("Planning checklist; confirm crop-specific handling requirements")}</p>
              </div>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <div style={{ padding: '10px 14px', borderRadius: '10px', background: '#f8fafc', border: '1px solid #e2e8f0', fontSize: '12px', color: '#334155' }}>
                <strong>{__uiTranslate("Step 1: Review handling requirements")}</strong>
                <p style={{ margin: '2px 0 0 0', color: '#64748b' }}>{__uiTranslate("Confirm whether your crop requires curing, cooling, or prompt sale; avoid applying bulb-curing instructions to fresh fruit or vegetables.")}</p>
              </div>

              <div style={{ padding: '10px 14px', borderRadius: '10px', background: '#f8fafc', border: '1px solid #e2e8f0', fontSize: '12px', color: '#334155' }}>
                <strong>{__uiTranslate("Step 2: Confirm storage conditions")}</strong>
                <p style={{ margin: '2px 0 0 0', color: '#64748b' }}>{__uiTranslate("Check crop-specific temperature, ventilation, moisture, and trimming guidance with a local extension officer.")}</p>
              </div>

              <div style={{ padding: '10px 14px', borderRadius: '10px', background: '#f8fafc', border: '1px solid #e2e8f0', fontSize: '12px', color: '#334155' }}>
                <strong>{__uiTranslate("Step 3: Confirm packaging")}</strong>
                <p style={{ margin: '2px 0 0 0', color: '#64748b' }}>{__uiTranslate("Select packaging suited to the crop, handling route, and buyer requirements.")}</p>
              </div>
            </div>
          </section>
        </div>

        {/* Right Column: Persistent 3D Field & Celebration */}
        <div className="stage-field-col">
          <div className="sticky-field-wrapper">
            <div className="field-panel-header">
              <span className="panel-label">{__uiTranslate("Live 3D Agronomic Plot")}</span>
              <button
                type="button"
                onClick={() => setHarvestCelebrated(!harvestCelebrated)}
                className="apply-fertilizer-btn"
                style={{ background: 'linear-gradient(135deg, #d97706, #b45309)' }}
              >
                <Trophy size={14} />
                <span>{__uiTranslate(harvestCelebrated ? 'Harvest Celebrated!' : 'Celebrate Harvest')}</span>
              </button>
            </div>

            <PersistentField
              crop={selectedCrop}
              stage={9}
              daysSincePlanting={90}
              tilth="furrows"
              isHarvestCelebrating={harvestCelebrated}
              onHarvestCelebrateComplete={() => setHarvestCelebrated(false)}
            />

            {/* Reference Yield Banner */}
            <div style={{
              padding: '14px 18px',
              borderRadius: '16px',
              background: '#ffffff',
              border: '1px solid #e2e8f0',
              boxShadow: '0 2px 6px rgba(0,0,0,0.04)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between'
            }}>
              <div>
                <span style={{ fontSize: '11px', fontWeight: 700, color: '#64748b', textTransform: 'uppercase' }}>{__uiTranslate(" DOA Reference Yield (")}{__uiTranslate(acreage)}{__uiTranslate(" ac) ")}</span>
                <strong style={{ display: 'block', fontSize: '15px', color: '#047857', marginTop: '2px' }}>
                  {__uiTranslate(refYieldText)}
                </strong>
              </div>
              <Award size={24} style={{ color: '#f59e0b' }} />
            </div>
          </div>
        </div>
      </div>

      {/* 4. Stage Navigation Footer */}
      <div className="stage-bottom-action-panel">
        <button
          type="button"
          onClick={onBack}
          className="stage-back-btn"
          aria-label={__uiTranslate("Return to Stage 8: Protect")}
        >
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Back: Protect Crop")}</span>
        </button>

        <div className="selection-status-snippet">
          <span className="status-label">{__uiTranslate("Maturity Status:")}</span>
          <strong className="status-value">{__uiTranslate("Ready for Harvest Window")}</strong>
          <span className="status-divider">{__uiTranslate("•")}</span>
          <span className="status-label">{__uiTranslate("Target:")}</span>
          <strong className="status-value">{__uiTranslate(harvestPlan.expectedStartDate)}</strong>
        </div>

        <button
          type="button"
          onClick={onNext}
          className="stage-next-btn"
          aria-label={__uiTranslate("Proceed to Stage 10: Sell & Profit")}
        >
          <span>{__uiTranslate("Next: Sell & Profit")}</span>
          <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}
