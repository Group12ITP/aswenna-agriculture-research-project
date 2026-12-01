import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { CheckSquare, Tractor, Shovel, Sparkles, Layers, ArrowRight, ArrowLeft, Info, Check } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import NurseryBedDetails from '../NurseryBedDetails.jsx';
import PersistentField from '../three/PersistentField.jsx';

const EQUIPMENT_OPTIONS = [
  {
    id: '2wheel',
    name: '2-Wheel Hand Tractor',
    sinhala: 'අත් ට්‍රැක්ටරය',
    desc: 'Versatile walk-behind power tiller with rotavator. Ideal for small-to-mid plots and wet paddy puddling.',
    badge: 'Popular for Smallholders',
    icon: Tractor
  },
  {
    id: '4wheel',
    name: '4-Wheel Heavy Tractor',
    sinhala: 'විශාල ට්‍රැක්ටරය',
    desc: 'High-speed deep disc ploughing and 9-tine harrowing. Best for dry-zone commercial acreage.',
    badge: 'Fastest Primary Tilth',
    icon: Tractor
  },
  {
    id: 'buffalo',
    name: 'Buffalo / Bullock Pair',
    sinhala: 'මී හරක් / ගව යුගල',
    desc: 'Traditional puddling and levelling. Zero diesel footprint; highly effective for soft lowland paddy mud.',
    badge: 'Zero Fuel Footprint',
    icon: Layers
  },
  {
    id: 'manual',
    name: 'Manual Mammoty Labor',
    sinhala: 'උදලු ශ්‍රමය',
    desc: 'Hand hoeing for bund trimming, bed formation, and precision nursery preparation.',
    badge: 'Essential for Bunds',
    icon: Shovel
  }
];

export default function Stage04PrepareLand({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const acreage = useJourneyStore(s => s.acreage);
  const journeyPlan = useJourneyStore(s => s.journeyPlan);

  const [selectedEquipment, setSelectedEquipment] = useState('2wheel');
  const [soilTilth, setSoilTilth] = useState('furrows');
  const [completedOps, setCompletedOps] = useState({
    plough: true,
    harrow: true,
    manure: false,
    bunds: false
  });

  const toggleOp = (key) => {
    setCompletedOps(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const isPaddy = selectedCrop.toLowerCase().includes('paddy');

  // Dynamic Land Preparation checklist derived from DOA calendar
  const operationsList = useMemo(() => {
    const rawOps = journeyPlan?.operations || [];
    const prepOps = rawOps.filter(op =>
      /plough|land|tillage|harrow|bed|bund|manure/i.test(op.label || op.key)
    );

    if (prepOps.length > 0) {
      return prepOps.map((op, idx) => ({
        key: op.key || `prep_${idx}`,
        title: op.label,
        desc: op.details || 'Standard Department of Agriculture land preparation recommendation.',
        timing: op.targetStartDate ? `Target: ${op.targetStartDate}` : 'Before planting'
      }));
    }

    return [{ key: 'no_source', title: 'Land preparation details unavailable',
      desc: 'No matching preparation operation was found in the selected calendar. Confirm crop-specific steps with a local extension officer.',
      timing: 'Not specified in the selected calendar' }];
  }, [journeyPlan]);

  return (
    <div className="stage-page-layout">
      {/* 1. Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 4 of 11 • Soil & Seedbed Preparation")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Prepare Your Land for ")}{__uiTranslate(selectedCrop)}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Ensure fertile soil tilth, optimal moisture retention, and uniform seed germination aligned with ")}{__uiTranslate(selectedDistrict)}{__uiTranslate(" (")}{__uiTranslate(selectedZone)}{__uiTranslate(" zone) field agronomy. ")}</p>
      </div>

      {/* 2. Educational Insight Callout */}
      <div className="stage-callout-card">
        <div className="callout-icon-box">
          <Sparkles size={20} />
        </div>
        <div className="callout-body">
          <h4 className="callout-title">{__uiTranslate("Why this matters")}</h4>
          <p className="callout-text">{__uiTranslate(" Preparation steps below use the selected calendar when available. This application does not quantify root development or water savings from land preparation. ")}</p>
        </div>
      </div>

      {/* 3. Main Split View: Left Controls, Right Persistent 3D Field */}
      <div className="stage-two-col-grid">
        {/* Left Column: Interactive Controls */}
        <div className="stage-controls-col">
          {/* A. 3D Soil Tilth State Selector */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Layers size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Field Tilth State (3D Preview)")}</h3>
                <p className="section-subtext">{__uiTranslate("Toggle how the soil bed appears in your 3D field")}</p>
              </div>
            </div>

            <div className="tilth-toggle-grid">
              <button
                type="button"
                onClick={() => setSoilTilth('rough')}
                className={`tilth-choice-btn ${soilTilth === 'rough' ? 'selected' : ''}`}
              >
                <span className="tilth-title">{__uiTranslate("Untilled Soil")}</span>
                <span className="tilth-sub">{__uiTranslate("Rough clods & stones")}</span>
              </button>

              <button
                type="button"
                onClick={() => setSoilTilth('furrows')}
                className={`tilth-choice-btn ${soilTilth === 'furrows' ? 'selected' : ''}`}
              >
                <span className="tilth-title">{__uiTranslate("Plowed Furrows")}</span>
                <span className="tilth-sub">{__uiTranslate("Deep ridge & furrow lines")}</span>
              </button>

              <button
                type="button"
                onClick={() => setSoilTilth(isPaddy ? 'flooded' : 'raised_beds')}
                className={`tilth-choice-btn ${soilTilth === (isPaddy ? 'flooded' : 'raised_beds') ? 'selected' : ''}`}
              >
                <span className="tilth-title">{__uiTranslate(isPaddy ? 'Flooded Mud Pad' : 'Raised Seedbeds')}</span>
                <span className="tilth-sub">{__uiTranslate(isPaddy ? 'Level muddy ponding' : 'Illustrative raised beds')}</span>
              </button>
            </div>
          </section>

          <NurseryBedDetails />

          {/* B. Land Preparation Operations Checklist */}
          <section className="form-section-card">
            <div className="section-card-header">
              <CheckSquare size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Department of Agriculture Operations")}</h3>
                <p className="section-subtext">{__uiTranslate("Check off each field milestone as you complete it")}</p>
              </div>
            </div>

            <div className="operations-checklist">
              {__uiTranslate(operationsList.map((op) => {
                const isChecked = !!completedOps[op.key];
                return (
                  <div
                    key={op.key}
                    onClick={() => toggleOp(op.key)}
                    className={`checklist-item-row ${isChecked ? 'completed' : ''}`}
                    role="checkbox"
                    aria-checked={isChecked}
                    tabIndex={0}
                    onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') toggleOp(op.key); }}
                  >
                    <div className="check-box-indicator">
                      {__uiTranslate(isChecked ? <Check size={16} /> : <div className="empty-box" />)}
                    </div>
                    <div className="check-body">
                      <div className="check-title-row">
                        <span className="op-title">{__uiTranslate(op.title)}</span>
                        <span className="op-timing-tag">{__uiTranslate(op.timing)}</span>
                      </div>
                      <p className="op-desc">{__uiTranslate(op.desc)}</p>
                    </div>
                  </div>
                );
              }))}
            </div>
          </section>

          {/* C. Equipment Selection (Links to ML Cost) */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Tractor size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Primary Tillage Equipment")}</h3>
                <p className="section-subtext">{__uiTranslate("Equipment selection is a planning preference; it does not change the cost prediction.")}</p>
              </div>
            </div>

            <div className="equipment-choice-grid">
              {__uiTranslate(EQUIPMENT_OPTIONS.map((equip) => {
                const isSelected = selectedEquipment === equip.id;
                const IconComponent = equip.icon;
                return (
                  <div
                    key={equip.id}
                    onClick={() => setSelectedEquipment(equip.id)}
                    className={`equipment-card ${isSelected ? 'selected' : ''}`}
                    tabIndex={0}
                    role="radio"
                    aria-checked={isSelected}
                    onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setSelectedEquipment(equip.id); }}
                  >
                    <div className="equip-top-row">
                      <div className="equip-icon-box">
                        <IconComponent size={18} />
                      </div>
                      <span className="equip-badge">{__uiTranslate(equip.badge)}</span>
                    </div>
                    <h4 className="equip-name">{__uiTranslate(equip.name)}</h4>
                    <span className="equip-sinhala">{__uiTranslate(equip.sinhala)}</span>
                    <p className="equip-desc">{__uiTranslate(equip.desc)}</p>
                  </div>
                );
              }))}
            </div>

            <div className="ml-cost-integration-note">
              <Info size={15} />
              <span>{__uiTranslate("Choose equipment to match your field conditions. Record local hire charges when planning your budget.")}</span>
            </div>
          </section>
        </div>

        {/* Right Column: Persistent 3D Field View */}
        <div className="stage-field-col">
          <div className="sticky-field-wrapper">
            <div className="field-panel-header">
              <span className="panel-label">{__uiTranslate("Live 3D Agronomic Plot")}</span>
              <span className="panel-sub">{__uiTranslate(acreage)}{__uiTranslate(" Acre • ")}{__uiTranslate(selectedCrop)}</span>
            </div>
            <PersistentField soilTilthOverride={soilTilth} />
          </div>
        </div>
      </div>

      {/* 4. Bottom Navigation Bar */}
      <div className="stage-bottom-action-panel">
        <button type="button" onClick={onBack} className="stage-back-btn">
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Stage 3: Plan Season")}</span>
        </button>

        <button type="button" onClick={onNext} className="stage-next-btn">
          <span>{__uiTranslate("Stage 5: Planting & Seeds")}</span>
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
