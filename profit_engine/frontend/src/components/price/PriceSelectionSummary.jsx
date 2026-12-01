import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useMemo } from 'react';
import { Store, Calendar, ShieldCheck, Target } from 'lucide-react';
import { usePriceStore } from '../../state/priceStore';
import { PRICE_COMMODITIES, HORIZON_CONFIGS } from '../../data/priceCommoditiesData';

export default function PriceSelectionSummary() {
  __useUiLocale();
  const selectedCommodity = usePriceStore(s => s.selectedCommodity);
  const selectedHorizon = usePriceStore(s => s.selectedHorizon);
  const selectedModel = usePriceStore(s => s.selectedModel);
  const farmerTargetPrice = usePriceStore(s => s.farmerTargetPrice);
  const currentStep = usePriceStore(s => s.currentStep);
  const setStep = usePriceStore(s => s.setStep);
  const vegetablesCatalog = usePriceStore(s => s.vegetablesCatalog);

  const meta = PRICE_COMMODITIES[selectedCommodity] || {};
  const activeConfig = HORIZON_CONFIGS.find(h => h.horizon === selectedHorizon) || HORIZON_CONFIGS[1];

  const currentPrice = useMemo(() => {
    if (vegetablesCatalog && Array.isArray(vegetablesCatalog)) {
      const match = vegetablesCatalog.find(v => v.name === selectedCommodity);
      if (match) return match.latest_price;
    }
    return null;
  }, [vegetablesCatalog, selectedCommodity]);

  const modelLabel = selectedModel === 'selected' 
    ? activeConfig.modelSimpleName 
    : selectedModel === 'naive' 
    ? 'Naive Baseline' 
    : '4-Year Seasonal Mean';

  return (
    <div className="selection-summary-bar">
      <div className="summary-title-col">
        <span className="summary-lbl">{__uiTranslate("Active Selection")}</span>
      </div>

      <div className="summary-chips-wrap">
        {/* Commodity Chip */}
        <button
          type="button"
          className={`summary-chip ${currentStep === 1 ? 'chip-active' : ''}`}
          onClick={() => setStep(1)}
          title={__uiTranslate("Click to change Commodity")}
        >
          <span className="chip-icon">{__uiTranslate(meta.icon || '🌱')}</span>
          <span className="chip-val">
            {__uiTranslate(meta.displayName || selectedCommodity)}
            {__uiTranslate(currentPrice !== null && ` (Rs ${currentPrice.toFixed(0)})`)}
          </span>
        </button>

        {/* Horizon Chip */}
        {__uiTranslate(currentStep >= 2 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 2 ? 'chip-active' : ''}`}
            onClick={() => setStep(2)}
            title={__uiTranslate("Click to change Forecast Horizon")}
          >
            <Calendar size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(activeConfig.title)}{__uiTranslate(" (")}{__uiTranslate(activeConfig.days)}{__uiTranslate(")")}</span>
          </button>
        ))}

        {/* AI Model Chip */}
        {__uiTranslate(currentStep >= 2 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 2 ? 'chip-active' : ''}`}
            onClick={() => setStep(2)}
            title={__uiTranslate("Click to change or view Model")}
          >
            <ShieldCheck size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(modelLabel)}</span>
          </button>
        ))}

        {/* Target Benchmark Chip */}
        {__uiTranslate(currentStep >= 3 && farmerTargetPrice && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 3 ? 'chip-active' : ''}`}
            onClick={() => setStep(3)}
            title={__uiTranslate("Click to change Target Price")}
          >
            <Target size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate("Target: Rs ")}{__uiTranslate(farmerTargetPrice)}{__uiTranslate("/")}{__uiTranslate(meta.unit || 'kg')}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
