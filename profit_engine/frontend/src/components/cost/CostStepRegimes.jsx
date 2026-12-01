import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { CloudRain, Sun, Droplets, CloudSun, Calendar, Info, ArrowRight, ArrowLeft, Check } from 'lucide-react';
import { useCostStore } from '../../state/costStore';

export default function CostStepRegimes() {
  __useUiLocale();
  const selectedSeason = useCostStore(s => s.selectedSeason);
  const setSelectedSeason = useCostStore(s => s.setSelectedSeason);
  const selectedIrrigation = useCostStore(s => s.selectedIrrigation);
  const setSelectedIrrigation = useCostStore(s => s.setSelectedIrrigation);
  const selectedCrop = useCostStore(s => s.selectedCrop);
  const nextStep = useCostStore(s => s.nextStep);
  const prevStep = useCostStore(s => s.prevStep);

  return (
    <div className="cost-step-regimes-container">
      <div className="cost-step-head">
        <div className="cost-step-icon-badge">
          <Calendar size={22} />
        </div>
        <div>
          <h2>{__uiTranslate("Step 3: Cultivation Regimes")}</h2>
          <p>{__uiTranslate(" Configure monsoon seasonality and irrigation infrastructure for ")}<strong>{__uiTranslate(selectedCrop)}</strong>{__uiTranslate(". ")}</p>
        </div>
      </div>

      <div className="cost-regimes-grid">
        {/* Season Selection Cards */}
        <div className="cost-regime-section-card">
          <h3 style={{ margin: '0 0 14px 0', fontSize: '15px', color: '#0f172a', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Sun size={17} color="#d97706" />
            <span>{__uiTranslate("Cultivation Season")}</span>
          </h3>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <button
              type="button"
              className={`cost-regime-card ${selectedSeason === 'Maha' ? 'active' : ''}`}
              onClick={() => setSelectedSeason('Maha')}
            >
              <div className="cost-regime-top">
                <div className="cost-regime-icon-wrap" style={{ background: '#dbeafe', color: '#2563eb' }}>
                  <CloudRain size={22} />
                </div>
                {__uiTranslate(selectedSeason === 'Maha' && <Check size={18} color="#059669" />)}
              </div>
              <h4 className="cost-regime-title">{__uiTranslate("Maha (Wet Season)")}</h4>
              <span className="cost-regime-badge">{__uiTranslate("October – March")}</span>
              <p className="cost-regime-desc">{__uiTranslate(" Major northeast monsoon cycle. Abundant water availability, primary highland & low-country harvest period. ")}</p>
            </button>

            <button
              type="button"
              className={`cost-regime-card ${selectedSeason === 'Yala' ? 'active' : ''}`}
              onClick={() => setSelectedSeason('Yala')}
            >
              <div className="cost-regime-top">
                <div className="cost-regime-icon-wrap" style={{ background: '#fef3c7', color: '#d97706' }}>
                  <Sun size={22} />
                </div>
                {__uiTranslate(selectedSeason === 'Yala' && <Check size={18} color="#059669" />)}
              </div>
              <h4 className="cost-regime-title">{__uiTranslate("Yala (Dry Season)")}</h4>
              <span className="cost-regime-badge">{__uiTranslate("April – September")}</span>
              <p className="cost-regime-desc">{__uiTranslate(" Minor dry cultivation season. Higher solar radiation, requiring strategic irrigation scheduling and storage tanks. ")}</p>
            </button>
          </div>
        </div>

        {/* Irrigation Regime Cards */}
        <div className="cost-regime-section-card">
          <h3 style={{ margin: '0 0 14px 0', fontSize: '15px', color: '#0f172a', display: 'flex', alignItems: 'center', gap: 8 }}>
            <Droplets size={17} color="#0284c7" />
            <span>{__uiTranslate("Water & Irrigation Regime")}</span>
          </h3>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <button
              type="button"
              className={`cost-regime-card ${selectedIrrigation === 'Irrigated' ? 'active' : ''}`}
              onClick={() => setSelectedIrrigation('Irrigated')}
            >
              <div className="cost-regime-top">
                <div className="cost-regime-icon-wrap" style={{ background: '#e0f2fe', color: '#0284c7' }}>
                  <Droplets size={22} />
                </div>
                {__uiTranslate(selectedIrrigation === 'Irrigated' && <Check size={18} color="#059669" />)}
              </div>
              <h4 className="cost-regime-title">{__uiTranslate("Irrigated")}</h4>
              <span className="cost-regime-badge">{__uiTranslate("Canal / Tube Well / Lift")}</span>
              <p className="cost-regime-desc">{__uiTranslate(" Survey category for cultivation using an external water supply. Yield reliability is not estimated by this cost model. ")}</p>
            </button>

            <button
              type="button"
              className={`cost-regime-card ${selectedIrrigation === 'Rainfed' ? 'active' : ''}`}
              onClick={() => setSelectedIrrigation('Rainfed')}
            >
              <div className="cost-regime-top">
                <div className="cost-regime-icon-wrap" style={{ background: '#f0fdf4', color: '#16a34a' }}>
                  <CloudSun size={22} />
                </div>
                {__uiTranslate(selectedIrrigation === 'Rainfed' && <Check size={18} color="#059669" />)}
              </div>
              <h4 className="cost-regime-title">{__uiTranslate("Rainfed")}</h4>
              <span className="cost-regime-badge">{__uiTranslate("Direct Rainfall Dependent")}</span>
              <p className="cost-regime-desc">{__uiTranslate(" Survey category for cultivation dependent on rainfall. It does not establish zero water-related costs. ")}</p>
            </button>
          </div>
        </div>
      </div>

      <button type="button" className={`cost-regime-card ${selectedIrrigation === 'Unspecified' ? 'active' : ''}`}
        onClick={() => setSelectedIrrigation('Unspecified')}>{__uiTranslate(" Unspecified in survey records — an observational category, not an irrigation method ")}</button>
      {/* Regime Insights Pill */}
      <div style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderRadius: 12, padding: '12px 16px', display: 'flex', alignItems: 'center', gap: 10 }}>
        <Info size={16} color="#059669" style={{ flexShrink: 0 }} />
        <span style={{ fontSize: '12.5px', color: '#475569' }}>
          <strong>{__uiTranslate("Econometric Impact:")}</strong>{__uiTranslate(" The model compares recorded survey categories. It does not establish a causal cost saving or yield improvement from switching water regimes. ")}</span>
      </div>

      {/* Navigation Footer */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
        <button
          type="button"
          className="cost-btn-step-prev"
          onClick={prevStep}
        >
          <ArrowLeft size={16} />
          <span>{__uiTranslate("Back")}</span>
        </button>

        <button
          type="button"
          className="cost-btn-step-next"
          onClick={nextStep}
        >
          <span>{__uiTranslate("Next: 3D Field & Acreage")}</span>
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
