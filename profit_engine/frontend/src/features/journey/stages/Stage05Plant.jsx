import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import NurseryBedDetails from '../NurseryBedDetails.jsx';
import { DoaVarietyReference } from '../components/DoaReference.jsx';
import { resolvePlantingScenario, getJourneyPlantingDetails } from '../../../services/journeyPlanting.js';
import React, { useState, useMemo } from 'react';
import { Award, Clock, ArrowRight, ArrowLeft, Sparkles, Scale, ShieldCheck, Grid } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import PersistentField from '../three/PersistentField.jsx';

export default function Stage05Plant({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const acreage = useJourneyStore(s => s.acreage);
  const setAcreage = useJourneyStore(s => s.setAcreage);
  const selectedVarietyId = useJourneyStore(s => s.selectedVarietyId);
  const setVarietyId = useJourneyStore(s => s.setVarietyId);
  const calendarData = useJourneyStore(s => s.calendarData);

  const selectedScenario = useJourneyStore(s => s.selectedScenario);
  const scenario = resolvePlantingScenario(calendarData, selectedScenario);

  const [seedSource, setSeedSource] = useState('certified');
  const [plantingMethod, setPlantingMethod] = useState('transplanting');
  const [seedTypeIndex, setSeedTypeIndex] = useState(0);

  // 1. Varieties list from calendar
  const varietiesList = useMemo(() => {
    const rawVarieties = scenario?.varieties || [];
    if (rawVarieties.length > 0) {
      return rawVarieties.map(v => {
        let durationText = 'Not recorded';
        if (v.duration_days) {
          if (typeof v.duration_days === 'number') durationText = `${v.duration_days} days`;
          else if (v.duration_days.min && v.duration_days.max) durationText = `${v.duration_days.min}–${v.duration_days.max} days`;
        }

        let yieldText = 'Not recorded';
        if (v.yield_range_kg_ac) {
          const minT = (v.yield_range_kg_ac[0] / 1000).toFixed(1);
          const maxT = (v.yield_range_kg_ac[1] / 1000).toFixed(1);
          yieldText = `${minT}–${maxT} t/ac`;
        }

        return {
          id: v.id || v.name,
          name: v.name,
          ageGroup: v.age_group || 'Medium Duration',
          duration: durationText,
          yield: yieldText,
          resistance: v.resistance || 'Not recorded'
        };
      });
    }

    return [];
  }, [scenario]);

  const activeVariety = useMemo(() => {
    return varietiesList.find(v => v.id === selectedVarietyId) || varietiesList[0];
  }, [varietiesList, selectedVarietyId]);

  // 2. Seed Requirements from Calendar (strictly reading kg_ac)
  const seedOptions = useMemo(() => {
    const reqs = calendarData?.seed_requirement || [];
    if (reqs.length > 0) {
      const parsed = reqs.map(sr => {
        const parsedRate = sr.kg_ac ?? sr.rate_kg_ac ?? sr.rate_kg_per_ac;
        return {
          type: sr.type || sr.method || 'Standard Seed',
          ratePerAc: typeof parsedRate === 'number' && parsedRate > 0 ? parsedRate : null,
          notes: sr.notes || 'From selected calendar'
        };
      }).filter(sr => sr.ratePerAc > 0);

      if (parsed.length > 0) return parsed;
    }

    return [];
  }, [calendarData]);

  const activeSeedOption = seedOptions[seedTypeIndex] || seedOptions[0] || { type: 'Seed rate not recorded', ratePerAc: null, notes: 'Confirm with a local extension officer.' };
  // Accurately compute total kg based on actual ratePerAc and selected acreage
  const totalRequiredKg = activeSeedOption.ratePerAc === null ? null : Math.round(activeSeedOption.ratePerAc * acreage * 10) / 10;

  const plantingDetails = getJourneyPlantingDetails(calendarData, selectedScenario, acreage);

  // Accurate Acreage Presets
  const acreagePresets = [0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0];

  return (
    <div className="stage-page-layout">
      {/* 1. Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 5 of 11 • Planting & Cultivar Selection")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Planting & Seeds: ")}{__uiTranslate(selectedCrop)}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Select certified DOA varieties, calculate seed volume for ")}{__uiTranslate(acreage)}{__uiTranslate(" acres, and configure nursery duration and field spacing. ")}</p>
      </div>

      {/* 2. Insight Callout */}
      <div className="stage-callout-card">
        <div className="callout-icon-box">
          <Sparkles size={20} />
        </div>
        <div className="callout-body">
          <h4 className="callout-title">{__uiTranslate("Agronomic Best Practice")}</h4>
          <p className="callout-text">{__uiTranslate(" Check the seed label and crop-specific planting guidance before choosing seed. Cost or yield improvements from a seed choice are not estimated here. ")}</p>
        </div>
      </div>

      {/* 3. Main Two Column Grid */}
      <div className="stage-two-col-grid">
        {/* Left Column: Controls & Calculators */}
        <div className="stage-controls-col">
          <NurseryBedDetails />
          {/* A. Cultivar / Variety Picker */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Award size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Varieties Listed in the Selected Calendar")}</h3>
                <p className="section-subtext">{__uiTranslate("Calendar context: ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone)}{__uiTranslate(" zone)")}</p>
              </div>
            </div>

            <div className="cultivar-picker-grid">
              {__uiTranslate(varietiesList.length === 0 && <p>{__uiTranslate("No variety details are recorded in the selected calendar.")}</p>)}
              {__uiTranslate(varietiesList.map((v) => {
                const isSelected = activeVariety?.id === v.id;
                return (
                  <div
                    key={v.id}
                    onClick={() => setVarietyId(v.id)}
                    className={`cultivar-choice-card ${isSelected ? 'selected' : ''}`}
                    tabIndex={0}
                    role="radio"
                    aria-checked={isSelected}
                    onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setVarietyId(v.id); }}
                  >
                    <div className="cultivar-header">
                      <span className="cultivar-name">{__uiTranslate(v.name)}</span>
                      <span className="cultivar-age-badge">{__uiTranslate(v.ageGroup)}</span>
                    </div>

                    <div className="cultivar-stats-row">
                      <div className="stat-pill">
                        <Clock size={13} />
                        <span>{__uiTranslate(v.duration)}</span>
                      </div>
                      <div className="stat-pill">
                        <Scale size={13} />
                        <span>{__uiTranslate(v.yield)}</span>
                      </div>
                    </div>

                    <p className="cultivar-notes">{__uiTranslate(v.resistance)}</p>
                  </div>
                );
              }))}
            </div>
          </section>

          {/* B. Dynamic Seed Requirement Calculator */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Scale size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Seed Requirement Calculator")}</h3>
                <p className="section-subtext">{__uiTranslate("Quantities scaled directly for your farm size")}</p>
              </div>
            </div>

            {/* Acreage slider with exact quick-select chips */}
            <div className="acreage-control-box">
              <div className="acreage-meta-row">
                <span className="acreage-label">{__uiTranslate("Cultivation Acreage:")}</span>
                <span className="acreage-value-display">{__uiTranslate(acreage)} {__uiTranslate(acreage === 1 ? 'Acre' : 'Acres')}</span>
              </div>

              {/* Quick Select Buttons */}
              <div className="acreage-quick-row" style={{ display: 'flex', gap: '6px', marginBottom: '12px', flexWrap: 'wrap' }}>
                {__uiTranslate(acreagePresets.map((ac) => (
                  <button
                    key={`preset_${ac}`}
                    type="button"
                    onClick={() => setAcreage(ac)}
                    style={{
                      padding: '4px 10px',
                      borderRadius: '8px',
                      border: acreage === ac ? '2px solid #059669' : '1px solid #cbd5e1',
                      background: acreage === ac ? '#ecfdf5' : '#ffffff',
                      color: acreage === ac ? '#065f46' : '#475569',
                      fontWeight: acreage === ac ? 700 : 500,
                      fontSize: '12px',
                      cursor: 'pointer'
                    }}
                  >
                    {__uiTranslate(ac)}{__uiTranslate(" Ac ")}</button>
                )))}
              </div>

              {/* Linear Slider from 0.25 to 5.0 */}
              <div style={{ position: 'relative', width: '100%', paddingBottom: '22px' }}>
                <input
                  type="range"
                  min="0.25"
                  max="5.0"
                  step="0.25"
                  value={acreage}
                  onChange={(e) => setAcreage(parseFloat(e.target.value))}
                  className="acreage-slider"
                  aria-label={__uiTranslate("Cultivation Acreage Slider")}
                  style={{ width: '100%', cursor: 'pointer' }}
                />

                {/* Mathematically Exact Proportional Tick Labels */}
                <div style={{ position: 'relative', width: '100%', height: '16px', marginTop: '4px' }}>
                  {__uiTranslate([
                    { val: 0.25, label: '0.25 ac' },
                    { val: 1.0, label: '1.0 ac' },
                    { val: 2.0, label: '2.0 ac' },
                    { val: 3.0, label: '3.0 ac' },
                    { val: 4.0, label: '4.0 ac' },
                    { val: 5.0, label: '5.0 ac' }
                  ].map(({ val, label }) => {
                    const pct = ((val - 0.25) / (5.0 - 0.25)) * 100;
                    return (
                      <span
                        key={`tick_${val}`}
                        onClick={() => setAcreage(val)}
                        style={{
                          position: 'absolute',
                          left: `${pct}%`,
                          transform: 'translateX(-50%)',
                          fontSize: '11px',
                          fontWeight: acreage === val ? 700 : 500,
                          color: acreage === val ? '#059669' : '#94a3b8',
                          cursor: 'pointer',
                          whiteSpace: 'nowrap'
                        }}
                      >
                        {__uiTranslate(label)}
                      </span>
                    );
                  }))}
                </div>
              </div>
            </div>

            {/* Seed Type Selection (e.g. True seed vs Bulbs vs Tubers) */}
            {__uiTranslate(seedOptions.length > 1 && (
              <div className="seed-type-toggle-row">
                {__uiTranslate(seedOptions.map((opt, idx) => (
                  <button
                    key={`opt_${idx}`}
                    type="button"
                    onClick={() => setSeedTypeIndex(idx)}
                    className={`seed-type-btn ${seedTypeIndex === idx ? 'active' : ''}`}
                  >
                    <span className="type-title">{__uiTranslate(opt.type)}</span>
                    <span className="type-rate">{__uiTranslate(opt.ratePerAc.toLocaleString())}{__uiTranslate(" kg/ac")}</span>
                  </button>
                )))}
              </div>
            ))}

            {/* Total Required Banner */}
            <div className="seed-calculation-result-card">
              <div className="calc-number-box">
                <span className="calc-huge-number">{(__uiTranslate(totalRequiredKg === null ? 'Unavailable' : totalRequiredKg.toLocaleString()))}</span>
                <span className="calc-unit">{__uiTranslate("kg total")}</span>
              </div>
              <div className="calc-detail-box">
                <span className="calc-headline">
                  {__uiTranslate(activeSeedOption.type)}{__uiTranslate(" for ")}{__uiTranslate(acreage)} {__uiTranslate(acreage === 1 ? 'acre' : 'acres')}
                </span>
                <span className="calc-subtext">{__uiTranslate(" Calendar rate: ")}{(__uiTranslate(activeSeedOption.ratePerAc === null ? 'Unavailable' : activeSeedOption.ratePerAc.toLocaleString()))}{__uiTranslate(" kg/acre (")}{__uiTranslate(activeSeedOption.notes)}{__uiTranslate(") ")}</span>
              </div>
            </div>
          </section>

          {/* C. Seed Source & Seeding Technique */}
          <section className="form-section-card">
            <div className="section-card-header">
              <ShieldCheck size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Seed Source & Nursery Method")}</h3>
                <p className="section-subtext">{__uiTranslate("Choose your seed supply provenance and planting method")}</p>
              </div>
            </div>

            <div className="options-two-grid">
              <div
                onClick={() => setSeedSource('certified')}
                className={`choice-tile ${seedSource === 'certified' ? 'selected' : ''}`}
                tabIndex={0}
                role="radio"
                aria-checked={seedSource === 'certified'}
                onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setSeedSource('certified'); }}
              >
                <div className="tile-badge">{__uiTranslate("Check supplier certification")}</div>
                <h4 className="tile-title">{__uiTranslate("Certified Government Seed")}</h4>
                <p className="tile-desc">{__uiTranslate("Check germination, seed-health, and variety information on the supplier label.")}</p>
              </div>

              <div
                onClick={() => setSeedSource('farm_saved')}
                className={`choice-tile ${seedSource === 'farm_saved' ? 'selected' : ''}`}
                tabIndex={0}
                role="radio"
                aria-checked={seedSource === 'farm_saved'}
                onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setSeedSource('farm_saved'); }}
              >
                <div className="tile-badge neutral">{__uiTranslate("Farm Stock")}</div>
                <h4 className="tile-title">{__uiTranslate("Farm-Saved Seed Bulbs / Tubers")}</h4>
                <p className="tile-desc">{__uiTranslate("Zero external seed expense. Requires grading, sorting, and fungicide treatment.")}</p>
              </div>
            </div>

            <div className="options-two-grid" style={{ marginTop: '0.75rem' }}>
              <div
                onClick={() => setPlantingMethod('transplanting')}
                className={`choice-tile ${plantingMethod === 'transplanting' ? 'selected' : ''}`}
                tabIndex={0}
                role="radio"
                aria-checked={plantingMethod === 'transplanting'}
                onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setPlantingMethod('transplanting'); }}
              >
                <div className="tile-badge">{__uiTranslate("Recommended")}</div>
                <h4 className="tile-title">{__uiTranslate("Nursery Bed + Transplanting")}</h4>
                <p className="tile-desc">{__uiTranslate("Raise sturdy seedlings in a nursery, then transplant into prepared field.")}</p>
              </div>

              <div
                onClick={() => setPlantingMethod('direct')}
                className={`choice-tile ${plantingMethod === 'direct' ? 'selected' : ''}`}
                tabIndex={0}
                role="radio"
                aria-checked={plantingMethod === 'direct'}
                onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setPlantingMethod('direct'); }}
              >
                <div className="tile-badge neutral">{__uiTranslate("Direct Sown")}</div>
                <h4 className="tile-title">{__uiTranslate("Direct Seed / Tuber Planting")}</h4>
                <p className="tile-desc">{__uiTranslate("Direct placement into prepared ridges or furrows with optimal moisture.")}</p>
              </div>
            </div>
          </section>

          {/* D. Agronomic Field Spacing Card */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Grid size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Recommended Field Spacing")}</h3>
                <p className="section-subtext">{__uiTranslate("Department of Agriculture plant canopy geometry for ")}{__uiTranslate(selectedCrop)}</p>
              </div>
            </div>

            {plantingDetails.spacings.length ? <div className="spacing-display-banner" style={{ flexWrap: 'wrap', gap: 16 }}>
              {plantingDetails.spacings.map(spacing => <div className="spacing-item" key={spacing}>
                <span className="spacing-num" style={{ fontSize: 20 }}>{__uiTranslate(spacing)}</span>
                <span className="spacing-label">{__uiTranslate("Calendar field spacing")}</span>
              </div>)}
            </div> : <p className="section-subtext">{__uiTranslate("Field spacing is not specified for this scenario in the selected calendar.")}</p>}
            {scenario?.derived?.bed_management && <p className="section-subtext" style={{ marginTop: 12 }}>{__uiTranslate(scenario.derived.bed_management)}</p>}
          </section>
        </div>

        {/* Right Column: Persistent 3D Field */}
        <div className="stage-field-col">
          <div className="sticky-field-wrapper">
            <div className="field-panel-header">
              <span className="panel-label">{__uiTranslate("Live 3D Agronomic Plot")}</span>
              <span className="panel-sub">{__uiTranslate(acreage)}{__uiTranslate(" Ac • ")}{(__uiTranslate(activeVariety?.name || 'Variety not recorded'))}</span>
            </div>
            <PersistentField
              crop={selectedCrop}
              stage={5}
              daysSincePlanting={10}
              tilth="furrows"
            />
          </div>
        </div>
      </div>

      {/* 4. Bottom Navigation Bar */}
      <DoaVarietyReference crop={selectedCrop} activeVariety={activeVariety?.name} />

      <div className="stage-bottom-action-panel">
        <button type="button" onClick={onBack} className="stage-back-btn">
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Stage 4: Prepare Land")}</span>
        </button>

        <button type="button" onClick={onNext} className="stage-next-btn">
          <span>{__uiTranslate("Stage 6: Feed Crop")}</span>
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
