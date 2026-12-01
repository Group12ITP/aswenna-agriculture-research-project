import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import { FlaskConical, Calendar, ShoppingCart, Sparkles, ArrowRight, ArrowLeft, Leaf, Shield, Check, Info } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import PersistentField from '../three/PersistentField.jsx';

export default function Stage06Feed({ onNext, onBack }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const selectedDistrict = useJourneyStore(s => s.selectedDistrict);
  const selectedZone = useJourneyStore(s => s.selectedZone);
  const acreage = useJourneyStore(s => s.acreage);
  const plantingDate = useJourneyStore(s => s.plantingDate);
  const fertilizerType = useJourneyStore(s => s.fertilizerType);
  const setFertilizerType = useJourneyStore(s => s.setFertilizerType);
  const journeyPlan = useJourneyStore(s => s.journeyPlan);

  const [isSprinkling, setIsSprinkling] = useState(false);
  const [activeTab, setActiveTab] = useState('chemical'); // 'chemical' | 'organic'
  const [completedDoses, setCompletedDoses] = useState({ fert_1: true });

  const toggleDose = (id) => {
    setCompletedDoses(prev => ({ ...prev, [id]: !prev[id] }));
  };

  const handleApplyClick = () => {
    setIsSprinkling(true);
  };

  // 1. Fertilizer Schedule from JourneyPlan
  const fertilizerSchedule = useMemo(() => {
    if (journeyPlan?.fertilizer?.schedule && journeyPlan.fertilizer.schedule.length > 0) {
      return journeyPlan.fertilizer.schedule;
    }

    return [];
  }, [journeyPlan, plantingDate, acreage]);

  // 2. Shopping List (Aggregated quantities in kg)
  const shoppingList = useMemo(() => {
    let ureaTotal = 0;
    let tspTotal = 0;
    let mopTotal = 0;

    for (const item of fertilizerSchedule) {
      ureaTotal += item.scaledTotal.urea;
      tspTotal += item.scaledTotal.tsp;
      mopTotal += item.scaledTotal.mop;
    }

    return {
      urea: Math.round(ureaTotal * 10) / 10,
      tsp: Math.round(tspTotal * 10) / 10,
      mop: Math.round(mopTotal * 10) / 10,
      organicCompostTons: 'Not recorded'
    };
  }, [fertilizerSchedule, acreage]);

  return (
    <div className="stage-page-layout">
      {/* 1. Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 6 of 11 • Nutrient Management")}</div>
        <h1 className="stage-main-title">{__uiTranslate("Feed Your Crop: ")}{__uiTranslate(selectedCrop)}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Nutrient entries from the selected calendar plan mapped to actual calendar dates from your planting date (")}{__uiTranslate(plantingDate)}{__uiTranslate("). ")}</p>
      </div>

      {/* 2. Insight Callout */}
      <div className="stage-callout-card">
        <div className="callout-icon-box">
          <Sparkles size={20} />
        </div>
        <div className="callout-body">
          <h4 className="callout-title">{__uiTranslate("Split Application Rule")}</h4>
          <p className="callout-text">{__uiTranslate(" Calendar entries are historical reference information. Confirm current fertilizer needs against soil tests and crop-specific extension guidance; the cost model does not prescribe nutrient doses. ")}</p>
        </div>
      </div>

      {/* 3. Main Split View Grid */}
      <div className="stage-two-col-grid">
        {/* Left Column: Schedule & Shopping List */}
        <div className="stage-controls-col">
          {/* A. Regime Selector (Standard Urea vs Ammonium Sulphate vs Organic) */}
          <section className="form-section-card">
            <div className="section-card-header">
              <FlaskConical size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Nutrient Regime & Sources")}</h3>
                <p className="section-subtext">{__uiTranslate("Choose your nitrogen source and organic integration")}</p>
              </div>
            </div>

            <div className="options-two-grid">
              <div
                onClick={() => setFertilizerType('urea')}
                className={`choice-tile ${fertilizerType === 'urea' ? 'selected' : ''}`}
                tabIndex={0}
                role="radio"
                aria-checked={fertilizerType === 'urea'}
                onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setFertilizerType('urea'); }}
              >
                <div className="tile-badge">{__uiTranslate("Standard DOA")}</div>
                <h4 className="tile-title">{__uiTranslate("Urea Based Regime (46% N)")}</h4>
                <p className="tile-desc">{__uiTranslate("High-concentration nitrogen prills. Standard recommendation for Sri Lankan non-saline soils.")}</p>
              </div>

              <div
                onClick={() => setFertilizerType('ammonium_sulphate')}
                className={`choice-tile ${fertilizerType === 'ammonium_sulphate' ? 'selected' : ''}`}
                tabIndex={0}
                role="radio"
                aria-checked={fertilizerType === 'ammonium_sulphate'}
                onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') setFertilizerType('ammonium_sulphate'); }}
              >
                <div className="tile-badge neutral">{__uiTranslate("Saline / High Sulphur")}</div>
                <h4 className="tile-title">{__uiTranslate("Ammonium Sulphate (21% N + 24% S)")}</h4>
                <p className="tile-desc">{__uiTranslate("Supplies essential sulphur for pungency in Alliums (Onions) and Brassicas, especially on coastal sandy tracts.")}</p>
              </div>
            </div>
          </section>

          {/* B. Fertilizer Shopping List (Quantities Only, NO Prices) */}
          <section className="form-section-card">
            <div className="section-card-header">
              <ShoppingCart size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Nutrient Shopping List (Total for ")}{__uiTranslate(acreage)} {__uiTranslate(acreage === 1 ? 'Acre' : 'Acres')}{__uiTranslate(")")}</h3>
                <p className="section-subtext">{__uiTranslate("Required chemical and organic quantities across the whole season")}</p>
              </div>
            </div>

            <div className="fertilizer-shopping-grid">
              <div className="shopping-nutrient-card">
                <span className="nutrient-symbol">{__uiTranslate("N")}</span>
                <span className="nutrient-qty">{__uiTranslate(fertilizerSchedule.length ? `${shoppingList.urea} kg` : 'Unavailable')}</span>
                <span className="nutrient-name">
                  {__uiTranslate(fertilizerType === 'ammonium_sulphate' ? 'Ammonium Sulphate' : 'Urea (46% N)')}
                </span>
                <span className="nutrient-sub">{__uiTranslate("Vegetative vigor")}</span>
              </div>

              <div className="shopping-nutrient-card">
                <span className="nutrient-symbol p-type">{__uiTranslate("P")}</span>
                <span className="nutrient-qty">{__uiTranslate(fertilizerSchedule.length ? `${shoppingList.tsp} kg` : 'Unavailable')}</span>
                <span className="nutrient-name">{__uiTranslate("Triple Superphosphate (TSP)")}</span>
                <span className="nutrient-sub">{__uiTranslate("Root establishment")}</span>
              </div>

              <div className="shopping-nutrient-card">
                <span className="nutrient-symbol k-type">{__uiTranslate("K")}</span>
                <span className="nutrient-qty">{__uiTranslate(fertilizerSchedule.length ? `${shoppingList.mop} kg` : 'Unavailable')}</span>
                <span className="nutrient-name">{__uiTranslate("Muriate of Potash (MOP)")}</span>
                <span className="nutrient-sub">{__uiTranslate("Bulb size & stress tolerance")}</span>
              </div>

              <div className="shopping-nutrient-card organic-type">
                <span className="nutrient-symbol org-type">{__uiTranslate("Org")}</span>
                <span className="nutrient-qty">{__uiTranslate(shoppingList.organicCompostTons)}</span>
                <span className="nutrient-name">{__uiTranslate("Decomposed Compost")}</span>
                <span className="nutrient-sub">{__uiTranslate("Soil organic carbon")}</span>
              </div>
            </div>
          </section>

          {/* C. Fertilizer Calendar Schedule (Dated Timeline) */}
          <section className="form-section-card">
            <div className="section-card-header">
              <Calendar size={18} className="section-icon" />
              <div>
                <h3 className="section-title">{__uiTranslate("Dated Application Timeline")}</h3>
                <p className="section-subtext">{__uiTranslate("Calculated from planting on ")}{__uiTranslate(plantingDate)}</p>
              </div>
            </div>

            <div className="fertilizer-timeline-stack">
              {__uiTranslate(fertilizerSchedule.map((dose, index) => {
                const isChecked = !!completedDoses[dose.id];
                return (
                  <div key={dose.id} className={`dose-card ${isChecked ? 'completed' : ''}`}>
                    <div className="dose-header-row">
                      <div className="dose-title-group">
                        <span className="dose-number">{__uiTranslate("Step ")}{__uiTranslate(index + 1)}</span>
                        <h4 className="dose-name">{__uiTranslate(dose.label)}</h4>
                      </div>
                      <div className="dose-date-badge">
                        <Calendar size={13} />
                        <span>{__uiTranslate(dose.applicationDate)}</span>
                      </div>
                    </div>

                    <div className="dose-rates-chips">
                      {__uiTranslate(dose.scaledTotal.urea > 0 && (
                        <span className="rate-chip n-chip">
                          <strong>{__uiTranslate(dose.scaledTotal.urea)}{__uiTranslate(" kg")}</strong> {__uiTranslate(fertilizerType === 'ammonium_sulphate' ? 'Ammon. Sulph.' : 'Urea')}
                        </span>
                      ))}
                      {__uiTranslate(dose.scaledTotal.tsp > 0 && (
                        <span className="rate-chip p-chip">
                          <strong>{__uiTranslate(dose.scaledTotal.tsp)}{__uiTranslate(" kg")}</strong>{__uiTranslate(" TSP ")}</span>
                      ))}
                      {__uiTranslate(dose.scaledTotal.mop > 0 && (
                        <span className="rate-chip k-chip">
                          <strong>{__uiTranslate(dose.scaledTotal.mop)}{__uiTranslate(" kg")}</strong>{__uiTranslate(" MOP ")}</span>
                      ))}
                    </div>

                    {__uiTranslate(dose.notes && (
                      <p className="dose-guidance-text">{__uiTranslate(dose.notes)}</p>
                    ))}

                    <div className="dose-footer-action">
                      <button
                        type="button"
                        onClick={() => toggleDose(dose.id)}
                        className={`dose-check-btn ${isChecked ? 'checked' : ''}`}
                      >
                        <Check size={14} />
                        <span>{__uiTranslate(isChecked ? 'Marked as Applied' : 'Mark as Applied')}</span>
                      </button>
                    </div>
                  </div>
                );
              }))}
            </div>
          </section>
        </div>

        {/* Right Column: Persistent 3D Field View */}
        <div className="stage-field-col">
          <div className="sticky-field-wrapper">
            <div className="field-panel-header">
              <span className="panel-label">{__uiTranslate("Live 3D Agronomic Plot")}</span>
              <div className="panel-actions">
                <button
                  type="button"
                  onClick={handleApplyClick}
                  disabled={isSprinkling}
                  className="apply-fertilizer-btn"
                  title={__uiTranslate("Sprinkle fertilizer granules onto the field")}
                >
                  <Sparkles size={14} />
                  <span>{__uiTranslate(isSprinkling ? 'Sprinkling Prills...' : 'Apply Fertilizer (3D)')}</span>
                </button>
              </div>
            </div>
            <PersistentField
              isFertilizing={isSprinkling}
              onFertilizerComplete={() => setIsSprinkling(false)}
            />
          </div>
        </div>
      </div>

      {/* 4. Bottom Navigation Bar */}
      <div className="stage-bottom-action-panel">
        <button type="button" onClick={onBack} className="stage-back-btn">
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Stage 5: Planting & Seeds")}</span>
        </button>

        <button type="button" onClick={onNext} className="stage-next-btn">
          <span>{__uiTranslate("Stage 7: Water & Weather")}</span>
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
