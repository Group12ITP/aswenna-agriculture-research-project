import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { 
  Calendar, 
  Sparkles, 
  CheckCircle2, 
  Sliders, 
  HelpCircle, 
  Clock, 
  ShieldCheck 
} from 'lucide-react';
import { usePriceStore } from '../../state/priceStore';
import { HORIZON_CONFIGS } from '../../data/priceCommoditiesData';

export default function PriceStepHorizon() {
  __useUiLocale();
  const selectedHorizon = usePriceStore(s => s.selectedHorizon);
  const setSelectedHorizon = usePriceStore(s => s.setSelectedHorizon);
  const selectedModel = usePriceStore(s => s.selectedModel);
  const setSelectedModel = usePriceStore(s => s.setSelectedModel);
  const showAdvanced = usePriceStore(s => s.showAdvancedModelSelector);
  const setShowAdvanced = usePriceStore(s => s.setShowAdvancedModelSelector);
  const forecastResult = usePriceStore(s => s.forecastResult);

  const activeConfig = HORIZON_CONFIGS.find(h => h.horizon === selectedHorizon) || HORIZON_CONFIGS[1];
  const originDate = forecastResult?.forecast?.origin_date || '2026-08-25';
  const targetDate = forecastResult?.forecast?.target_date || '2026-09-22';

  return (
    <div className="price-step-card-wrap">
      <div className="price-step-header">
        <div className="price-step-icon-badge">
          <Calendar size={22} />
        </div>
        <div>
          <h2>{__uiTranslate("Step 2: Forecast Horizon & AI Model")}</h2>
          <p>{__uiTranslate(" Choose your planning timeframe. Aswenna automatically chooses the champion ML model so you get maximum accuracy without needing ML expertise. ")}</p>
        </div>
      </div>

      {/* Horizon Cards Grid */}
      <div className="price-horizon-grid">
        {__uiTranslate(HORIZON_CONFIGS.map((hc) => {
          const isSelected = selectedHorizon === hc.horizon;

          return (
            <div
              key={hc.horizon}
              className={`price-horizon-card ${isSelected ? 'selected' : ''}`}
              onClick={() => setSelectedHorizon(hc.horizon)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && setSelectedHorizon(hc.horizon)}
            >
              <div className="price-horizon-card-head">
                <span className="price-horizon-badge">{__uiTranslate(hc.badge)}</span>
                <span className="price-horizon-days">
                  <Clock size={12} /> {__uiTranslate(hc.days)}
                </span>
              </div>

              <h3 className="price-horizon-title">{__uiTranslate(hc.title)}</h3>
              <p className="price-horizon-sub">{__uiTranslate(hc.subtitle)}</p>

              <div className="price-horizon-model-pill">
                <Sparkles size={13} color="#059669" />
                <span>{__uiTranslate(hc.modelSimpleName)}</span>
              </div>

              <p className="price-horizon-desc">{__uiTranslate(hc.farmerTip)}</p>
            </div>
          );
        }))}
      </div>

      {/* Auto-Selected AI Model Showcase Banner */}
      <div className="price-auto-model-showcase">
        <div className="price-model-banner-head">
          <div className="price-model-title-wrap">
            <div className="price-model-ai-icon">
              <ShieldCheck size={24} />
            </div>
            <div>
              <div className="price-model-badge-row">
                <h3>{__uiTranslate("Recommended Engine: ")}{__uiTranslate(activeConfig.modelSimpleName)}</h3>
                <span className="price-auto-selected-tag">
                  <CheckCircle2 size={13} />{__uiTranslate(" Auto-Selected For You ")}</span>
              </div>
              <p className="price-model-subtitle">{__uiTranslate(" Farmers don’t need machine learning knowledge — Aswenna automatically engages the champion model with the lowest historical test error for ")}{__uiTranslate(activeConfig.title.toLowerCase())}{__uiTranslate(". ")}</p>
            </div>
          </div>
        </div>

        <div className="price-model-specs-grid">
          <div className="price-spec-box">
            <span className="spec-label">{__uiTranslate("Selected Horizon")}</span>
            <span className="spec-val">{__uiTranslate(activeConfig.title)}{__uiTranslate(" (")}{__uiTranslate(activeConfig.days)}{__uiTranslate(")")}</span>
          </div>

          <div className="price-spec-box">
            <span className="spec-label">{__uiTranslate("Target Date")}</span>
            <span className="spec-val highlight">{__uiTranslate(targetDate)}</span>
          </div>

          <div className="price-spec-box">
            <span className="spec-label">{__uiTranslate("Underlying ML Architecture")}</span>
            <span className="spec-val">{__uiTranslate(activeConfig.modelName)}</span>
          </div>

          <div className="price-spec-box">
            <span className="spec-label">{__uiTranslate("Confidence Framework")}</span>
            <span className="spec-val">{__uiTranslate("80% Conformal Prediction Band")}</span>
          </div>
        </div>

        <div className="price-model-explanation-card">
          <div className="explanation-icon">
            <HelpCircle size={16} color="#0284c7" />
          </div>
          <div className="explanation-text">
            <strong>{__uiTranslate("Why this model?")}</strong> {__uiTranslate(activeConfig.description)}
          </div>
        </div>

        {/* Optional Advanced Model Switcher */}
        <div className="price-advanced-drawer">
          <button
            type="button"
            className="btn-toggle-advanced"
            onClick={() => setShowAdvanced(!showAdvanced)}
          >
            <Sliders size={14} />
            <span>{__uiTranslate(showAdvanced ? 'Hide Advanced ML Controls' : 'Show Advanced ML Model Options (Optional)')}</span>
          </button>

          {__uiTranslate(showAdvanced && (
            <div className="price-advanced-controls-box">
              <p className="advanced-intro">{__uiTranslate(" You can manually compare the AI Champion against traditional statistical baselines: ")}</p>

              <div className="model-options-row">
                <button
                  type="button"
                  className={`model-option-btn ${selectedModel === 'selected' ? 'active' : ''}`}
                  onClick={() => setSelectedModel('selected')}
                >
                  <div className="model-opt-radio" />
                  <div>
                    <strong>{__uiTranslate("AI Champion Model (Recommended)")}</strong>
                    <p>{__uiTranslate("Auto-selected top-performing model (")}{__uiTranslate(activeConfig.modelSimpleName)}{__uiTranslate(")")}</p>
                  </div>
                </button>

                <button
                  type="button"
                  className={`model-option-btn ${selectedModel === 'naive' ? 'active' : ''}`}
                  onClick={() => setSelectedModel('naive')}
                >
                  <div className="model-opt-radio" />
                  <div>
                    <strong>{__uiTranslate("Naive Persistence Baseline")}</strong>
                    <p>{__uiTranslate("Assumes price remains unchanged from last observed bulletin")}</p>
                  </div>
                </button>

                <button
                  type="button"
                  className={`model-option-btn ${selectedModel === 'seasonal_mean_4yr' ? 'active' : ''}`}
                  onClick={() => setSelectedModel('seasonal_mean_4yr')}
                >
                  <div className="model-opt-radio" />
                  <div>
                    <strong>{__uiTranslate("4-Year Seasonal Mean")}</strong>
                    <p>{__uiTranslate("Historical average for the matching week across 2020–2024")}</p>
                  </div>
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
